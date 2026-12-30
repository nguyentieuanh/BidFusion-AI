import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.evidence_matching.prompts.relevance_scoring import RELEVANCE_SCORING_PROMPT
from app.agents.evidence_matching.state import EvidenceMatchingState


async def relevance_scoring(state: EvidenceMatchingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    evidence_results = state.get("evidence_results", [])
    requirements = state.get("requirements", [])
    llm = get_llm(VNPTModel.V_SWIFT)
    scored: list[dict[str, Any]] = []

    req_map = {r.get("id", ""): r for r in requirements}

    for ev in evidence_results:
        req_id = ev.get("requirement_id", "")
        req = req_map.get(req_id, {})
        matches = ev.get("matches", [])

        if not matches:
            scored.append({**ev, "scored_matches": []})
            continue

        evidence_texts = "\n---\n".join(
            f"[{i+1}] {m.get('payload', {}).get('text', '')[:500]}"
            for i, m in enumerate(matches)
        )

        try:
            chain = RELEVANCE_SCORING_PROMPT | llm
            result = await chain.ainvoke({
                "requirement_text": req.get("text", ""),
                "evidence_texts": evidence_texts,
            })
            scores = json.loads(result.content)
            scored_matches = []
            for i, m in enumerate(matches):
                score_data = scores[i] if i < len(scores) else {"relevance_score": 0, "reasoning": ""}
                scored_matches.append({**m, **score_data})
            scored.append({**ev, "scored_matches": scored_matches})
        except Exception as e:
            errors.append(f"relevance_scoring: Lỗi chấm điểm cho {req_id}: {e}")
            scored.append({**ev, "scored_matches": matches})

    return {"scored_evidence": scored, "errors": errors}
