import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.understanding.prompts.ambiguity_detection import AMBIGUITY_DETECTION_PROMPT
from app.agents.understanding.state import UnderstandingState


async def ambiguity_detection(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    classified = state.get("classified_requirements", [])
    llm = get_llm(VNPTModel.V_FLASH)
    ambiguity_flags: list[dict[str, Any]] = []

    for req in classified:
        params = req.get("parameters", {})
        rule_flags: list[str] = []

        if not params:
            rule_flags.append("Không trích xuất được tham số cụ thể")

        text = req.get("text", "")
        vague_terms = ["phù hợp", "tương đương", "hoặc tương tự", "đảm bảo", "đầy đủ", "theo quy định"]
        found_vague = [t for t in vague_terms if t in text.lower()]
        if found_vague:
            rule_flags.append(f"Thuật ngữ mơ hồ: {', '.join(found_vague)}")

        if rule_flags or len(text) > 200:
            try:
                chain = AMBIGUITY_DETECTION_PROMPT | llm
                result = await chain.ainvoke({"requirement_text": text})
                llm_flags = json.loads(result.content)
                if isinstance(llm_flags, list):
                    rule_flags.extend(llm_flags)
                elif isinstance(llm_flags, dict):
                    if llm_flags.get("ambiguities"):
                        rule_flags.extend(llm_flags["ambiguities"])
            except json.JSONDecodeError:
                pass
            except Exception as e:
                errors.append(f"ambiguity_detection: Lỗi phát hiện mơ hồ: {e}")

        if rule_flags:
            ambiguity_flags.append({
                "requirement_text": text[:200],
                "category": req.get("category", ""),
                "flags": rule_flags,
            })

    return {"ambiguity_flags": ambiguity_flags, "errors": errors}
