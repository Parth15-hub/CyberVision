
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
        tmp_path / "api_test.db"
    )

    modules = [
        "workflow.nodes",
        "agents.risk_agent",
        "agents.validation_agent",
        "agents.reporting_agent",
        "services.evidence_service"
    ]

    for module_name in modules:

        module = importlib.import_module(
            module_name
        )

        monkeypatch.setattr(
            module,
            "EVIDENCE_DIR",
            tmp_path / "evidence"
        )

    # Day 10: Isolate generated reports

    report_modules = [
        "agents.reporting_agent",
        "api.routes.reports"
    ]

    for module_name in report_modules:

        module = importlib.import_module(
            module_name
        )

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


def test_root(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "CyberVision"


def test_health(client):

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_available_modes(client):

    response = client.get("/api/modes")

    assert response.status_code == 200

    modes = {
        item["mode"]
        for item in response.json()
    }

    assert modes == {"M0", "M1", "M2", "M3"}


@pytest.mark.parametrize(
    "mode, expected_calls",
    [
        ("M0", 0),
        ("M1", 0),
        ("M2", 9),
        ("M3", 3)
    ]
)
def test_create_scan_modes(client, mode, expected_calls):

    response = client.post(
        "/api/scans",
        json={
            "lab": "juice_shop",
            "mode": mode,
            "offline": True
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["status"] == "completed"
    assert data["mode"] == mode
    assert data["total_findings"] == 9
    assert data["total_verdicts"] == 9
    assert data["total_risk_assessments"] == 9
    assert data["llm_calls"] == expected_calls
    assert data["estimated_cost"] == 0


def test_invalid_mode(client):

    response = client.post(
        "/api/scans",
        json={
            "lab": "juice_shop",
            "mode": "M9",
            "offline": True
        }
    )

    assert response.status_code == 422


def test_external_target_rejected(client):

    response = client.post(
        "/api/scans",
        json={
            "lab": "external_website",
            "mode": "M3",
            "offline": True
        }
    )

    assert response.status_code == 422


def test_live_execution_rejected(client):

    response = client.post(
        "/api/scans",
        json={
            "lab": "juice_shop",
            "mode": "M3",
            "offline": False
        }
    )

    assert response.status_code == 422


def test_scan_history(client, completed_scan):

    response = client.get("/api/scans")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1

    assert (
        data["scans"][0]["run_id"]
        == completed_scan["run_id"]
    )


def test_scan_details(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_findings"] == 9
    assert data["total_verdicts"] == 9


def test_scan_findings(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/findings"
    )

    assert response.status_code == 200
    assert response.json()["total"] == 9


def test_scan_verdicts(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/verdicts"
    )

    assert response.status_code == 200
    assert response.json()["total"] == 9


def test_scan_risks(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/risks"
    )

    assert response.status_code == 200

    assert (
        response.json()["summary"]["total_assessments"]
        == 9
    )


def test_scan_workflow(client, completed_scan):

    run_id = completed_scan["run_id"]

    response = client.get(
        f"/api/scans/{run_id}/workflow"
    )

    assert response.status_code == 200

    # Day 10: Updated six-node workflow

    assert response.json()["visited_nodes"] == [
        "recon",
        "scanning",
        "validation",
        "risk",
        "reporting",
        "finalize"
    ]


def test_unknown_scan(client):

    run_id = str(uuid4())

    response = client.get(
        f"/api/scans/{run_id}"
    )

    assert response.status_code == 404


def test_invalid_uuid(client):

    response = client.get(
        "/api/scans/not-a-valid-uuid"
    )

    assert response.status_code == 422


def test_invalid_pagination(client):

    response = client.get(
        "/api/scans?limit=1000"
    )

    assert response.status_code == 422


def test_openapi_documentation(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    assert (
        "/api/scans"
        in response.json()["paths"]
    )
