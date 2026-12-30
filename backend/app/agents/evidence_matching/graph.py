from langgraph.graph import StateGraph

from app.agents.evidence_matching.state import EvidenceMatchingState
from app.agents.evidence_matching.nodes.evidence_search import evidence_search
from app.agents.evidence_matching.nodes.relevance_scoring import relevance_scoring
from app.agents.evidence_matching.nodes.validity_check import validity_check
from app.agents.evidence_matching.nodes.compliance_assess import compliance_assess
from app.agents.evidence_matching.nodes.gap_analysis import gap_analysis


def create_evidence_matching_graph() -> StateGraph:
    graph = StateGraph(EvidenceMatchingState)

    graph.add_node("evidence_search", evidence_search)
    graph.add_node("relevance_scoring", relevance_scoring)
    graph.add_node("validity_check", validity_check)
    graph.add_node("compliance_assess", compliance_assess)
    graph.add_node("gap_analysis", gap_analysis)

    graph.add_edge("evidence_search", "relevance_scoring")
    graph.add_edge("relevance_scoring", "validity_check")
    graph.add_edge("validity_check", "compliance_assess")
    graph.add_edge("compliance_assess", "gap_analysis")

    graph.set_entry_point("evidence_search")
    graph.set_finish_point("gap_analysis")

    return graph
