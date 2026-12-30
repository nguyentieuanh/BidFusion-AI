from typing import Any

from app.agents.portfolio.state import PortfolioState


async def run_solver(state: PortfolioState) -> dict[str, Any]:
    """Basic greedy solver stub. Will be replaced with OR-Tools optimization."""
    errors: list[str] = list(state.get("errors", []))
    solver_input = state.get("solver_input", {})
    items = solver_input.get("items", [])

    try:
        selections: list[dict[str, Any]] = []
        total_cost = 0.0
        total_score = 0.0

        for item in items:
            products = item.get("available_products", [])
            if not products:
                selections.append({
                    "requirement_id": item.get("requirement_id", ""),
                    "selected_product": None,
                    "reason": "Không có sản phẩm phù hợp",
                })
                continue

            best = max(products, key=lambda p: p.get("score_potential", 0))
            total_cost += best.get("unit_cost", 0)
            total_score += best.get("score_potential", 0)
            selections.append({
                "requirement_id": item.get("requirement_id", ""),
                "selected_product": best,
                "reason": "Sản phẩm có tiềm năng điểm cao nhất",
            })

        solver_output = {
            "selections": selections,
            "total_cost": total_cost,
            "estimated_score": total_score,
            "solver_type": "greedy_stub",
            "feasible": True,
        }
    except Exception as e:
        errors.append(f"run_solver: Lỗi giải bài toán tối ưu: {e}")
        solver_output = {
            "selections": [],
            "total_cost": 0,
            "estimated_score": 0,
            "solver_type": "greedy_stub",
            "feasible": False,
        }

    return {"solver_output": solver_output, "errors": errors}
