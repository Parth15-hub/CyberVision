from pydantic import BaseModel, Field
from app.models import (
    ScanRun,
    Finding,
    Verdict,
    RiskAssessment,
    ExecutionLog
)


class ScanState(BaseModel):
    run: ScanRun
    current_agent: str = "initialization"
    target_profile: dict = Field(
        default_factory=dict
    )

    scan_plan: list[str] = Field(
        default_factory=list
    )

    findings: list[Finding] = Field(
        default_factory=list
    )

    verdicts: list[Verdict] = Field(
        default_factory=list
    )

    risk_scores: list[RiskAssessment] = Field(
        default_factory=list
    )

    logs: list[ExecutionLog] = Field(
        default_factory=list
    )

    errors: list[str] = Field(
        default_factory=list
    )

    llm_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost: float = 0.
    report_path: str | None = None

    def add_log(
        self,
        agent: str,
        message: str,
        level: str = "INFO"
    ):

        log = ExecutionLog(
            agent=agent,
            message=message,
            level=level
        )

        self.logs.append(log)

    def summary(self) -> dict:
        return {
            "run_id": self.run.run_id,
            "target": self.run.target,
            "mode": self.run.mode.value,
            "status": self.run.status,
            "total_findings": len(self.findings),
            "total_verdicts": len(self.verdicts),
            "llm_calls": self.llm_calls,
            "estimated_cost": self.estimated_cost,
            "errors": len(self.errors)
        }