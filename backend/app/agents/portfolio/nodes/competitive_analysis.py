import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.portfolio.prompts.competitive_analysis import COMPETITIVE_ANALYSIS_PROMPT
from app.agents.portfolio.state import PortfolioState


async def competitive_analysis(state: PortfolioState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    solver_output = state.get("solver_output", {})
    gaps = state.get("gaps", [])
    llm = get_llm(VNPTModel.V_SWIFT)

    try:
        chain = COMPETITIVE_ANALYSIS_PROMPT | llm
        result = await chain.ainvoke({
            "portfolio_summary": json.dumps(solver_output, ensure_ascii=False, indent=2)[:5000],
            "gaps_summary": json.dumps(gaps, ensure_ascii=False, indent=2)[:3000],
        })
        analysis = json.loads(result.content)
    except json.JSONDecodeError:
        analysis = {"raw_analysis": result.content if "result" in dir() else ""}
    except Exception as e:
        errors.append(f"competitive_analysis: Lỗi phân tích cạnh tranh: {e}")
        analysis = {}

    return {"competitive_analysis": analysis, "errors": errors}
