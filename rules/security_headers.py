
from app.models import (
    Finding,
    Evidence,
    RuleOutcome
)

from rules.base_rule import (
    BaseRule,
    RuleResult
)


HEADER_MAPPING = {

    "content security policy":
        "Content-Security-Policy",

    "content-security-policy":
        "Content-Security-Policy",

    "referrer policy":
        "Referrer-Policy",

    "referrer-policy":
        "Referrer-Policy",

    "x-content-type-options":
        "X-Content-Type-Options",

    "x-frame-options":
        "X-Frame-Options",

    "permissions-policy":
        "Permissions-Policy",

    "strict-transport-security":
        "Strict-Transport-Security"
}


class SecurityHeaderRule(BaseRule):

    name = "security_header_rule"


    def identify_header(
        self,
        title: str
    ) -> str | None:

        text = title.lower()

        for keyword, header in (
            HEADER_MAPPING.items()
        ):

            if keyword in text:

                return header

        return None


    def evaluate(
        self,
        finding: Finding,
        context: dict
    ) -> RuleResult:

        header = self.identify_header(
            finding.title
        )

        if header is None:

            return self.result(

                RuleOutcome.UNDECIDED,

                "Required header could not "
                "be identified."

            )

        response = context.get(
            "responses", {}
        ).get(finding.url)

        if not response:

            return self.result(

                RuleOutcome.UNDECIDED,

                "No recorded response "
                "available."

            )

        if (

            not response.get("complete")

            or response.get("status_code") != 200

        ):

            return self.result(

                RuleOutcome.UNDECIDED,

                "A complete successful "
                "response is required."

            )

        if (

            header == "Strict-Transport-Security"

            and not finding.url.startswith(
                "https://"
            )

        ):

            return self.result(

                RuleOutcome.UNDECIDED,

                "HSTS applicability requires "
                "an HTTPS context."

            )

        headers = response.get("headers")

        if not isinstance(headers, dict):

            return self.result(

                RuleOutcome.UNDECIDED,

                "Response headers unavailable."

            )

        normalized = {

            key.lower(): value

            for key, value in headers.items()

        }

        evidence = Evidence(

            description=(
                f"Recorded observation "
                f"for {header}."
            ),

            status_code=response["status_code"]

        )

        if header.lower() in normalized:

            return self.result(

                RuleOutcome.REFUTED,

                f"{header} is present. "
                "The missing-header claim "
                "is contradicted.",

                [evidence]

            )

        return self.result(

            RuleOutcome.CONFIRMED,

            f"{header} is absent from "
            "the recorded response.",

            [evidence]

        )
