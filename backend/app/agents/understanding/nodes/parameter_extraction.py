import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.understanding.prompts.parameter_extraction import PARAMETER_EXTRACTION_PROMPT
from app.agents.understanding.state import UnderstandingState


async def parameter_extraction(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    classified = state.get("classified_requirements", [])
    llm = get_llm(VNPTModel.V_FLASH)
    updated: list[dict[str, Any]] = []

    for req in classified:
        text = req.get("text", "") + "\n" + req.get("description", "")
        if not text.strip():
            updated.append(req)
            continue
        try:
            chain = PARAMETER_EXTRACTION_PROMPT | llm
            result = await chain.ainvoke({
                "requirement_text": text,
                "category": req.get("category", ""),
            })
            params = json.loads(result.content)
            updated.append({**req, "parameters": params})
        except json.JSONDecodeError:
            errors.append(f"parameter_extraction: Không parse được JSON cho yêu cầu '{req.get('text', '')[:50]}'")
            updated.append({**req, "parameters": {}})
        except Exception as e:
            errors.append(f"parameter_extraction: Lỗi trích xuất tham số: {e}")
            updated.append({**req, "parameters": {}})

    return {"classified_requirements": updated, "errors": errors}
