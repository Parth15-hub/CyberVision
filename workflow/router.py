from typing import Literal
from workflow.graph_state import GraphState

def route_after_stage(
    graph_state: GraphState
) -> Literal["continue", "stop"]:
    scan = graph_state["scan"]
    if scan.errors:
        return "stop"

    if scan.run.status == "failed":
        return "stop"
    return "continue"