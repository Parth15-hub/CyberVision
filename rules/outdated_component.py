from app.models import Finding, Evidence, RuleOutcome
from rules.base_rule import BaseRule, RuleResult

class OutdatedComponentRule(BaseRule):
    name = "outdated_component_rule"
    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:

        record = context.get(
            "component_evidence", {}
        ).get(finding.title)

        if not record:
            return self.result(
                RuleOutcome.UNDECIDED,
                "No component evidence available."
            )

        if record.get("url") != finding.url:
            return self.result(
                RuleOutcome.UNDECIDED,
                "Component evidence URL mismatch."
            )

        if not record.get("independently_reviewed"):
            return self.result(
                RuleOutcome.UNDECIDED,
                "Component identity has not been verified."
            )

        component = record.get("component")
        installed_version = record.get(
            "installed_version"
        )

        advisory = record.get("advisory", {})
        if not component or not installed_version:
            return self.result(
                RuleOutcome.UNDECIDED,
                "Component or version unavailable."
            )

        if advisory.get("component") != component:
            return self.result(
                RuleOutcome.UNDECIDED,
                "Advisory component mismatch."
            )

        if not advisory.get("trusted"):
            return self.result(
                RuleOutcome.UNDECIDED,
                "Advisory has not been reviewed."
            )

        affected = advisory.get(
            "affected_versions", []
        )

        unaffected = advisory.get(
            "unaffected_versions", []
        )

        evidence = Evidence(
            description=(
                f"Component: {component}; "
                f"installed version: {installed_version}; "
                f"advisory: {advisory.get('id', 'unknown')}"
            )
        )

        if (
            installed_version in affected
            and installed_version in unaffected
        ):
            return self.result(
                RuleOutcome.UNDECIDED,
                "Advisory contains contradictory evidence.",
                [evidence]
            )

        if installed_version in affected:
            return self.result(
                RuleOutcome.CONFIRMED,
                "Installed version matches an explicitly "
                "affected version.",
                [evidence]
            )

        if installed_version in unaffected:
            return self.result(
                RuleOutcome.REFUTED,
                "Installed version is explicitly identified "
                "as unaffected by this advisory.",
                [evidence]
            )

        return self.result(
            RuleOutcome.UNDECIDED,
            "Version is not covered by available evidence.",
            [evidence]
        )