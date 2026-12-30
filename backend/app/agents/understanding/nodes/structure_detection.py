from typing import Any

from app.agents.shared.pdf_processor import (
    extract_text_by_page,
    detect_document_structure,
)
from app.agents.understanding.state import UnderstandingState


async def structure_detection(state: UnderstandingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    raw_documents = state.get("raw_documents", [])
    document_map: dict[str, Any] = {}

    for doc in raw_documents:
        pdf_path = doc.get("file_path", "")
        doc_id = doc.get("id", pdf_path)
        try:
            pages = extract_text_by_page(pdf_path)
            structure = detect_document_structure(pages)
            document_map[doc_id] = {
                "file_path": pdf_path,
                "total_pages": structure.total_pages,
                "toc": structure.toc,
                "sections": [
                    {
                        "title": s.title,
                        "level": s.level,
                        "start_page": s.start_page,
                        "end_page": s.end_page,
                        "content": s.content,
                    }
                    for s in structure.sections
                ],
                "pages": [
                    {
                        "page_number": p.page_number,
                        "text": p.text,
                        "tables": p.tables,
                    }
                    for p in structure.pages
                ],
            }
        except Exception as e:
            errors.append(f"structure_detection: Lỗi xử lý {pdf_path}: {e}")

    return {"document_map": document_map, "errors": errors}
