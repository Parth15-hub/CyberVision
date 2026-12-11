
import importlib
import json

from pathlib import Path

import pytest

from app.models import (
    ScanRun,
    VerificationMode
)

from app.state import ScanState

from llm.config import LLMConfig
from llm.mock_client import MockLLMClient

from workflow.graph import build_workflow
from workflow.router import route_after_stage

import app.database as database


FIXTURE_DIR = (
    Path(__file__).resolve().parent.parent
    / "experiments"
    / "day6_fixtures"
)


@pytest.fixture
def isolated_environment(monkeypatch, tmp_path):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test.db"
    )

    for module_name in [
        "workflow.nodes",
        "agents.risk_agent",
        "agents.validation_agent"
    ]:

        module = importlib.import_module(
            module_name
        )

        monkeypatch.setattr(
            module,
            "EVIDENCE_DIR",
            tmp_path / "evidence"
        )

    database.initialize_database()

    return tmp_path


def make_graph_state(
    mode=VerificationMode.HYBRID,
    offline=True
):

    context = json.loads(
        (
            FIXTURE_DIR
            / "verification_context.json"
        ).read_text(encoding="utf-8")
    )

    run = ScanRun(
        target=context["target"],
        mode=mode,
        status="running"
    )

    state = ScanState(run=run)

    return {
        "scan": state,
        "context": context,
        "offline": offline,
        "visited_nodes": []
    }


def test_router_success():

    state = make_graph_state()

    assert route_after_stage(state) == "continue"


def test_router_failure():

    state = make_graph_state()

    state["scan"].errors.append(
        "Synthetic failure"
    )

    assert route_after_stage(state) == "stop"


def test_graph_compiles():

    graph = build_workflow(
        MockLLMClient(),
        LLMConfig()
    )

    assert graph is not None


def test_graph_execution(isolated_environment):

    graph_state = make_graph_state()

    database.save_scan_run(
        graph_state["scan"].run
    )

    graph = build_workflow(
        MockLLMClient(),
        LLMConfig()
    )

    result = graph.invoke(graph_state)

    scan = result["scan"]

    assert scan.run.status == "completed"
    assert len(scan.findings) == 9
    assert len(scan.verdicts) == 9
    assert len(scan.risk_scores) == 9
    assert scan.llm_calls == 3

    assert result["visited_nodes"] == [
        "recon",
        "scanning",
        "validation",
        "risk",
        "reporting",
        "finalize"
    ]


def test_graph_failure_routing(
    isolated_environment,
    monkeypatch
):

    module = importlib.import_module(
        "workflow.nodes"
    )

    def failed_recon(scan):

        scan.errors.append(
            "Simulated local connection failure"
        )

        scan.run.status = "failed"

        return scan

    monkeypatch.setattr(
        module,
        "recon_agent",
        failed_recon
    )

    graph_state = make_graph_state(
        offline=False
    )

    database.save_scan_run(
        graph_state["scan"].run
    )

    graph = build_workflow(
        MockLLMClient(),
        LLMConfig()
    )

    result = graph.invoke(graph_state)

    assert result["scan"].run.status == "failed"

    assert result["visited_nodes"] == [
        "recon",
        "finalize"
    ]

    assert not result["scan"].findings
    assert result["scan"].llm_calls == 0


@pytest.mark.parametrize(
    "mode, expected_calls",
    [
        (VerificationMode.RAW, 0),
        (VerificationMode.RULES_ONLY, 0),
        (VerificationMode.LLM_ONLY, 9),
        (VerificationMode.HYBRID, 3)
    ]
)
def test_workflow_modes(
    isolated_environment,
    mode,
    expected_calls
):

    graph_state = make_graph_state(mode=mode)

    database.save_scan_run(
        graph_state["scan"].run
    )

    graph = build_workflow(
        MockLLMClient(),
        LLMConfig()
    )

    result = graph.invoke(graph_state)

    assert result["scan"].run.status == "completed"

    assert (
        result["scan"].llm_calls
        == expected_calls
    )

    assert len(result["scan"].risk_scores) == 9


def test_workflow_evidence(isolated_environment):

    graph_state = make_graph_state()

    run_id = graph_state["scan"].run.run_id

    database.save_scan_run(
        graph_state["scan"].run
    )

    graph = build_workflow(
        MockLLMClient(),
        LLMConfig()
    )

    graph.invoke(graph_state)

    folder = (
        isolated_environment
        / "evidence"
        / run_id
    )

    for filename in [
        "validation.json",
        "risk.json",
        "state.json",
        "workflow.json"
    ]:

        assert (folder / filename).exists()
