from app.models import (
    Finding,
    Evidence,
    RuleOutcome
)

from rules.base_rule import (
    BaseRule,
    RuleResult
)

from rules.soft404 import (
    compare_recorded_responses
)

class ExposedFileRule(BaseRule):
    name = "exposed_file_rule"

    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:

        response = context.get(
            "responses", {}
        ).get(finding.url)

        if not response:
            return self.result(
                RuleOutcome.UNDECIDED,
                "No recorded resource response."
            )

        if not response.get("complete"):
            return self.result(
                RuleOutcome.UNDECIDED,
                "Incomplete resource response."
            )

        status = response.get(
            "status_code"
        )

        evidence = Evidence(
            description=(
                "Recorded resource response."
            ),
            status_code=status
        )

        if status in (404, 410):
            return self.result(
             RuleOutcome.REFUTED,
                "Resource was not available "
                "in the recorded response.",
                [evidence]
            )

        if status != 200:
            return self.result(
                RuleOutcome.UNDECIDED,
                "Response does not establish "
                "resource exposure.",
                [evidence]
            )

        baseline = context.get(
            "not_found_baseline", {}
        )

        comparison = compare_recorded_responses(
            response,
            baseline
        )

        if (
            baseline.get("status_code") == 200
            and comparison["comparable"]
            and comparison["identical"]
        ):

            return self.result(
                RuleOutcome.REFUTED,
                "Response matches the recorded "
                "soft-404 baseline.",
                [evidence]
            )

        reviewed_resources = context.get(
            "independently_verified_resources",
            []
        )

        if finding.url in reviewed_resources:
            return self.result(
                RuleOutcome.CONFIRMED,
                "Independent resource evidence "
                "supports the exposure claim.",
                [evidence]
            )

        return self.result(
            RuleOutcome.UNDECIDED,
            "HTTP 200 alone does not prove "
            "that the resource is exposed.",
            [evidence]
        )