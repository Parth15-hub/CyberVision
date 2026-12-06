
import json

from collections import Counter

from app.config import EVIDENCE_DIR

from app.state import ScanState

from app.models import (
    Finding,
    Verdict,
    VerdictStatus,
    RuleOutcome,
    DecisionSource,
    VerificationMode
)

from app.database import save_verdict

from rules.registry import get_rule


def evaluate_finding(
    finding: Finding,
    context: dict
) -> Verdict:

    rule = get_rule(
        finding.vulnerability_type
    )

    if rule is None:

        return Verdict(

            finding_id=finding.finding_id,

            status=VerdictStatus.LIKELY,

            rule_outcome=RuleOutcome.UNDECIDED,

            decision_source=DecisionSource.RULE,

            explanation=(
                "No deterministic rule is "
                "available for this category."
            )

        )

    result = rule.evaluate(
        finding,
        context
    )

    status_mapping = {

        RuleOutcome.CONFIRMED:
            VerdictStatus.CONFIRMED,

        RuleOutcome.REFUTED:
            VerdictStatus.UNCONFIRMED,

        RuleOutcome.UNDECIDED:
            VerdictStatus.LIKELY

    }

    return Verdict(

        finding_id=finding.finding_id,

        status=status_mapping[result.outcome],

        rule_outcome=result.outcome,

        decision_source=DecisionSource.RULE,

        explanation=(
            f"{result.rule_name}: "
            f"{result.explanation}"
        ),

        evidence=result.evidence

    )


def save_validation_evidence(
    state: ScanState
):

    run_directory = (
        EVIDENCE_DIR / state.run.run_id
    )

    run_directory.mkdir(

        parents=True,

        exist_ok=True

    )

    counts = Counter(

        verdict.rule_outcome.value

        for verdict in state.verdicts

        if verdict.rule_outcome is not None

    )

    output = {

        "run_id": state.run.run_id,

        "mode": state.run.mode.value,

        "total_findings": len(
            state.findings
        ),

        "confirmed": counts["confirmed"],

        "refuted": counts["refuted"],

        "undecided": counts["undecided"],

        "llm_calls": state.llm_calls,

        "verdicts": [

            verdict.model_dump(mode="json")

            for verdict in state.verdicts

        ]

    }

    output_file = (

        run_directory / "validation.json"

    )

    output_file.write_text(

        json.dumps(output, indent=4),

        encoding="utf-8"

    )

    return output_file


def validation_agent(
    state: ScanState,
    context: dict
) -> ScanState:

    state.current_agent = "validation"

    if state.errors:

        state.run.status = "failed"

        return state

    if state.run.mode != VerificationMode.RULES_ONLY:

        state.errors.append(
            "Day 5 supports M1 rules-only mode."
        )

        state.run.status = "failed"

        return state

    state.add_log(

        "validation",

        "Deterministic validation started."

    )

    try:

        verdicts = []

        for finding in state.findings:

            verdict = evaluate_finding(

                finding,

                context

            )

            verdicts.append(verdict)

        state.verdicts = verdicts

        for verdict in verdicts:

            save_verdict(verdict)

        output_file = (
            save_validation_evidence(state)
        )

        state.add_log(

            "validation",

            f"Processed {len(verdicts)} findings."

        )

        state.add_log(

            "validation",

            f"Evidence saved: {output_file.name}"

        )

    except Exception as error:

        state.errors.append(
            str(error)
        )

        state.run.status = "failed"

        state.add_log(

            "validation",

            str(error),

            level="ERROR"

        )

    return state
