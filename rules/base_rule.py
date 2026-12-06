from abc import ABC, abstractmethod
from pydantic import BaseModel, Field
from app.models import (
    Finding,
    Evidence,
    RuleOutcome
)

class RuleResult(BaseModel):
    rule_name: str
    outcome: RuleOutcome
    explanation: str
    evidence: list[Evidence] = Field(
        default_factory=list
    )

class BaseRule(ABC):
    name: str

    @abstractmethod
    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:
        """Evaluate a finding using supplied evidence."""
        raise NotImplementedError

    def result(
        self,
        outcome: RuleOutcome,
        explanation: str,
        evidence: list[Evidence] | None = None
    ) -> RuleResult:
        
        return RuleResult(
            rule_name=self.name,
            outcome=outcome,
            explanation=explanation,
            evidence=evidence or []
        )