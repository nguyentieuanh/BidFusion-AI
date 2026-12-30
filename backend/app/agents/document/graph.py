from langgraph.graph import StateGraph

from app.agents.document.state import DocumentState
from app.agents.document.nodes.dependency_plan import dependency_plan
from app.agents.document.nodes.generate_capability import generate_capability
from app.agents.document.nodes.generate_proposal import generate_proposal
from app.agents.document.nodes.fill_forms import fill_forms
from app.agents.document.nodes.cross_doc_qa import cross_doc_qa


def create_document_graph() -> StateGraph:
    graph = StateGraph(DocumentState)

    graph.add_node("dependency_plan", dependency_plan)
    graph.add_node("generate_capability", generate_capability)
    graph.add_node("generate_proposal", generate_proposal)
    graph.add_node("fill_forms", fill_forms)
    graph.add_node("cross_doc_qa", cross_doc_qa)

    graph.add_edge("dependency_plan", "generate_capability")
    graph.add_edge("dependency_plan", "generate_proposal")
    graph.add_edge("dependency_plan", "fill_forms")
    graph.add_edge("generate_capability", "cross_doc_qa")
    graph.add_edge("generate_proposal", "cross_doc_qa")
    graph.add_edge("fill_forms", "cross_doc_qa")

    graph.set_entry_point("dependency_plan")
    graph.set_finish_point("cross_doc_qa")

    return graph
