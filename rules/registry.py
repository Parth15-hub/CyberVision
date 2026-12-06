from app.models import VulnerabilityType
from rules.base_rule import BaseRule
from rules.security_headers import (
    SecurityHeaderRule
)

from rules.exposed_file import (
    ExposedFileRule
)

RULE_REGISTRY = {
    VulnerabilityType.MISSING_HEADER:
        SecurityHeaderRule(),
    VulnerabilityType.EXPOSED_FILE:
        ExposedFileRule()

}

def get_rule(
    vulnerability_type: VulnerabilityType
) -> BaseRule | None:
    return RULE_REGISTRY.get(
        vulnerability_type
    )

def available_rules() -> list[str]:
    return [
        rule.name
        for rule in RULE_REGISTRY.values()
    ]