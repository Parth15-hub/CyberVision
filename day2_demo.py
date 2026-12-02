import json
from app.config import (
    BASE_DIR,
    EVIDENCE_DIR,
    DATABASE_PATH
)

from app.models import (
    ScanRun,
    Finding,
    VerificationMode,
    utc_now
)

from app.state import ScanState
from app.database import (
    initialize_database,
    save_scan_run,
    save_finding,
    get_findings,
    update_scan_status
)


def load_sample_findings(run_id: str):
    file_path = (
        BASE_DIR
        / "experiments"
        / "sample_findings.json"
    )

    with file_path.open(
        "r",
        encoding="utf-8"
    ) as file:
        raw_findings = json.load(file)

    findings = []
    for raw in raw_findings:
        finding = Finding.model_validate({
            **raw,
            "run_id": run_id
        })

        findings.append(finding)
    return findings

def save_state(state: ScanState):
    run_directory = (
        EVIDENCE_DIR
        / state.run.run_id
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = (
        run_directory
        / "state.json"
    )

    file_path.write_text(
        state.model_dump_json(indent=4),
        encoding="utf-8"
    )
    return file_path

def main():
    print("=" * 55)
    print("         CYBERVISION - VERSION 0.2")
    print("       Backend Foundation - Day 2")
    print("=" * 55)
    initialize_database()

    run = ScanRun(
        target="Local lab fixtures",
        mode=VerificationMode.HYBRID,
        status="running"
    )

    save_scan_run(run)
    state = ScanState(
        run=run
    )

    state.add_log(
        "initialization",
        "Scan run created."
    )

    findings = load_sample_findings(
        run.run_id
    )

    for finding in findings:
        save_finding(finding)
        state.findings.append(finding)
        state.add_log(
            "sample_loader",
            f"Stored {finding.title}"
        )

    print("\nRun ID:", run.run_id)
    print("Target:", run.target)
    print("Mode:", run.mode.value)
    print("\nStored Findings:")
    print("-" * 55)

    stored_findings = get_findings(
        run.run_id
    )

    for number, finding in enumerate(
        stored_findings,
        start=1
    ):
        print(
            f"{number}. "
            f"[{finding.severity.value.upper()}] "
            f"{finding.title}"
        )

    state.run.status = "completed"
    state.run.completed_at = utc_now()
    state.add_log(
        "system",
        "Day 2 demonstration completed."
    )

    update_scan_status(
        run.run_id,
        "completed",
        state.run.completed_at
    )

    evidence_file = save_state(state)
    print("\nExecution Summary:")
    print(
        json.dumps(
            state.summary(),
            indent=4
        )
    )

    print("\nDatabase:", DATABASE_PATH)
    print("Evidence:", evidence_file)
    print("\nDay 2 demo completed successfully.")

if __name__ == "__main__":
    main()