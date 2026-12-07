from app.models import Finding
from rules.base_rule import BaseRule, RuleResult
from rules.reviewed_evidence import (
    evaluate_reviewed_evidence
)

class ReflectedXSSRule(BaseRule):
    name = "reflected_xss_rule"
    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:

        return evaluate_reviewed_evidence(
            rule=self,
            finding=finding,
            context=context,
            context_key="xss_evidence"
        )