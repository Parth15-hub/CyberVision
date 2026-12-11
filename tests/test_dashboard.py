
import importlib

from uuid import uuid4

import pytest

from fastapi.testclient import TestClient
from api.main import app

import app.database as database


@pytest.fixture
def client(monkeypatch, tmp_path):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "dashboard_test.db"
    )

    modules = [
        "workflow.nodes",
        "agents.risk_agent",
        "agents.validation_agent",
        "agents.reporting_agent",
        "services.evidence_service"
    ]

    for name in modules:

        module = importlib.import_module(name)

        monkeypatch.setattr(
            module,
            "EVIDENCE_DIR",
            tmp_path / "evidence"
        )

    report_modules = [
        "agents.reporting_agent",
        "api.routes.reports"
    ]

    for name in report_modules:

        module = importlib.import_module(name)

        monkeypatch.setattr(
            module,
            "REPORTS_DIR",
            tmp_path / "reports"
        )

    with TestClient(app) as test_client:

        yield test_client


@pytest.fixture
def completed_scan(client):

    response = client.post(
        "/api/scans",
        json={
            "lab": "juice_shop",
            "mode": "M3",
            "offline": True
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "completed"

    return data


def test_dashboard_page(client):

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "CyberVision" in response.text


def test_dashboard_css(client):

    response = client.get(
        "/static/css/dashboard.css"
    )

    assert response.status_code == 200


def test_dashboard_javascript(client):

    response = client.get(
        "/static/js/dashboard.js"
    )

    assert response.status_code == 200


def test_reporting_workflow(completed_scan):

    assert completed_scan["visited_nodes"] == [
        "recon",
        "scanning",
        "validation",
        "risk",
        "reporting",
        "finalize"
    ]


def test_html_download(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/reports/html"
    )

    assert response.status_code == 200

    assert "CyberVision" in response.text

    assert "attachment" in response.headers[
        "content-disposition"
    ]


def test_pdf_download(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/reports/pdf"
    )

    assert response.status_code == 200

    assert response.content.startswith(b"%PDF")

    assert "application/pdf" in response.headers[
        "content-type"
    ]


def test_unknown_report(client):

    run_id = str(uuid4())

    response = client.get(
        f"/api/scans/{run_id}/reports/pdf"
    )

    assert response.status_code == 404


def test_invalid_report_format(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/reports/exe"
    )

    assert response.status_code == 422
