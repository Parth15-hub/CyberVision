
import json

from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    ScanRun,
    VerificationMode,
    RuleOutcome,
    utc_now
)

from app.state import ScanState

from app.database import (
    initialize_database,
    save_scan_run,
    update_scan_status
)

from agents.scanning_agent import (
    scanning_agent
)

from agents.validation_agent import (
    validation_agent
)

def load_validation_context():

    path = (

        BASE_DIR

        / "experiments"

        / "validation_fixtures"

        / "responses.json"

    )

    return json.loads(

        path.read_text(
            encoding="utf-8"
        )

    )

def main():

    print("=" * 60)

    print("        CYBERVISION - VERSION 0.5")

    print("         DETERMINISTIC VALIDATION")

    print("=" * 60)

    initialize_database()

    context = load_validation_context()

    run = ScanRun(

        target=context["target"],

        mode=VerificationMode.RULES_ONLY,

        status="running"

    )

    save_scan_run(run)

    state = ScanState(run=run)

    state.target_profile = {

        "dataset_type": "synthetic",

        "source": "recorded response fixtures"

    }

    state.scan_plan = [

        "scanner_report_import",

        "deterministic_evidence_review"

    ]

    state.add_log(

        "system",

        "Offline fixture-based demonstration."

    )

    print("\n[1/2] Running Scanning Agent...")

    report_directory = (

        BASE_DIR

        / "experiments"

        / "scanner_reports"

    )

    state = scanning_agent(

        state,

        report_directory

    )

    print(

        "Unique findings:",

        len(state.findings)

    )

    if not state.errors:

        print("\n[2/2] Running Validation Agent...")

        state = validation_agent(

            state,

            context

        )

    if state.errors:

        state.run.status = "failed"

        print("\nPipeline failed:")

        for error in state.errors:

            print(error)

    else:

        state.run.status = "completed"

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

            print(f"\nFinding: {finding.title}")

            print(

                "Rule outcome:",

                verdict.rule_outcome.value

            )

            print(

                "Verdict:",

                verdict.status.value

            )

            print(

                "Explanation:",

                verdict.explanation

            )

        confirmed = sum(

            v.rule_outcome == RuleOutcome.CONFIRMED

            for v in state.verdicts

        )

        refuted = sum(

            v.rule_outcome == RuleOutcome.REFUTED

            for v in state.verdicts

        )

        undecided = sum(

            v.rule_outcome == RuleOutcome.UNDECIDED

            for v in state.verdicts

        )

        print("\nVALIDATION SUMMARY")

        print("-" * 60)

        print("Confirmed:", confirmed)

        print("Refuted:", refuted)

        print("Undecided:", undecided)

        print("LLM calls:", state.llm_calls)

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