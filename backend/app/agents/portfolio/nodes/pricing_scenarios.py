from typing import Any

from app.agents.portfolio.state import PortfolioState


MARKUP_SCENARIOS = [
    {"name": "aggressive", "markup": 0.05, "description": "Giá cạnh tranh - biên lợi nhuận thấp"},
    {"name": "balanced", "markup": 0.12, "description": "Giá cân bằng - biên lợi nhuận trung bình"},
    {"name": "premium", "markup": 0.20, "description": "Giá cao - biên lợi nhuận cao"},
]


async def pricing_scenarios(state: PortfolioState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    solver_output = state.get("solver_output", {})

    try:
        base_cost = solver_output.get("total_cost", 0)
        scenarios: list[dict[str, Any]] = []

        for scenario in MARKUP_SCENARIOS:
            markup = scenario["markup"]
            bid_price = base_cost * (1 + markup)
            profit = bid_price - base_cost

            scenarios.append({
                "name": scenario["name"],
                "description": scenario["description"],
                "markup_pct": markup * 100,
                "base_cost": base_cost,
                "bid_price": bid_price,
                "estimated_profit": profit,
                "profit_margin_pct": (profit / bid_price * 100) if bid_price > 0 else 0,
            })
    except Exception as e:
        errors.append(f"pricing_scenarios: Lỗi tính kịch bản giá: {e}")
        scenarios = []

    return {"pricing_scenarios": scenarios, "errors": errors}
