
import pytest

from pydantic import ValidationError

from app.models import (
    Finding,
    ScanRun,
    VerificationMode
)

from app.state import ScanState

from llm.schemas import LLMDecision

from llm.config import LLMConfig

from llm.mock_client import MockLLMClient

from llm.factory import create_llm_client

from llm.prompts import build_review_prompt

from llm.cost_tracker import (
    calculate_cost,
    can_call_llm,
    record_llm_usage
)


def make_finding():

    return Finding(

        run_id="llm-test",

        vulnerability_type="other",

        title="Synthetic observation",

        url="http://127.0.0.1:3000/",

        severity="low"

    )


def test_valid_llm_decision():

    decision = LLMDecision(

        status="likely",

        confidence=0.5,

        explanation="Insufficient evidence."

    )

    assert decision.status == "likely"


def test_invalid_llm_status():

    with pytest.raises(ValidationError):

        LLMDecision(

            status="unknown",

            confidence=0.5,

            explanation="Test"

        )


def test_invalid_llm_confidence():

    with pytest.raises(ValidationError):

        LLMDecision(

            status="likely",

            confidence=1.5,

            explanation="Test"

        )


def test_mock_llm_client():

    result = MockLLMClient().review(

        make_finding()

    )

    assert result.simulated is True

    assert result.provider == "mock"

    assert result.decision.status == "likely"


def test_mock_factory():

    config = LLMConfig(
        provider="mock"
    )

    client = create_llm_client(config)

    assert isinstance(
        client,
        MockLLMClient
    )


def test_cost_calculation():

    cost = calculate_cost(

        input_tokens=1000,

        output_tokens=500,

        input_price_per_million=1,

        output_price_per_million=2

    )

    assert cost == pytest.approx(0.002)


def test_llm_budget():

    config = LLMConfig(
        max_calls=1
    )

    state = ScanState(

        run=ScanRun(

            target="Local fixtures",

            mode=VerificationMode.HYBRID

        )

    )

    assert can_call_llm(state, config)

    state.llm_calls = 1

    assert not can_call_llm(
        state,
        config
    )


def test_mock_usage_cost():

    config = LLMConfig()

    state = ScanState(

        run=ScanRun(

            target="Local fixtures",

            mode=VerificationMode.HYBRID

        )

    )

    result = MockLLMClient().review(
        make_finding()
    )

    record_llm_usage(
        state,
        result,
        config
    )

    assert state.estimated_cost == 0

    assert state.input_tokens == 0

    assert state.output_tokens == 0


def test_prompt_excludes_raw_evidence():

    finding = make_finding()

    finding.description = "SECRET_TEST_CONTENT"

    prompt = build_review_prompt(finding)

    assert "Synthetic observation" in prompt

    assert "SECRET_TEST_CONTENT" not in prompt
