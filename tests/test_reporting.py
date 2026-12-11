
import importlib
import pytest

from app.models import (
    Finding,
    Verdict,
    ScanRun,
    VerificationMode,
    DecisionSource,
    RuleOutcome,
    VerdictStatus
)

from app.state import ScanState
from risk.scoring import calculate_risk

from agents.reporting_agent import (
    build_report_data,
    reporting_agent
)

from reporting.html_report import generate_html_report
from reporting.pdf_report import generate_pdf_report


@pytest.fixture
def sample_state():

    state = ScanState(
        run=ScanRun(
            target="http://127.0.0.1:3000",
            mode=VerificationMode.HYBRID,
            status="running"
        )
    )

    state.target_profile = {
        "dataset_type": "synthetic"
    }

    finding = Finding(
        run_id=state.run.run_id,
        vulnerability_type="other",
        title="Synthetic security finding",
        url="http://127.0.0.1:3000/",
        severity="high"
    )

    verdict = Verdict(
        finding_id=finding.finding_id,
        status=VerdictStatus.CONFIRMED,
        rule_outcome=RuleOutcome.CONFIRMED,
        decision_source=DecisionSource.RULE,
        explanation="Synthetic reviewed observation."
    )

    state.findings.append(finding)
    state.verdicts.append(verdict)

    state.risk_scores.append(
        calculate_risk(finding, verdict)
    )

    return state


def test_report_data(sample_state):

    data = build_report_data(sample_state)

    assert data["summary"]["Total findings"] == 1
    assert data["summary"]["Confirmed"] == 1
    assert len(data["findings"]) == 1


def test_html_generation(sample_state, tmp_path):

    data = build_report_data(sample_state)

    path = generate_html_report(
        data,
        tmp_path / "report.html"
    )

    assert path.exists()

    content = path.read_text(encoding="utf-8")

    assert "CyberVision" in content
    assert "Synthetic security finding" in content


def test_html_escaping(sample_state, tmp_path):

    sample_state.findings[0].title = (
        "<script>example</script>"
    )

    data = build_report_data(sample_state)

    path = generate_html_report(
        data,
        tmp_path / "report.html"
    )

    content = path.read_text(encoding="utf-8")

    assert "<script>example</script>" not in content
    assert "&lt;script&gt;" in content


def test_pdf_generation(sample_state, tmp_path):

    data = build_report_data(sample_state)

    path = generate_pdf_report(
        data,
        tmp_path / "report.pdf"
    )

    assert path.exists()
    assert path.read_bytes().startswith(b"%PDF")


def test_reporting_agent(
    sample_state,
    monkeypatch,
    tmp_path
):

    module = importlib.import_module(
        "agents.reporting_agent"
    )

    monkeypatch.setattr(
        module,
        "REPORTS_DIR",
        tmp_path / "reports"
    )

    monkeypatch.setattr(
        module,
        "EVIDENCE_DIR",
        tmp_path / "evidence"
    )

    result = reporting_agent(sample_state)

    assert not result.errors

    folder = (
        tmp_path
        / "reports"
        / result.run.run_id
    )

    assert (folder / "report.html").exists()
    assert (folder / "report.pdf").exists()

    assert result.report_path is not None

    manifest = (
        tmp_path
        / "evidence"
        / result.run.run_id
        / "reporting.json"
    )

    assert manifest.exists()


def test_reporting_skips_failed_run(sample_state):

    sample_state.errors.append(
        "Previous stage failed."
    )

    sample_state.run.status = "failed"

    result = reporting_agent(sample_state)

    assert result.run.status == "failed"
    assert result.report_path is None


def test_missing_verdict_requires_review(sample_state):

    sample_state.verdicts = []

    data = build_report_data(sample_state)

    assert data["findings"][0][
        "requires_manual_review"
    ] is True


def test_report_handles_empty_findings(sample_state):

    sample_state.findings = []
    sample_state.verdicts = []
    sample_state.risk_scores = []

    data = build_report_data(sample_state)

    assert data["summary"]["Total findings"] == 0
    assert data["findings"] == []
