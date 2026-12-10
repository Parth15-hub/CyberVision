
from uuid import UUID

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from api.schemas import (
    ScanRequest,
    ScanResponse
)

from app.database import (
    get_connection,
    get_findings,
    get_verdicts
)

from services.scan_service import execute_scan

from services.evidence_service import (
    get_risk_evidence,
    get_workflow_evidence
)

router = APIRouter(
    prefix="/api/scans",
    tags=["Scans"]
)

def require_scan(
    run_id: UUID
) -> dict:

    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT
                run_id,
                target,
                mode,
                status,
                started_at,
                completed_at
            FROM scan_runs
            WHERE run_id = ?
            """,
            (str(run_id),)
        ).fetchone()

    if row is None:

        raise HTTPException(
            status_code=404,
            detail="Scan run not found."
        )

    return dict(zip(
        [
            "run_id",
            "target",
            "mode",
            "status",
            "started_at",
            "completed_at"
        ],
        row
    ))

@router.post(
    "",
    response_model=ScanResponse,
    status_code=201
)
def create_scan(
    request: ScanRequest
):

    try:

        return execute_scan(
            request
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Scan execution failed."
        )

@router.get("")
def list_scans(
    limit: int = Query(
        default=50,
        ge=1,
        le=100
    ),
    offset: int = Query(
        default=0,
        ge=0
    )
):

    with get_connection() as connection:

        total = connection.execute(
            "SELECT COUNT(*) FROM scan_runs"
        ).fetchone()[0]

        rows = connection.execute(
            """
            SELECT
                run_id,
                target,
                mode,
                status,
                started_at,
                completed_at
            FROM scan_runs
            ORDER BY started_at DESC, run_id
            LIMIT ? OFFSET ?
            """,
            (limit, offset)
        ).fetchall()

    columns = [
        "run_id",
        "target",
        "mode",
        "status",
        "started_at",
        "completed_at"
    ]

    scans = [
        dict(zip(columns, row))
        for row in rows
    ]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "scans": scans
    }

@router.get("/{run_id}")
def get_scan_details(
    run_id: UUID
):

    scan = require_scan(run_id)

    findings = get_findings(
        str(run_id)
    )

    total_verdicts = sum(

        len(
            get_verdicts(
                finding.finding_id
            )
        )

        for finding in findings

    )

    return {

        **scan,

        "total_findings": len(
            findings
        ),

        "total_verdicts": total_verdicts
    }

@router.get("/{run_id}/findings")
def list_findings(
    run_id: UUID
):

    require_scan(run_id)

    findings = get_findings(
        str(run_id)
    )

    return {

        "run_id": str(run_id),

        "total": len(findings),

        "findings": [

            finding.model_dump(
                mode="json"
            )

            for finding in findings

        ]
    }

@router.get("/{run_id}/verdicts")
def list_verdicts(
    run_id: UUID
):

    require_scan(run_id)

    findings = get_findings(
        str(run_id)
    )

    verdicts = []

    for finding in findings:

        for verdict in get_verdicts(
            finding.finding_id
        ):

            verdicts.append({

                **verdict.model_dump(
                    mode="json"
                ),

                "title": finding.title,

                "vulnerability_type":
                    finding.vulnerability_type.value

            })

    return {

        "run_id": str(run_id),

        "total": len(verdicts),

        "verdicts": verdicts

    }

@router.get("/{run_id}/risks")
def list_risks(
    run_id: UUID
):

    require_scan(run_id)

    evidence = get_risk_evidence(
        str(run_id)
    )

    if evidence is None:

        raise HTTPException(
            status_code=404,
            detail=(
                "Risk assessment evidence "
                "is unavailable for this run."
            )
        )

    return evidence

@router.get("/{run_id}/workflow")
def get_workflow(
    run_id: UUID
):

    require_scan(run_id)

    evidence = get_workflow_evidence(
        str(run_id)
    )

    if evidence is None:

        raise HTTPException(
            status_code=404,
            detail=(
                "Workflow evidence "
                "is unavailable for this run."
            )
        )

    return evidence