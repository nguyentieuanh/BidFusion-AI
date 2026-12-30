import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.evidence_matching.prompts.compliance_assessment import COMPLIANCE_ASSESSMENT_PROMPT
from app.agents.evidence_matching.state import EvidenceMatchingState


async def compliance_assess(state: EvidenceMatchingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    validity_results = state.get("validity_results", [])
    requirements = state.get("requirements", [])
    llm = get_llm(VNPTModel.V_PRO)
    compliance_results: list[dict[str, Any]] = []

    req_map = {r.get("id", ""): r for r in requirements}

    for vr in validity_results:
        req_id = vr.get("requirement_id", "")
        req = req_map.get(req_id, {})
        valid_matches = [m for m in vr.get("checked_matches", []) if m.get("is_valid", False)]

        evidence_summary = "\n".join(
            f"- {m.get('payload', {}).get('text', '')[:300]}"
            for m in valid_matches
        )

        if not evidence_summary.strip():
            compliance_results.append({
                "requirement_id": req_id,
                "status": "khong_du_bang_chung",
                "score": 0,
                "reasoning": "Không tìm thấy bằng chứng hợp lệ",
                "evidence_count": 0,
            })
            continue

        try:
            chain = COMPLIANCE_ASSESSMENT_PROMPT | llm
            result = await chain.ainvoke({
                "requirement_text": req.get("text", ""),
                "requirement_params": json.dumps(req.get("parameters", {}), ensure_ascii=False),
                "evidence_summary": evidence_summary,
            })
            assessment = json.loads(result.content)
            compliance_results.append({
                "requirement_id": req_id,
                "status": assessment.get("status", "chua_xac_dinh"),
                "score": assessment.get("score", 0),
                "reasoning": assessment.get("reasoning", ""),
                "evidence_count": len(valid_matches),
            })
        except Exception as e:
            errors.append(f"compliance_assess: Lỗi đánh giá tuân thủ {req_id}: {e}")
            compliance_results.append({
                "requirement_id": req_id,
                "status": "loi",
                "score": 0,
                "reasoning": str(e),
                "evidence_count": len(valid_matches),
            })

    return {"compliance_results": compliance_results, "errors": errors}
