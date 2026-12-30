import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.understanding.prompts.requirement_decompose import REQUIREMENT_DECOMPOSE_PROMPT
from app.agents.understanding.state import UnderstandingState


async def requirement_decompose(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    document_map = state.get("document_map", {})
    llm = get_llm(VNPTModel.V_FLASH)
    requirements: list[dict[str, Any]] = []

    for doc_id, doc_data in document_map.items():
        sections = doc_data.get("sections", [])
        tcdg_sections = [
            s for s in sections
            if any(kw in s.get("title", "").lower() for kw in ["tiêu chuẩn đánh giá", "tiêu chí", "yêu cầu", "tcdg"])
        ]

        if not tcdg_sections:
            tcdg_sections = sections

        for section in tcdg_sections:
            content = section.get("content", "")[:10000]
            if not content.strip():
                continue
            try:
                chain = REQUIREMENT_DECOMPOSE_PROMPT | llm
                result = await chain.ainvoke({
                    "section_title": section.get("title", ""),
                    "section_content": content,
                })
                parsed = json.loads(result.content)
                if isinstance(parsed, list):
                    for req in parsed:
                        req["source_doc"] = doc_id
                        req["source_section"] = section.get("title", "")
                    requirements.extend(parsed)
            except json.JSONDecodeError:
                errors.append(f"requirement_decompose: Không parse được JSON từ section '{section.get('title', '')}'")
            except Exception as e:
                errors.append(f"requirement_decompose: Lỗi phân tách yêu cầu: {e}")

    return {"requirements": requirements, "errors": errors}
