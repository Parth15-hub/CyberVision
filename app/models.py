from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field

def generate_id() -> str:
    return str(uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class VulnerabilityType(str, Enum):

    MISSING_HEADER = "missing_security_header"
    EXPOSED_FILE = "exposed_file"
    OUTDATED_COMPONENT = "outdated_component"
    XSS = "reflected_xss"
    SQL_INJECTION = "sql_injection"
    OTHER = "other"

class Severity(str, Enum):

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class VerdictStatus(str, Enum):

    PENDING = "pending"
    CONFIRMED = "confirmed"
    UNCONFIRMED = "unconfirmed"
    LIKELY = "likely"

class RuleOutcome(str, Enum):

    CONFIRMED = "confirmed"
    REFUTED = "refuted"
    UNDECIDED = "undecided"

class VerificationMode(str, Enum):

    RAW = "M0"
    RULES_ONLY = "M1"
    LLM_ONLY = "M2"
    HYBRID = "M3"

class DecisionSource(str, Enum):

    SCANNER = "scanner"
    RULE = "rule"
    LLM = "llm"
    MANUAL = "manual"

class Evidence(BaseModel):

    evidence_id: str = Field(
        default_factory=generate_id
    )

    description: str
    status_code: int | None = Field(
        default=None,
        ge=100,
        le=599
    )

    response_headers: dict[str, str] = Field(
        default_factory=dict
    )

    response_excerpt: str | None = None
    file_path: str | None = None
    created_at: datetime = Field(
        default_factory=utc_now
    )

class Finding(BaseModel):

    finding_id: str = Field(
        default_factory=generate_id
    )

    run_id: str
    vulnerability_type: VulnerabilityType
    title: str
    url: str
    severity: Severity
    description: str = ""
    parameter: str | None = None

    source_tools: list[str] = Field(
        default_factory=list
    )

    evidence: list[Evidence] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=utc_now
    )

class Verdict(BaseModel):

    verdict_id: str = Field(
        default_factory=generate_id
    )

    finding_id: str
    status: VerdictStatus = VerdictStatus.PENDING
    rule_outcome: RuleOutcome | None = None
    decision_source: DecisionSource
    explanation: str

    confidence: float | None = Field(
        default=None,
        ge=0,
        le=1
    )

    evidence: list[Evidence] = Field(
        default_factory=list
    )

    created_at: datetime = Field(
        default_factory=utc_now
    )

class RiskAssessment(BaseModel):

    finding_id: str
    base_score: float = Field(
        ge=0,
        le=10
    )

    verification_weight: float = Field(
        ge=0,
        le=1
    )

    final_score: float = Field(
        ge=0,
        le=10
    )

    severity: Severity


class ScanRun(BaseModel):
    run_id: str = Field(
        default_factory=generate_id
    )

    target: str
    mode: VerificationMode
    status: str = "pending"
    started_at: datetime = Field(
        default_factory=utc_now
    )

    completed_at: datetime | None = None

class ExecutionLog(BaseModel):
    agent: str
    message: str
    level: str = "INFO"

    timestamp: datetime = Field(
        default_factory=utc_now
    )
