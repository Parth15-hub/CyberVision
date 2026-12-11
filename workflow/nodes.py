import json
from agents.reporting_agent import reporting_agent
from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    Finding,
    utc_now
)

from app.database import (
    save_finding,
    update_scan_status
)

from workflow.graph_state import GraphState

from agents.recon_agent import recon_agent
from agents.scanning_agent import scanning_agent

from agents.hybrid_validation_agent import (
    hybrid_validation_agent
)

from agents.risk_agent import risk_agent


# ==================================================
# NODE 1: RECON AGENT
# ==================================================

def recon_node(graph_state: GraphState) -> dict:

    scan = graph_state["scan"]

    visited = [
        *graph_state["visited_nodes"],
        "recon"
    ]

    if graph_state["offline"]:

        scan.current_agent = "recon"

        scan.target_profile = {
            "dataset_type": "synthetic",
            "source": "offline_fixture"
        }

        scan.scan_plan = [
            "fixture_import",
            "verification",
            "risk_assessment"
        ]

        scan.add_log(
            "recon",
            "Live reconnaissance skipped in offline mode."
        )

    else:

        scan = recon_agent(scan)

        if (
            not scan.errors
            and "scanner_report_import"
            not in scan.scan_plan
        ):

            scan.errors.append(
                "Reconnaissance did not approve report import."
            )

            scan.run.status = "failed"

    return {
        "scan": scan,
        "visited_nodes": visited
    }


# ==================================================
# NODE 2: SCANNING AGENT
# ==================================================

def scanning_node(graph_state: GraphState) -> dict:

    scan = graph_state["scan"]

    visited = [
        *graph_state["visited_nodes"],
        "scanning"
    ]

    try:

        if graph_state["offline"]:

            scan.current_agent = "scanning"

            fixture_path = (
                BASE_DIR
                / "experiments"
                / "day6_fixtures"
                / "findings.json"
            )

            raw_findings = json.loads(
                fixture_path.read_text(
                    encoding="utf-8"
                )
            )

            findings = []

            for raw in raw_findings:

                finding = Finding.model_validate({
                    **raw,
                    "run_id": scan.run.run_id,
                    "source_tools": ["day8_fixture"]
                })

                save_finding(finding)

                findings.append(finding)

            scan.findings = findings

            scan.add_log(
                "scanning",
                f"Imported {len(findings)} synthetic findings."
            )

        else:

            report_directory = (
                BASE_DIR
                / "experiments"
                / "scanner_reports"
            )

            scan = scanning_agent(
                scan,
                report_directory
            )

    except Exception as error:

        scan.errors.append(str(error))
        scan.run.status = "failed"

    return {
        "scan": scan,
        "visited_nodes": visited
    }


# ==================================================
# NODE 3: HYBRID VALIDATION AGENT
# ==================================================

def make_validation_node(client, config):

    def validation_node(graph_state: GraphState) -> dict:

        scan = graph_state["scan"]

        visited = [
            *graph_state["visited_nodes"],
            "validation"
        ]

        scan = hybrid_validation_agent(
            scan,
            graph_state["context"],
            client,
            config
        )

        return {
            "scan": scan,
            "visited_nodes": visited
        }

    return validation_node


# ==================================================
# NODE 4: RISK ASSESSMENT AGENT
# ==================================================

def risk_node(graph_state: GraphState) -> dict:

    scan = risk_agent(
        graph_state["scan"]
    )

    visited = [
        *graph_state["visited_nodes"],
        "risk"
    ]

    return {
        "scan": scan,
        "visited_nodes": visited
    }


# ==================================================
# NODE 5: FINALIZATION
# ==================================================

def finalize_node(graph_state: GraphState) -> dict:

    scan = graph_state["scan"]

    scan.current_agent = "finalization"

    visited = [
        *graph_state["visited_nodes"],
        "finalize"
    ]

    if scan.errors or scan.run.status == "failed":

        scan.run.status = "failed"

    else:

        scan.run.status = "completed"

    scan.run.completed_at = utc_now()

    scan.add_log(
        "finalization",
        f"Run finished with status: {scan.run.status}"
    )

    run_directory = (
        EVIDENCE_DIR / scan.run.run_id
    )

    try:

        run_directory.mkdir(
            parents=True,
            exist_ok=True
        )

        (run_directory / "state.json").write_text(
            scan.model_dump_json(indent=4),
            encoding="utf-8"
        )

        (run_directory / "workflow.json").write_text(
            json.dumps({
                "run_id": scan.run.run_id,
                "offline": graph_state["offline"],
                "visited_nodes": visited,
                "status": scan.run.status,
                "errors": scan.errors
            }, indent=4),
            encoding="utf-8"
        )

    except Exception as error:

        scan.errors.append(str(error))
        scan.run.status = "failed"

    try:

        update_scan_status(
            scan.run.run_id,
            scan.run.status,
            scan.run.completed_at
        )

    except Exception as error:

        scan.errors.append(str(error))
        scan.run.status = "failed"

    return {
        "scan": scan,
        "visited_nodes": visited
    }

def reporting_node(
    graph_state: GraphState
) -> dict:

    scan = reporting_agent(
        graph_state["scan"]
    )

    visited = [
        *graph_state["visited_nodes"],
        "reporting"
    ]

    return {
        "scan": scan,
        "visited_nodes": visited
    }