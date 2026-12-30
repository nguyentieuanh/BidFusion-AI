from langgraph.graph import StateGraph

from app.agents.portfolio.state import PortfolioState
from app.agents.portfolio.nodes.prepare_input import prepare_input
from app.agents.portfolio.nodes.run_solver import run_solver
from app.agents.portfolio.nodes.explain_portfolio import explain_portfolio
from app.agents.portfolio.nodes.competitive_analysis import competitive_analysis
from app.agents.portfolio.nodes.pricing_scenarios import pricing_scenarios


def create_portfolio_graph() -> StateGraph:
    graph = StateGraph(PortfolioState)

    graph.add_node("prepare_input", prepare_input)
    graph.add_node("run_solver", run_solver)
    graph.add_node("explain_portfolio", explain_portfolio)
    graph.add_node("competitive_analysis", competitive_analysis)
    graph.add_node("pricing_scenarios", pricing_scenarios)

    graph.add_edge("prepare_input", "run_solver")
    graph.add_edge("run_solver", "explain_portfolio")
    graph.add_edge("explain_portfolio", "competitive_analysis")
    graph.add_edge("competitive_analysis", "pricing_scenarios")

    graph.set_entry_point("prepare_input")
    graph.set_finish_point("pricing_scenarios")

    return graph
