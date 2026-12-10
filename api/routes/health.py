from fastapi import (
    APIRouter,
    HTTPException
)

from api.schemas import (
    HealthResponse,
    ModeInformation
)

from app.database import get_connection

router = APIRouter(
    prefix="/api",
    tags=["System"]
)

@router.get(
    "/health",
    response_model=HealthResponse
)
def health():
    try:
        with get_connection() as connection:

            connection.execute(
                "SELECT 1"
            ).fetchone()
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable."
        )

    return HealthResponse(
        status="healthy",
        application="CyberVision",
        version="0.9.0",
        database="connected"
    )

@router.get(
    "/modes",
    response_model=list[ModeInformation]
)
def get_modes():
    return [
        ModeInformation(
            mode="M0",
            name="Raw Scanner",
            description=(
                "Retain original scanner claims."
            )
        ),

        ModeInformation(
            mode="M1",
            name="Rules Only",
            description=(
                "Apply deterministic verification."
            )
        ),

        ModeInformation(
            mode="M2",
            name="LLM Only",
            description=(
                "Apply advisory LLM review."
            )
        ),

        ModeInformation(
            mode="M3",
            name="Hybrid",
            description=(
                "Apply rules first and use "
                "LLM fallback when undecided."
            )
        )
    ]