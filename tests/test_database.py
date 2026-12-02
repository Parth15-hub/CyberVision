from app import database

from app.models import (
    ScanRun,
    Finding,
    Verdict,
    Severity,
    VerificationMode,
    VulnerabilityType,
    VerdictStatus,
    DecisionSource
)


def test_database_operations(
    tmp_path,
    monkeypatch
):
    test_database = tmp_path / "test.db"
    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        test_database
    )

    database.initialize_database()
    run = ScanRun(
        target="Local fixtures",
        mode=VerificationMode.HYBRID
    )

    database.save_scan_run(run)
    finding = Finding(
        run_id=run.run_id,
        vulnerability_type=(
            VulnerabilityType.MISSING_HEADER
        ),
        title="Test finding",
        url="http://127.0.0.1:3000/",
        severity=Severity.LOW
    )

    database.save_finding(finding)
    verdict = Verdict(
        finding_id=finding.finding_id,
        status=VerdictStatus.LIKELY,
        decision_source=DecisionSource.MANUAL,
        explanation="Synthetic database test."
    )

    database.save_verdict(verdict)
    findings = database.get_findings(
        run.run_id
    )

    verdicts = database.get_verdicts(
        finding.finding_id
    )

    assert len(findings) == 1
    assert len(verdicts) == 1
    assert findings[0].title == "Test finding"
    assert verdicts[0].status == VerdictStatus.LIKELY