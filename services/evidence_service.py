
import json

from uuid import UUID

from app.config import EVIDENCE_DIR

ALLOWED_EVIDENCE_FILES = {
    "state.json",
    "risk.json",
    "validation.json",
    "workflow.json",
    "scanning.json",
    "recon.json"
}

def normalize_run_id(
    run_id: str
) -> str:

    try:

        return str(
            UUID(run_id)
        )

    except (
        ValueError,
        TypeError,
        AttributeError
    ):

        raise ValueError(
            "Invalid scan run identifier."
        )

def read_evidence(
    run_id: str,
    filename: str
) -> dict | None:

    safe_run_id = normalize_run_id(
        run_id
    )

    if filename not in ALLOWED_EVIDENCE_FILES:

        raise ValueError(
            "Unsupported evidence file."
        )

    root = EVIDENCE_DIR.resolve()

    path = (
        root
        / safe_run_id
        / filename
    ).resolve()

    if not path.is_relative_to(root):

        raise ValueError(
            "Invalid evidence path."
        )

    if not path.is_file():

        return None

    return json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

def get_risk_evidence(
    run_id: str
) -> dict | None:

    return read_evidence(
        run_id,
        "risk.json"
    )

def get_workflow_evidence(
    run_id: str
) -> dict | None:

    return read_evidence(
        run_id,
        "workflow.json"
    )