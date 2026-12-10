
import importlib
import pytest

from app.models import (
    Finding,
    Verdict,
    Severity,
    VerdictStatus,
    DecisionSource,
    RuleOutcome,
    ScanRun,
    VerificationMode
)

from app.state import ScanState

from risk.scoring import (
    get_base_score,
    classify_risk,
    calculate_risk
)

from risk.prioritization import (
    prioritize_findings,
    summarize_risks
)


def make_finding(severity=Severity.HIGH):

    return Finding(
        run_id="risk-test",
        vulnerability_type="other",
        title="Synthetic risk observation",
        url="http://127.0.0.1:3000/",
        severity=severity
    )


def make_verdict(
    finding,
    status=VerdictStatus.CONFIRMED,
    outcome=RuleOutcome.CONFIRMED
):

    return Verdict(
        finding_id=finding.finding_id,
        status=status,
        rule_outcome=outcome,
        decision_source=DecisionSource.RULE,
        explanation="Synthetic test verdict."
    )


def test_base_severity_score():

    assert get_base_score(Severity.HIGH) == 8.0


@pytest.mark.parametrize(
    "score, expected",
    [
        (0.0, Severity.INFO),
        (3.0, Severity.LOW),
        (4.0, Severity.MEDIUM),
        (7.0, Severity.HIGH),
        (9.0, Severity.CRITICAL)
    ]
)
def test_risk_classification(score, expected):

    assert classify_risk(score) == expected


def test_confirmed_risk():

    finding = make_finding()
    verdict = make_verdict(finding)

    result = calculate_risk(finding, verdict)

    assert result.final_score == 8.0
    assert result.verification_weight == 1.0


def test_refuted_risk():

    finding = make_finding()

    verdict = make_verdict(
        finding,
        VerdictStatus.UNCONFIRMED,
        RuleOutcome.REFUTED
    )

    result = calculate_risk(finding, verdict)

    assert result.final_score == 0.0


def test_unresolved_risk():

    finding = make_finding()

    verdict = make_verdict(
        finding,
        VerdictStatus.LIKELY,
        RuleOutcome.UNDECIDED
    )

    result = calculate_risk(finding, verdict)

    assert result.final_score == 4.0


def test_pending_risk():

    finding = make_finding()

    verdict = make_verdict(
        finding,
        VerdictStatus.PENDING,
        None
    )

    result = calculate_risk(finding, verdict)

    assert result.final_score == 4.0


def test_mismatched_finding_verdict():

    finding = make_finding()
    another_finding = make_finding()

    verdict = make_verdict(another_finding)

    with pytest.raises(ValueError):
        calculate_risk(finding, verdict)


def test_risk_prioritization():

    low = make_finding(Severity.LOW)
    high = make_finding(Severity.HIGH)

    low_risk = calculate_risk(
        low,
        make_verdict(low)
    )

    high_risk = calculate_risk(
        high,
        make_verdict(high)
    )

    results = prioritize_findings([
        low_risk,
        high_risk
    ])

    assert results[0].final_score == 8.0
    assert results[1].final_score == 3.0


def test_empty_risk_summary():

    summary = summarize_risks([])

    assert summary["total_assessments"] == 0
    assert summary["average_score"] == 0.0


def test_risk_agent(monkeypatch, tmp_path):

    module = importlib.import_module(
        "agents.risk_agent"
    )

    monkeypatch.setattr(
        module,
        "EVIDENCE_DIR",
        tmp_path
    )

    run = ScanRun(
        target="Local fixtures",
        mode=VerificationMode.HYBRID
    )

    state = ScanState(run=run)

    finding = make_finding()
    finding.run_id = run.run_id

    state.findings.append(finding)
    state.verdicts.append(make_verdict(finding))

    result = module.risk_agent(state)

    assert not result.errors
    assert len(result.risk_scores) == 1

    assert (
        tmp_path / run.run_id / "risk.json"
    ).exists()


def test_missing_verdict_fails():

    module = importlib.import_module(
        "agents.risk_agent"
    )

    state = ScanState(
        run=ScanRun(
            target="Local fixtures",
            mode=VerificationMode.HYBRID
        )
    )

    finding = make_finding()
    finding.run_id = state.run.run_id

    state.findings.append(finding)

    result = module.risk_agent(state)

    assert result.errors
    assert result.run.status == "failed"


def test_unconfirmed_without_refutation():

    finding = make_finding()

    verdict = make_verdict(
        finding,
        VerdictStatus.UNCONFIRMED,
        None
    )

    result = calculate_risk(finding, verdict)

    assert result.final_score == 4.0
