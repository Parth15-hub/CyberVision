
import json

from pathlib import Path

import pytest

from app.models import (
    Finding,
    ScanRun,
    VerificationMode,
    VerdictStatus,
    DecisionSource,
    RuleOutcome
)

from app.state import ScanState

from llm.config import LLMConfig

from llm.mock_client import MockLLMClient

from agents.hybrid_validation_agent import (
    verify_finding
)


FIXTURE_DIR = (

    Path(__file__).resolve().parent.parent

    / "experiments"

    / "day6_fixtures"

)


def load_data():

    findings = json.loads(

        (FIXTURE_DIR / "findings.json").read_text(

            encoding="utf-8"

        )

    )

    context = json.loads(

        (
            FIXTURE_DIR
            / "verification_context.json"
        ).read_text(

            encoding="utf-8"

        )

    )

    return findings, context


def create_state(mode):

    raw_findings, context = load_data()

    state = ScanState(

        run=ScanRun(

            target=context["target"],

            mode=mode

        )

    )

    state.findings = [

        Finding.model_validate({

            **raw,

            "run_id": state.run.run_id

        })

        for raw in raw_findings

    ]

    return state, context


@pytest.mark.parametrize(

    "mode, expected_calls",

    [

        (VerificationMode.RAW, 0),

        (VerificationMode.RULES_ONLY, 0),

        (VerificationMode.LLM_ONLY, 9),

        (VerificationMode.HYBRID, 3)

    ]

)
def test_mode_routing(
    mode,
    expected_calls
):

    state, context = create_state(mode)

    config = LLMConfig()

    client = MockLLMClient()

    verdicts = [

        verify_finding(

            finding,

            state,

            context,

            client,

            config

        )

        for finding in state.findings

    ]

    assert len(verdicts) == 9

    assert state.llm_calls == expected_calls


def test_hybrid_preserves_confirmed_rule():

    state, context = create_state(

        VerificationMode.HYBRID

    )

    finding = state.findings[0]

    verdict = verify_finding(

        finding,

        state,

        context,

        MockLLMClient(),

        LLMConfig()

    )

    assert (
        verdict.status
        == VerdictStatus.CONFIRMED
    )

    assert (
        verdict.decision_source
        == DecisionSource.RULE
    )

    assert state.llm_calls == 0


def test_hybrid_preserves_refuted_rule():

    state, context = create_state(

        VerificationMode.HYBRID

    )

    verdict = verify_finding(

        state.findings[1],

        state,

        context,

        MockLLMClient(),

        LLMConfig()

    )

    assert (
        verdict.rule_outcome
        == RuleOutcome.REFUTED
    )

    assert state.llm_calls == 0


def test_hybrid_undecided_fallback():

    state, context = create_state(

        VerificationMode.HYBRID

    )

    verdict = verify_finding(

        state.findings[2],

        state,

        context,

        MockLLMClient(),

        LLMConfig()

    )

    assert state.llm_calls == 1

    assert (
        verdict.status
        == VerdictStatus.LIKELY
    )

    assert (
        verdict.decision_source
        == DecisionSource.LLM
    )

    assert (
        verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    )


def test_budget_prevents_extra_calls():

    state, context = create_state(

        VerificationMode.LLM_ONLY

    )

    config = LLMConfig(max_calls=2)

    client = MockLLMClient()

    for finding in state.findings:

        verify_finding(

            finding,

            state,

            context,

            client,

            config

        )

    assert state.llm_calls == 2


def test_llm_failure_preserves_uncertainty():

    class BrokenClient:

        def review(self, *args, **kwargs):

            raise RuntimeError(
                "Simulated provider failure"
            )

    state, context = create_state(

        VerificationMode.HYBRID

    )

    verdict = verify_finding(

        state.findings[2],

        state,

        context,

        BrokenClient(),

        LLMConfig()

    )

    assert state.llm_calls == 1

    assert (
        verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    )

    assert (
        verdict.status
        == VerdictStatus.LIKELY
    )


def test_raw_mode_no_verification():

    state, context = create_state(

        VerificationMode.RAW

    )

    verdict = verify_finding(

        state.findings[0],

        state,

        context,

        MockLLMClient(),

        LLMConfig()

    )

    assert verdict.rule_outcome is None

    assert (
        verdict.decision_source
        == DecisionSource.SCANNER
    )

    assert state.llm_calls == 0
