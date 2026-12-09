
from app.models import (
    Finding,
    Verdict,
    Severity,
    VerdictStatus,
    RuleOutcome,
    RiskAssessment
)


BASE_SEVERITY_SCORES = {
    Severity.INFO: 0.0,
    Severity.LOW: 3.0,
    Severity.MEDIUM: 5.5,
    Severity.HIGH: 8.0,
    Severity.CRITICAL: 10.0
}


VERIFICATION_WEIGHTS = {
    VerdictStatus.CONFIRMED: 1.0,
    VerdictStatus.LIKELY: 0.5,
    VerdictStatus.PENDING: 0.5,
    VerdictStatus.UNCONFIRMED: 0.0
}


def get_base_score(
    severity: Severity
) -> float:

    return BASE_SEVERITY_SCORES.get(
        severity,
        0.0
    )


def get_verification_weight(
    verdict: Verdict
) -> float:

    if verdict.rule_outcome == RuleOutcome.REFUTED:
        return 0.0

    if verdict.rule_outcome == RuleOutcome.UNDECIDED:
        return 0.5

    if verdict.status == VerdictStatus.UNCONFIRMED:
        return 0.5

    return VERIFICATION_WEIGHTS.get(
        verdict.status,
        0.5
    )


def classify_risk(
    score: float
) -> Severity:

    if score >= 9.0:
        return Severity.CRITICAL

    if score >= 7.0:
        return Severity.HIGH

    if score >= 4.0:
        return Severity.MEDIUM

    if score > 0:
        return Severity.LOW

    return Severity.INFO


def calculate_risk(
    finding: Finding,
    verdict: Verdict
) -> RiskAssessment:

    if finding.finding_id != verdict.finding_id:

        raise ValueError(
            "Finding and verdict identifiers do not match."
        )

    base_score = get_base_score(
        finding.severity
    )

    weight = get_verification_weight(
        verdict
    )

    final_score = round(
        base_score * weight,
        2
    )

    return RiskAssessment(
        finding_id=finding.finding_id,
        base_score=base_score,
        verification_weight=weight,
        final_score=final_score,
        severity=classify_risk(final_score)
    )
