import json
from app.config import BASE_DIR
from app.models import (
    ScanRun,
    utc_now
)

from app.state import ScanState
from app.database import (
    initialize_database,
    save_scan_run,
    update_scan_status
)

from api.schemas import (
    ScanRequest,
    ScanResponse
)

from llm.config import LLMConfig
from llm.mock_client import MockLLMClient
from workflow.graph import build_workflow

def load_verification_context() -> dict:
    path = (
        BASE_DIR
        / "experiments"
        / "day6_fixtures"
        / "verification_context.json"
    )

    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

def execute_scan(
    request: ScanRequest
) -> ScanResponse:
    initialize_database()
    context = load_verification_context()
    config = LLMConfig(
        provider="mock",
        max_calls=20
    )

    client = MockLLMClient()
    graph = build_workflow(
        client,
        config
    )

    run = ScanRun(
        target=context["target"],
        mode=request.mode,
        status="running"
    )

    save_scan_run(run)
    scan = ScanState(
        run=run
    )
    visited_nodes = []

    try:
        result = graph.invoke({
            "scan": scan,
            "context": context,
            "offline": True,
            "visited_nodes": []
        })

        scan = result["scan"]
        visited_nodes = result[
            "visited_nodes"
        ]

    except Exception as error:
        scan.errors.append(
            str(error)
        )

        scan.run.status = "failed"
        scan.run.completed_at = utc_now()
        update_scan_status(
            scan.run.run_id,
            scan.run.status,
            scan.run.completed_at
        )

    return ScanResponse(
        run_id=scan.run.run_id,
        target=scan.run.target,
        mode=scan.run.mode.value,
        status=scan.run.status,
        dataset_type="synthetic",
        total_findings=len(
            scan.findings
        ),

        total_verdicts=len(
            scan.verdicts
        ),

        total_risk_assessments=len(
            scan.risk_scores
        ),

        llm_calls=scan.llm_calls,
        estimated_cost=scan.estimated_cost,
        visited_nodes=visited_nodes,
        errors=scan.errors
    )