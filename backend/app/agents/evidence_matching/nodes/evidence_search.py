from typing import Any

from app.agents.shared.embeddings import get_embeddings
from app.agents.shared.vector_store import search_vectors
from app.agents.evidence_matching.state import EvidenceMatchingState


async def evidence_search(state: EvidenceMatchingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    requirements = state.get("requirements", [])
    company_id = state.get("company_id", "")
    embeddings = get_embeddings()
    evidence_results: list[dict[str, Any]] = []

    collection_name = f"company_{company_id}_evidence" if company_id else "evidence"

    for req in requirements:
        query_text = req.get("text", "") + " " + req.get("description", "")
        if not query_text.strip():
            evidence_results.append({
                "requirement_id": req.get("id", ""),
                "matches": [],
            })
            continue

        try:
            query_vector = await embeddings.aembed_query(query_text)
            results = await search_vectors(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=5,
                score_threshold=0.5,
            )
            matches = [
                {
                    "id": str(r.id),
                    "score": r.score,
                    "payload": r.payload,
                }
                for r in results
            ]
            evidence_results.append({
                "requirement_id": req.get("id", ""),
                "matches": matches,
            })
        except Exception as e:
            errors.append(f"evidence_search: Lỗi tìm kiếm cho yêu cầu '{req.get('id', '')}': {e}")
            evidence_results.append({
                "requirement_id": req.get("id", ""),
                "matches": [],
            })

    return {"evidence_results": evidence_results, "errors": errors}
