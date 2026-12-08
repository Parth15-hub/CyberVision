
from app.models import (
    Finding,
    Verdict,
    VerdictStatus,
    RuleOutcome,
    DecisionSource,
    VerificationMode
)

from app.state import ScanState

from app.database import save_verdict

from agents.validation_agent import (
    evaluate_finding,
    save_validation_evidence
)

from llm.config import LLMConfig

from llm.base_client import BaseLLMClient

from llm.cost_tracker import (
    can_call_llm,
    record_llm_usage
)


def raw_verdict(
    finding: Finding
) -> Verdict:

    return Verdict(

        finding_id=finding.finding_id,

        status=VerdictStatus.LIKELY,

        decision_source=DecisionSource.SCANNER,

        explanation=(
            "Original scanner claim retained. "
            "No verification performed."
        )

    )


def llm_review(
    finding: Finding,
    state: ScanState,
    client: BaseLLMClient,
    config: LLMConfig,
    previous_verdict: Verdict | None = None
) -> Verdict:

    if not can_call_llm(state, config):

        state.add_log(

            "validation",

            "LLM call budget exhausted.",

            level="WARNING"

        )

        if previous_verdict is not None:

            return previous_verdict

        return Verdict(

            finding_id=finding.finding_id,

            status=VerdictStatus.LIKELY,

            decision_source=DecisionSource.SCANNER,

            explanation=(
                "LLM review not performed: "
                "call budget exhausted."
            )

        )

    previous_explanation = (

        previous_verdict.explanation

        if previous_verdict else ""

    )

    state.llm_calls += 1

    try:

        result = client.review(

            finding,

            previous_explanation

        )

        record_llm_usage(

            state,

            result,

            config

        )

        state.add_log(

            "validation",

            f"LLM review completed: "
            f"{result.provider}; "
            f"model={result.model}; "
            f"simulated={result.simulated}"

        )

        return Verdict(

            finding_id=finding.finding_id,

            status=VerdictStatus.LIKELY,

            rule_outcome=(

                previous_verdict.rule_outcome

                if previous_verdict else None

            ),

            decision_source=DecisionSource.LLM,

            explanation=(

                f"[{result.provider} advisory] "

                f"{result.decision.explanation} "

                "Independent verification is required."

            ),

            confidence=None,

            evidence=(

                previous_verdict.evidence

                if previous_verdict else []

            )

        )

    except Exception as error:

        state.add_log(

            "validation",

            f"LLM review unavailable: "
            f"{type(error).__name__}",

            level="WARNING"

        )

        if previous_verdict is not None:

            return previous_verdict

        return Verdict(

            finding_id=finding.finding_id,

            status=VerdictStatus.LIKELY,

            decision_source=DecisionSource.SCANNER,

            explanation=(
                "LLM review failed. "
                "Finding remains unresolved."
            )

        )


def verify_finding(
    finding: Finding,
    state: ScanState,
    context: dict,
    client: BaseLLMClient,
    config: LLMConfig
) -> Verdict:

    mode = state.run.mode

    if mode == VerificationMode.RAW:

        return raw_verdict(finding)

    if mode == VerificationMode.RULES_ONLY:

        return evaluate_finding(

            finding,

            context

        )

    if mode == VerificationMode.LLM_ONLY:

        return llm_review(

            finding,

            state,

            client,

            config

        )

    if mode == VerificationMode.HYBRID:

        rule_verdict = evaluate_finding(

            finding,

            context

        )

        if (

            rule_verdict.rule_outcome

            != RuleOutcome.UNDECIDED

        ):

            return rule_verdict

        return llm_review(

            finding,

            state,

            client,

            config,

            previous_verdict=rule_verdict

        )

    raise ValueError(

        f"Unsupported verification mode: {mode}"

    )


def hybrid_validation_agent(
    state: ScanState,
    context: dict,
    client: BaseLLMClient,
    config: LLMConfig
) -> ScanState:

    state.current_agent = "validation"

    if state.errors:

        state.run.status = "failed"

        return state

    state.add_log(

        "validation",

        f"Verification started in "
        f"{state.run.mode.value} mode."

    )

    try:

        state.verdicts = [

            verify_finding(

                finding,

                state,

                context,

                client,

                config

            )

            for finding in state.findings

        ]

        for verdict in state.verdicts:

            save_verdict(verdict)

        output_file = (
            save_validation_evidence(state)
        )

        state.add_log(

            "validation",

            f"Processed "
            f"{len(state.verdicts)} findings."

        )

        state.add_log(

            "validation",

            f"Evidence saved: "
            f"{output_file.name}"

        )

    except Exception as error:

        state.errors.append(

            str(error)

        )

        state.run.status = "failed"

    return state
