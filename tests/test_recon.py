import importlib
import pytest

from app.models import (
    ScanRun,
    VerificationMode
)

from app.state import ScanState
from utils.scope import (
    get_lab_target,
    validate_target
)

from utils.html_parser import parse_html
from utils.technology import (
    identify_technologies
)

from agents.recon_agent import (
    inspect_security_headers,
    create_scan_plan
)


def test_allowed_lab():
    target = get_lab_target("juice_shop")
    assert target == "http://127.0.0.1:3000"

def test_unknown_lab():
    with pytest.raises(ValueError):
        get_lab_target("unknown_lab")

def test_external_target_rejected():
    with pytest.raises(ValueError):
        validate_target("https://example.com")

def test_html_parser():
    html = """
    <html>
        <head>
            <title>Test Lab</title>
        </head>
        <body>
            <form method="post"></form>
            <script></script>
        </body>
    </html>
    """

    profile = parse_html(html)
    assert profile["page_title"] == "Test Lab"
    assert profile["form_count"] == 1
    assert profile["javascript_present"] is True

def test_technology_detection():
    headers = {
        "Server": "Apache"
    }

    technologies = identify_technologies(
        headers,
        {}
    )
    assert technologies[0]["name"] == "Apache"


def test_header_observations():
    headers = {
        "X-Frame-Options": "DENY"
    }

    result = inspect_security_headers(
        headers
    )

    assert result["X-Frame-Options"]["present"]
    assert not result[
        "Content-Security-Policy"
    ]["present"]

def test_scan_plan():
    profile = {
        "form_count": 1,
        "javascript_present": True,
        "technologies": [
            {"name": "Angular"}
        ]
    }

    plan = create_scan_plan(profile)
    assert "security_header_review" in plan
    assert "form_related_finding_review" in plan
    assert (
        "component_version_evidence_review"
        in plan
    )

def test_recon_agent(
    monkeypatch,
    tmp_path
):

    module = importlib.import_module(
        "agents.recon_agent"
    )

    def mock_http(url):
        return {
            "url": url,
            "status_code": 200,
            "response_time_ms": 10,
            "response_size": 100,
            "content_type": "text/html",
            "redirect_detected": False,
            "headers": {},
            "html": "<title>Test Lab</title>"
        }

    monkeypatch.setattr(
        module,
        "inspect_http",
        mock_http
    )

    monkeypatch.setattr(
        module,
        "EVIDENCE_DIR",
        tmp_path
    )

    run = ScanRun(
        target="http://127.0.0.1:3000",
        mode=VerificationMode.HYBRID
    )

    state = ScanState(run=run)
    result = module.recon_agent(state)
    assert not result.errors

    assert (
        result.target_profile["page_title"]
        == "Test Lab"
    )

    assert len(result.scan_plan) > 0
    assert (
        tmp_path
        / run.run_id
        / "recon.json"
    ).exists()