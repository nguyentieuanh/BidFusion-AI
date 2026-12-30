import json
from typing import Any

from app.agents.shared.llm_gateway import VNPTModel, get_llm
from app.agents.shared.rule_engine import Rule, RuleType, evaluate_rule
from app.agents.evidence_matching.state import EvidenceMatchingState


VALIDITY_RULES = [
    Rule(
        name="expiry_check",
        rule_type=RuleType.FIELD_PRESENT,
        field="expiry_date",
        params={},
        description="Kiểm tra ngày hết hạn",
    ),
    Rule(
        name="issuer_check",
        rule_type=RuleType.FIELD_PRESENT,
        field="issuer",
        params={},
        description="Kiểm tra cơ quan cấp",
    ),
]


async def validity_check(state: EvidenceMatchingState) -> dict[str, Any]:
    errors: list[str] = list(state.get("errors", []))
    scored = state.get("scored_evidence", [])
    llm = get_llm(VNPTModel.V_FLASH)
    validity_results: list[dict[str, Any]] = []

    for ev in scored:
        req_id = ev.get("requirement_id", "")
        matches = ev.get("scored_matches", [])
        checked_matches: list[dict[str, Any]] = []

        for match in matches:
            payload = match.get("payload", {})
            rule_results = [evaluate_rule(r, payload) for r in VALIDITY_RULES]
            rule_issues = [r.details for r in rule_results if not r.passed]

            try:
                result = await llm.ainvoke(
                    f"Kiểm tra tính hợp lệ của bằng chứng sau cho đấu thầu. "
                    f"Trả về JSON: {{\"valid\": true/false, \"issues\": [\"vấn đề 1\", ...]}}\n\n"
                    f"Bằng chứng: {json.dumps(payload, ensure_ascii=False)[:2000]}"
                )
                llm_check = json.loads(result.content)
                is_valid = llm_check.get("valid", True) and len(rule_issues) == 0
                all_issues = rule_issues + llm_check.get("issues", [])
            except Exception:
                is_valid = len(rule_issues) == 0
                all_issues = rule_issues

            checked_matches.append({
                **match,
                "is_valid": is_valid,
                "validity_issues": all_issues,
            })

        validity_results.append({
            "requirement_id": req_id,
            "checked_matches": checked_matches,
        })

    return {"validity_results": validity_results, "errors": errors}
