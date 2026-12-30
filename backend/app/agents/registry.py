from typing import Any, Callable

from langgraph.graph import StateGraph

AgentFactory = Callable[[], StateGraph]

_registry: dict[str, AgentFactory] = {}


def register_agent(name: str, factory: AgentFactory) -> None:
    _registry[name] = factory


def get_agent(name: str) -> StateGraph:
    factory = _registry.get(name)
    if factory is None:
        raise ValueError(f"Agent '{name}' not found. Available: {list(_registry.keys())}")
    return factory()


def list_agents() -> list[str]:
    return list(_registry.keys())


def _register_all() -> None:
    from app.agents.understanding.graph import create_understanding_graph
    from app.agents.evidence_matching.graph import create_evidence_matching_graph
    from app.agents.portfolio.graph import create_portfolio_graph
    from app.agents.document.graph import create_document_graph

    register_agent("understanding", create_understanding_graph)
    register_agent("evidence_matching", create_evidence_matching_graph)
    register_agent("portfolio", create_portfolio_graph)
    register_agent("document", create_document_graph)


_register_all()
