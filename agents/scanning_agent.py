
import json

from pathlib import Path

from app.config import EVIDENCE_DIR
from app.state import ScanState
from app.database import save_finding

from scanners.nuclei import NucleiScanner
from scanners.nikto import NiktoScanner

from scanners.normalizer import (
    normalize_finding
)

from scanners.deduplicator import (
    merge_duplicate_findings
)


def save_scanning_evidence(
    state: ScanState,
    raw_findings: list[dict]
):

    run_directory = (
        EVIDENCE_DIR / state.run.run_id
    )

    run_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    result = {

        "run_id": state.run.run_id,

        "target": state.run.target,

        "raw_count": len(raw_findings),

        "unique_count": len(state.findings),

        "duplicates_merged": (
            len(raw_findings)
            - len(state.findings)
        ),

        "findings": [

            finding.model_dump(mode="json")

            for finding in state.findings

        ]

    }

    output_file = (
        run_directory / "scanning.json"
    )

    output_file.write_text(

        json.dumps(result, indent=4),

        encoding="utf-8"

    )

    return output_file


def scanning_agent(

    state: ScanState,

    report_directory: Path

) -> ScanState:

    state.current_agent = "scanning"

    state.add_log(
        "scanning",
        "Scanner report processing started."
    )

    if state.errors:

        state.add_log(
            "scanning",
            "Previous agent failed.",
            level="ERROR"
        )

        state.run.status = "failed"

        return state

    try:

        report_directory = Path(
            report_directory
        )

        nuclei = NucleiScanner()

        nikto = NiktoScanner(
            state.run.target
        )

        raw_findings = []

        nuclei_findings = nuclei.parse_report(

            report_directory
            / "nuclei_sample.jsonl"

        )

        raw_findings.extend(
            nuclei_findings
        )

        state.add_log(

            "scanning",

            f"Nuclei: "
            f"{len(nuclei_findings)} "
            f"records imported."

        )

        nikto_findings = nikto.parse_report(

            report_directory
            / "nikto_sample.json"

        )

        raw_findings.extend(
            nikto_findings
        )

        state.add_log(

            "scanning",

            f"Nikto: "
            f"{len(nikto_findings)} "
            f"records imported."

        )

        normalized = [

            normalize_finding(

                raw,

                state.run.run_id,

                state.run.target

            )

            for raw in raw_findings

        ]

        unique_findings = (
            merge_duplicate_findings(
                normalized
            )
        )

        state.findings = unique_findings

        for finding in unique_findings:

            save_finding(finding)

        output_file = save_scanning_evidence(
            state,
            raw_findings
        )

        state.add_log(

            "scanning",

            f"Raw findings: "
            f"{len(raw_findings)}"

        )

        state.add_log(

            "scanning",

            f"Unique findings: "
            f"{len(unique_findings)}"

        )

        state.add_log(

            "scanning",

            f"Evidence saved: "
            f"{output_file.name}"

        )

    except Exception as error:

        state.errors.append(
            str(error)
        )

        state.run.status = "failed"

        state.add_log(

            "scanning",

            str(error),

            level="ERROR"

        )

    return state
