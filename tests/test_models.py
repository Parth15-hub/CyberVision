import pytest
from pydantic import ValidationError
from app.models import (
    Finding,
    Evidence,
    Severity,
    ScanRun,
    VerificationMode,
    VulnerabilityType
)

from app.state import ScanState
def test_create_finding():
    finding = Finding(
        run_id="test-run",
        vulnerability_type=(
            VulnerabilityType.MISSING_HEADER
        ),
        title="Example header finding",
        url="http://127.0.0.1:3000/",
        severity=Severity.LOW
    )
    assert finding.severity == Severity.LOW
    assert finding.finding_id is not None

def test_invalid_severity():
    with pytest.raises(ValidationError):
        Finding(
            run_id="test-run",
            vulnerability_type="other",
            title="Invalid severity",
            url="http://127.0.0.1:3000/",
            severity="extreme"
        )

def test_invalid_status_code():
    with pytest.raises(ValidationError):
        Evidence(
            description="Invalid response",
            status_code=999
        )

def test_unique_ids():
    first = ScanRun(
        target="Local fixtures",
        mode=VerificationMode.HYBRID
    )
    second = ScanRun(
        target="Local fixtures",
        mode=VerificationMode.HYBRID
    )
    assert first.run_id != second.run_id

def test_state_logging():
    run = ScanRun(
        target="Local fixtures",
        mode=VerificationMode.HYBRID
    )

    state = ScanState(run=run)
    state.add_log(
        "test_agent",
        "Test message"
    )
    
    assert len(state.logs) == 1
    assert state.logs[0].agent == "test_agent"