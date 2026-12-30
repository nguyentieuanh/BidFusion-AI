import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.portfolio.prompts.explain_portfolio import EXPLAIN_PORTFOLIO_PROMPT
from app.agents.portfolio.state import PortfolioState


async def explain_portfolio(state: PortfolioState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    solver_output = state.get("solver_output", {})
    llm = get_llm(VNPTModel.V_FLASH)

    try:
        chain = EXPLAIN_PORTFOLIO_PROMPT | llm
        result = await chain.ainvoke({
            "solver_output": json.dumps(solver_output, ensure_ascii=False, indent=2),
        })
        explanation = result.content
    except Exception as e:
        errors.append(f"explain_portfolio: Lỗi giải thích danh mục: {e}")
        explanation = "Không thể tạo giải thích cho danh mục sản phẩm."

    return {"portfolio_explanation": explanation, "errors": errors}
