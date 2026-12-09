import json
from app.config import EVIDENCE_DIR
from app.models import (
    VerdictStatus,
    RuleOutcome
)

from app.state import ScanState
from risk.scoring import calculate_risk
from risk.prioritization import (
    prioritize_findings,
    summarize_risks
)

def save_risk_evidence(
    state: ScanState
):
    run_directory = (
        EVIDENCE_DIR / state.run.run_id
    )
    run_directory.mkdir(
        parents=True,
        exist_ok=True
    )
    findings_by_id = {
        finding.finding_id: finding
        for finding in state.findings
    }
    verdicts_by_id = {
        verdict.finding_id: verdict
        for verdict in state.verdicts
    }

    results = []
    for assessment in state.risk_scores:

        finding = findings_by_id[
            assessment.finding_id
        ]
        verdict = verdicts_by_id[
            assessment.finding_id
        ]
        requires_review = (
            verdict.status != VerdictStatus.CONFIRMED
            and verdict.rule_outcome != RuleOutcome.REFUTED
        )

        results.append({
            **assessment.model_dump(mode="json"),
            "title": finding.title,
            "url": finding.url,
            "original_severity": finding.severity.value,
            "verdict_status": verdict.status.value,
            "decision_source": verdict.decision_source.value,
            "requires_manual_review": requires_review
        })

    output = {
        "run_id": state.run.run_id,
        "target": state.run.target,
        "scoring_method": "prototype_verification_weighted_priority",
        "summary": summarize_risks(
            state.risk_scores
        ),
        "risk_assessments": results
    }

    output_file = (
        run_directory / "risk.json"
    )

    output_file.write_text(
        json.dumps(output, indent=4),
        encoding="utf-8"
    )
    return output_file

def risk_agent(
    state: ScanState
) -> ScanState:
    state.current_agent = "risk"
    if state.errors:
        state.run.status = "failed"
        return state

    state.add_log(
        "risk",
        "Risk assessment started."
    )

    try:
        findings_by_id = {
            finding.finding_id: finding
            for finding in state.findings
        }

        verdicts_by_id = {}
        for verdict in state.verdicts:
            if verdict.finding_id in verdicts_by_id:
                raise ValueError(
                    "Multiple verdicts for one finding."
                )
            verdicts_by_id[
                verdict.finding_id
            ] = verdict

        if set(findings_by_id) != set(verdicts_by_id):
            raise ValueError(
                "Findings and verdicts do not match."
            )
        assessments = []

        for finding in state.findings:
            verdict = verdicts_by_id[
                finding.finding_id
            ]

            assessment = calculate_risk(
                finding,
                verdict
            )
            assessments.append(assessment)

        state.risk_scores = prioritize_findings(
            assessments
        )
        output_file = save_risk_evidence(
            state
        )

        state.add_log(
            "risk",
            f"Risk scores calculated for "
            f"{len(assessments)} findings."
        )

        state.add_log(
            "risk",
            f"Evidence saved: {output_file.name}"
        )

    except Exception as error:
        state.errors.append(str(error))
        state.run.status = "failed"
        state.add_log(
            "risk",
            str(error),
            level="ERROR"
        )
    return state