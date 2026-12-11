from typing import Literal
from uuid import UUID
from fastapi import (
    APIRouter,
    HTTPException
)

from fastapi.responses import FileResponse
from app.config import REPORTS_DIR
from api.routes.scans import require_scan

router = APIRouter(
    prefix="/api/scans",
    tags=["Reports"]
)

@router.get("/{run_id}/reports/{format}")
def download_report(
    run_id: UUID,
    format: Literal["html", "pdf"]
):
    scan = require_scan(run_id)
    if scan["status"] != "completed":
        raise HTTPException(
            status_code=409,
            detail="Assessment is not completed."
        )

    root = REPORTS_DIR.resolve()
    report_path = (
        root
        / str(run_id)
        / f"report.{format}"
    ).resolve()
    if not report_path.is_relative_to(root):
        raise HTTPException(
            status_code=400,
            detail="Invalid report path."
        )

    if not report_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=(
                "Report not available. "
                "Execute a new assessment "
                "using Day 10 workflow."
            )
        )
    
    media_type = (
        "application/pdf"
        if format == "pdf"
        else "text/html"
    )

    return FileResponse(
        path=report_path,
        media_type=media_type,
        filename=f"CyberVision-{run_id}.{format}",
        headers={
            "X-Content-Type-Options": "nosniff"
        }
    )