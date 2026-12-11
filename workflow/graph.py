
from langgraph.graph import (
    StateGraph,
    START,
    END
)

from workflow.graph_state import GraphState

from workflow.nodes import (
    recon_node,
    scanning_node,
    make_validation_node,
    risk_node,
    reporting_node,
    finalize_node
)

from workflow.router import (
    route_after_stage
)

def build_workflow(client, config):

    builder = StateGraph(GraphState)

    builder.add_node(
        "recon",
        recon_node
    )

    builder.add_node(
        "scanning",
        scanning_node
    )

    builder.add_node(
        "validation",
        make_validation_node(
            client,
            config
        )
    )

    builder.add_node(
        "risk",
        risk_node
    )

    builder.add_node(
        "reporting",
        reporting_node
    )

    builder.add_node(
        "finalize",
        finalize_node
    )

    builder.add_edge(
        START,
        "recon"
    )

    builder.add_conditional_edges(
        "recon",
        route_after_stage,
        {
            "continue": "scanning",
            "stop": "finalize"
        }
    )

    builder.add_conditional_edges(
        "scanning",
        route_after_stage,
        {
            "continue": "validation",
            "stop": "finalize"
        }
    )

    builder.add_conditional_edges(
        "validation",
        route_after_stage,
        {
            "continue": "risk",
            "stop": "finalize"
        }
    )

    builder.add_conditional_edges(
        "risk",
        route_after_stage,
        {
            "continue": "reporting",
            "stop": "finalize"
        }
    )

    builder.add_edge(
        "reporting",
        "finalize"
    )

    builder.add_edge(
        "finalize",
        END
    )

    return builder.compile()