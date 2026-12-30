from typing import Any, TypedDict

from langgraph.graph import StateGraph


class BaseAgentState(TypedDict, total=False):
    errors: list[str]


def create_agent_graph(
    state_class: type,
    nodes: list[tuple[str, Any]],
    edges: list[tuple[str, str]],
    entry_point: str,
    finish_point: str | None = None,
) -> StateGraph:
    graph = StateGraph(state_class)

    for node_name, node_fn in nodes:
        graph.add_node(node_name, node_fn)

    for src, dst in edges:
        graph.add_edge(src, dst)

    graph.set_entry_point(entry_point)
    if finish_point:
        graph.set_finish_point(finish_point)

    return graph
