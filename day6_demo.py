import json
from collections import Counter
from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    Finding,
    ScanRun,
    VerificationMode,
    RuleOutcome,
    utc_now
)

from app.state import ScanState
from app.database import (
    initialize_database,
    save_scan_run,
    save_finding,
    update_scan_status
)

from agents.validation_agent import (
    validation_agent
)

from rules.registry import available_rules

FIXTURE_DIR = (
    BASE_DIR
    / "experiments"
    / "day6_fixtures"
)

def load_json(filename):
    path = FIXTURE_DIR / filename
    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

def main():
    print("=" * 60)
    print("       CYBERVISION - VERSION 0.6")
    print("       ADVANCED VALIDATION ENGINE")
    print("=" * 60)
    initialize_database()

    context = load_json(
        "verification_context.json"
    )

    raw_findings = load_json(
        "findings.json"
    )

    run = ScanRun(
        target=context["target"],
        mode=VerificationMode.RULES_ONLY,
        status="running"
    )

    save_scan_run(run)
    state = ScanState(run=run)
    state.target_profile = {
        "dataset_type": "synthetic",
        "source": "Day 6 validation fixtures"
    }

    print("\nREGISTERED RULES")
    print("-" * 60)
    for rule in available_rules():
        print("-", rule)

    try:
        for raw in raw_findings:
            finding = Finding.model_validate({
                **raw,
                "run_id": run.run_id,
                "source_tools": ["day6_fixture"]
            })
            save_finding(finding)
            state.findings.append(finding)

        state.add_log(
            "system",
            "Day 6 synthetic findings loaded."
        )

        print(
            "\nLoaded findings:",
            len(state.findings)
        )

        state = validation_agent(
            state,
            context
        )

        if not state.errors:
            state.run.status = "completed"

    except Exception as error:
        state.errors.append(str(error))
        state.run.status = "failed"

    findings_by_id = {
        finding.finding_id: finding
        for finding in state.findings
    }

    print("\nVALIDATION RESULTS")
    print("-" * 60)

    for verdict in state.verdicts:
        finding = findings_by_id[
            verdict.finding_id
        ]

        print("\nFinding:", finding.title)

        print(
            "Category:",
            finding.vulnerability_type.value
        )

        print(
            "Rule outcome:",
            verdict.rule_outcome.value
        )

        print(
            "Explanation:",
            verdict.explanation
        )

    counts = Counter(
        verdict.rule_outcome.value
        for verdict in state.verdicts
        if verdict.rule_outcome is not None
    )

    decided = (
        counts["confirmed"]
        + counts["refuted"]
    )

    total = len(state.findings)
    coverage = (
        100 * decided / total
        if total
        else 0
    )

    print("\nVALIDATION SUMMARY")
    print("-" * 60)
    print("Total findings:", total)
    print("Confirmed:", counts["confirmed"])
    print("Refuted:", counts["refuted"])
    print("Undecided:", counts["undecided"])

    print(
        "Rule coverage:",
        f"{coverage:.2f}%"
    )

    print("LLM calls:", state.llm_calls)
    unresolved_ids = [
        verdict.finding_id
        for verdict in state.verdicts
        if verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    ]

    print("\nPENDING REVIEW FINDINGS")
    print("-" * 60)

    for finding_id in unresolved_ids:
        print(
            findings_by_id[finding_id].title
        )

    state.run.completed_at = utc_now()
    update_scan_status(
        run.run_id,
        state.run.status,
        state.run.completed_at
    )

    run_directory = (
        EVIDENCE_DIR / run.run_id
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    (run_directory / "state.json").write_text(
        state.model_dump_json(indent=4),
        encoding="utf-8"
    )

    (run_directory / "pending_review.json").write_text(
        json.dumps({
            "run_id": run.run_id,
            "finding_ids": unresolved_ids
        }, indent=4),
        encoding="utf-8"
    )

    if state.errors:
        print("\nERRORS")
        for error in state.errors:
            print(error)

    print("\nRUN SUMMARY")
    print(
        json.dumps(
            state.summary(),
            indent=4
        )
    )

    print("\nFinal status:", state.run.status)

if __name__ == "__main__":
    main()
