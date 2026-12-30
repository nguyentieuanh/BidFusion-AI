from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.understanding.prompts.section_extraction import SECTION_EXTRACTION_PROMPT
from app.agents.understanding.state import UnderstandingState


async def section_extraction(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    document_map = state.get("document_map", {})
    llm = get_llm(VNPTModel.V_SWIFT)
    structured_tender_data: dict[str, Any] = {}

    for doc_id, doc_data in document_map.items():
        sections = doc_data.get("sections", [])
        p0_sections = [s for s in sections if s.get("level", 99) <= 2]

        if not p0_sections:
            all_text = "\n".join(p.get("text", "") for p in doc_data.get("pages", [])[:20])
        else:
            all_text = "\n---\n".join(s.get("content", "") for s in p0_sections)

        all_text = all_text[:15000]

        try:
            chain = SECTION_EXTRACTION_PROMPT | llm
            result = await chain.ainvoke({"document_text": all_text})
            structured_tender_data[doc_id] = result.content
        except Exception as e:
            errors.append(f"section_extraction: Lỗi trích xuất {doc_id}: {e}")

    return {"structured_tender_data": structured_tender_data, "errors": errors}
