from langgraph.graph import StateGraph

from app.agents.understanding.state import UnderstandingState
from app.agents.understanding.nodes.structure_detection import structure_detection
from app.agents.understanding.nodes.section_extraction import section_extraction
from app.agents.understanding.nodes.requirement_decompose import requirement_decompose
from app.agents.understanding.nodes.requirement_classify import requirement_classify
from app.agents.understanding.nodes.parameter_extraction import parameter_extraction
from app.agents.understanding.nodes.ambiguity_detection import ambiguity_detection


def create_understanding_graph() -> StateGraph:
    graph = StateGraph(UnderstandingState)

    graph.add_node("structure_detection", structure_detection)
    graph.add_node("section_extraction", section_extraction)
    graph.add_node("requirement_decompose", requirement_decompose)
    graph.add_node("requirement_classify", requirement_classify)
    graph.add_node("parameter_extraction", parameter_extraction)
    graph.add_node("ambiguity_detection", ambiguity_detection)

    graph.add_edge("structure_detection", "section_extraction")
    graph.add_edge("section_extraction", "requirement_decompose")
    graph.add_edge("requirement_decompose", "requirement_classify")
    graph.add_edge("requirement_classify", "parameter_extraction")
    graph.add_edge("parameter_extraction", "ambiguity_detection")

    graph.set_entry_point("structure_detection")
    graph.set_finish_point("ambiguity_detection")

    return graph
