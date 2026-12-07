from app.models import Finding
from rules.base_rule import BaseRule, RuleResult
from rules.reviewed_evidence import (
    evaluate_reviewed_evidence
)

class SQLInjectionRule(BaseRule):
    name = "sql_injection_rule"
    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:

        return evaluate_reviewed_evidence(
            rule=self,
            finding=finding,
            context=context,
            context_key="sqli_evidence"
        )