from typing import Any, TypedDict


class PortfolioState(TypedDict, total=False):
    requirements: list[dict[str, Any]]
    compliance_results: list[dict[str, Any]]
    gaps: list[dict[str, Any]]
    company_products: list[dict[str, Any]]
    solver_input: dict[str, Any]
    solver_output: dict[str, Any]
    portfolio_explanation: str
    competitive_analysis: dict[str, Any]
    pricing_scenarios: list[dict[str, Any]]
    errors: list[str]
