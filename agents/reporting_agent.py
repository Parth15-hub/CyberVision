
import json

from collections import Counter

from app.config import (
    REPORTS_DIR,
    EVIDENCE_DIR
)

from app.models import (
    utc_now,
    RuleOutcome
)

from app.state import ScanState

from reporting.html_report import (
    generate_html_report
)

from reporting.pdf_report import (
    generate_pdf_report
)

def build_report_data(
    state: ScanState
) -> dict:

    verdicts_by_id = {

        verdict.finding_id: verdict

        for verdict in state.verdicts

    }

    risks_by_id = {

        risk.finding_id: risk

        for risk in state.risk_scores

    }

    counts = Counter(

        verdict.status.value

        for verdict in state.verdicts

    )

    refuted = sum(

        verdict.rule_outcome == RuleOutcome.REFUTED

        for verdict in state.verdicts

    )

    findings = []

    for finding in state.findings:

        verdict = verdicts_by_id.get(
            finding.finding_id
        )

        risk = risks_by_id.get(
            finding.finding_id
        )

        requires_review = (

            verdict is None

            or (

                verdict.status.value != "confirmed"

                and verdict.rule_outcome
                    != RuleOutcome.REFUTED

            )

        )

        findings.append({

            "finding_id": finding.finding_id,

            "title": finding.title,

            "original_severity":
                finding.severity.value,

            "verdict_status":
                verdict.status.value
                if verdict else "pending",

            "decision_source":
                verdict.decision_source.value
                if verdict else "unknown",

            "explanation":
                verdict.explanation
                if verdict else "No verdict available.",

            "final_score":
                risk.final_score
                if risk else "Not assessed",

            "requires_manual_review":
                requires_review
        })

    findings.sort(

        key=lambda item: (

            item["final_score"]

            if isinstance(
                item["final_score"],
                (int, float)
            )

            else -1

        ),

        reverse=True
    )

    total = len(state.findings)

    return {

        "run_id": state.run.run_id,

        "target": state.run.target,

        "mode": state.run.mode.value,

        "dataset_type":
            state.target_profile.get(
                "dataset_type",
                "unspecified"
            ),

        "generated_at":
            utc_now().isoformat(),

        "summary": {

            "Total findings": total,

            "Confirmed": counts["confirmed"],

            "Deterministically refuted": refuted,

            "Unresolved": max(
                0,
                total - counts["confirmed"] - refuted
            ),

            "Risk assessments":
                len(state.risk_scores),

            "LLM review attempts":
                state.llm_calls,

            "Estimated API cost":
                f"${state.estimated_cost:.6f}"

        },

        "findings": findings
    }

def reporting_agent(
    state: ScanState
) -> ScanState:

    state.current_agent = "reporting"

    if state.errors or state.run.status == "failed":

        state.run.status = "failed"

        return state

    state.add_log(
        "reporting",
        "Report generation started."
    )

    try:

        data = build_report_data(state)

        report_directory = (
            REPORTS_DIR / state.run.run_id
        )

        report_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        html_path = generate_html_report(

            data,

            report_directory / "report.html"
        )

        pdf_path = generate_pdf_report(

            data,

            report_directory / "report.pdf"
        )

        state.report_path = str(
            pdf_path
        )

        evidence_directory = (
            EVIDENCE_DIR / state.run.run_id
        )

        evidence_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        manifest = {

            "run_id": state.run.run_id,

            "html_report": html_path.name,

            "pdf_report": pdf_path.name,

            "status": "generated"

        }

        (
            evidence_directory
            / "reporting.json"
        ).write_text(

            json.dumps(
                manifest,
                indent=4
            ),

            encoding="utf-8"

        )

        state.add_log(
            "reporting",
            "HTML and PDF reports generated."
        )

    except Exception as error:

        state.errors.append(str(error))

        state.run.status = "failed"

        state.add_log(
            "reporting",
            str(error),
            level="ERROR"
        )

    return state