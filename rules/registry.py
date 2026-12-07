from app.models import VulnerabilityType
from rules.base_rule import BaseRule
from rules.security_headers import (
    SecurityHeaderRule
)

from rules.exposed_file import (
    ExposedFileRule
)

from rules.outdated_component import (
    OutdatedComponentRule
)

from rules.reflected_xss import (
    ReflectedXSSRule
)

from rules.sql_injection import (
    SQLInjectionRule
)

RULE_REGISTRY = {

    VulnerabilityType.MISSING_HEADER:
        SecurityHeaderRule(),
    VulnerabilityType.EXPOSED_FILE:
        ExposedFileRule(),
    VulnerabilityType.OUTDATED_COMPONENT:
        OutdatedComponentRule(),
    VulnerabilityType.XSS:
        ReflectedXSSRule(),
    VulnerabilityType.SQL_INJECTION:
        SQLInjectionRule()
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
