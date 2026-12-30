from typing import Any

from app.agents.portfolio.state import PortfolioState


async def prepare_input(state: PortfolioState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    requirements = state.get("requirements", [])
    compliance_results = state.get("compliance_results", [])
    company_products = state.get("company_products", [])

    try:
        compliance_map = {
            cr.get("requirement_id", ""): cr
            for cr in compliance_results
        }

        items: list[dict[str, Any]] = []
        for req in requirements:
            req_id = req.get("id", "")
            cr = compliance_map.get(req_id, {})
            category = req.get("category", "")

            matching_products = [
                p for p in company_products
                if category in p.get("categories", [])
            ]

            items.append({
                "requirement_id": req_id,
                "category": category,
                "is_mandatory": req.get("is_mandatory", False),
                "max_score": req.get("max_score", 0),
                "current_score": cr.get("score", 0),
                "available_products": [
                    {
                        "product_id": p.get("id", ""),
                        "name": p.get("name", ""),
                        "unit_cost": p.get("unit_cost", 0),
                        "score_potential": p.get("score_potential", 0),
                    }
                    for p in matching_products
                ],
            })

        solver_input = {
            "items": items,
            "total_requirements": len(requirements),
            "mandatory_count": sum(1 for r in requirements if r.get("is_mandatory", False)),
        }
    except Exception as e:
        errors.append(f"prepare_input: Lỗi chuẩn bị dữ liệu: {e}")
        solver_input = {"items": [], "total_requirements": 0, "mandatory_count": 0}

    return {"solver_input": solver_input, "errors": errors}
