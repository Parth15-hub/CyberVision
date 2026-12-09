
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


class DemoState(TypedDict):
    message: str


def first_node(state):
    return {
        "message": state["message"] + " Recon"
    }


def second_node(state):
    return {
        "message": state["message"] + " Scanning"
    }


builder = StateGraph(DemoState)

builder.add_node("first", first_node)
builder.add_node("second", second_node)

builder.add_edge(START, "first")
builder.add_edge("first", "second")
builder.add_edge("second", END)

graph = builder.compile()

result = graph.invoke({
    "message": "CyberVision"
})

print(result)
