from typing import TypedDict
from app.state import ScanState

class GraphState(TypedDict):
    scan: ScanState
    context: dict
    offline: bool
    visited_nodes: list[str]