from app.models import Finding, Evidence, RuleOutcome
from rules.base_rule import BaseRule, RuleResult

def evaluate_reviewed_evidence(
    rule: BaseRule,
    finding: Finding,
    context: dict,
    context_key: str
) -> RuleResult:
    records = context.get(context_key, {})
    record = records.get(finding.title)

    if not record:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "No reviewed evidence available."
        )

    if record.get("url") != finding.url:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Evidence URL mismatch."
        )

    if record.get("parameter") != finding.parameter:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Evidence parameter mismatch."
        )

    if record.get("complete") is not True:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Evidence is incomplete."
        )

    if record.get("independently_reviewed") is not True:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Independent review is unavailable."
        )
    supports_claim = record.get("supports_claim")
    contradicts_claim = record.get("contradicts_claim")

    if (
        supports_claim is not True
        and supports_claim is not False
    ):
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Supporting evidence is unspecified."
        )

    if (
        contradicts_claim is not True
        and contradicts_claim is not False
    ):
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Contradictory evidence is unspecified."
        )

    observation = record.get("observation")
    if not isinstance(observation, str) or not observation.strip():
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Evidence description is unavailable."
        )

    evidence = Evidence(
        description=observation
    )

    if supports_claim and contradicts_claim:
        return rule.result(
            RuleOutcome.UNDECIDED,
            "Reviewed evidence is contradictory.",
            [evidence]
        )

    if supports_claim:
        return rule.result(
            RuleOutcome.CONFIRMED,
            "Independent laboratory review supports "
            "the recorded claim.",
            [evidence]
        )

    if contradicts_claim:
        return rule.result(
            RuleOutcome.REFUTED,
            "Independent laboratory review contradicts "
            "the recorded claim.",
            [evidence]
        )

    return rule.result(
        RuleOutcome.UNDECIDED,
        "Available evidence is inconclusive.",
        [evidence]
    )
