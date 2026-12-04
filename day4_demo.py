
import json

from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    ScanRun,
    VerificationMode,
    utc_now
)

from app.state import ScanState

from app.database import (
    initialize_database,
    save_scan_run,
    update_scan_status
)

from agents.recon_agent import recon_agent

from agents.scanning_agent import scanning_agent


def main():

    print("=" * 60)

    print("        CYBERVISION - VERSION 0.4")

    print("             SCANNING AGENT")

    print("=" * 60)

    initialize_database()

    run = ScanRun(

        target="http://127.0.0.1:3000",

        mode=VerificationMode.HYBRID,

        status="running"

    )

    save_scan_run(run)

    state = ScanState(run=run)

    print("\n[1/2] Running Recon Agent...")

    state = recon_agent(state)

    if not state.errors:

        print(
            "Target:",
            state.target_profile.get(
                "page_title"
            )
        )

        print(
            "HTTP Status:",
            state.target_profile.get(
                "status_code"
            )
        )

        if (
            "scanner_report_import"
            not in state.scan_plan
        ):

            state.errors.append(
                "Recon plan does not permit "
                "scanner report processing."
            )

    if not state.errors:

        print(
            "\n[2/2] Running Scanning Agent..."
        )

        report_directory = (

            BASE_DIR

            / "experiments"

            / "scanner_reports"

        )

        state = scanning_agent(

            state,

            report_directory

        )

    if state.errors:

        state.run.status = "failed"

        print("\nPipeline failed:")

        for error in state.errors:

            print(error)

    else:

        state.run.status = "completed"

        print("\nNORMALIZED UNIQUE FINDINGS")

        print("-" * 60)

        for number, finding in enumerate(

            state.findings,

            start=1

        ):

            print(

                f"{number}. "

                f"[{finding.severity.value.upper()}] "

                f"{finding.title}"

            )

            print(

                "   Sources:",

                ", ".join(
                    finding.source_tools
                )

            )

            print("   URL:", finding.url)

        print("\nEXECUTION LOGS")

        print("-" * 60)

        for log in state.logs:

            print(

                f"[{log.agent.upper()}] "

                f"{log.message}"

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

    print("\nRUN SUMMARY")
    print(
        json.dumps(
            state.summary(),
            indent=4
        )
    )

    print(
        "\nFinal status:",
        state.run.status
    )

if __name__ == "__main__":
    main()