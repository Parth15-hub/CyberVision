from typing import Literal
from pydantic import (
    BaseModel,
    ConfigDict
)
from app.models import VerificationMode

class ScanRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )

    lab: Literal["juice_shop"] = "juice_shop"
    mode: VerificationMode = VerificationMode.HYBRID
    offline: Literal[True] = True

class ScanResponse(BaseModel):
    run_id: str
    target: str
    mode: str
    status: str
    dataset_type: str
    total_findings: int
    total_verdicts: int
    total_risk_assessments: int
    llm_calls: int
    estimated_cost: float
    visited_nodes: list[str]
    errors: list[str]

class HealthResponse(BaseModel):
    status: str
    application: str
    version: str
    database: str

class ModeInformation(BaseModel):
    mode: str
    name: str
    description: str