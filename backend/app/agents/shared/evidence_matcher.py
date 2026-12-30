"""
Node 3: Evidence Matching — Đối chiếu yêu cầu HSMT với hồ sơ năng lực doanh nghiệp.
Node 4: Win Probability — Tính % khả năng trúng thầu.

Input: requirements.json + company capabilities (từ DB)
Output: matching_result.json với 3 tầng đánh giá + AI reasoning
"""
import json
import logging
from pathlib import Path

from app.agents.shared.llm_client import call_llm_json

logger = logging.getLogger(__name__)

EVIDENCE_MATCHING_PROMPT = """Bạn là AI đối chiếu năng lực doanh nghiệp với yêu cầu hồ sơ mời thầu (HSMT) Việt Nam.

## NHIỆM VỤ
Với MỖI yêu cầu từ HSMT, so khớp với hồ sơ năng lực doanh nghiệp theo **3 tầng**:

1. **Liên quan (relevance)**: Bằng chứng có cùng lĩnh vực/chủ đề không?
2. **Hợp lệ (validity)**: Bằng chứng có đúng phạm vi, giá trị, thời hạn, số lượng không?
3. **Đáp ứng (compliance)**: Bằng chứng có THỰC SỰ thỏa mãn điều kiện pháp lý không?

## QUY TẮC
- KHÔNG gộp 3 tầng thành 1 điểm.
- Mỗi yêu cầu kết luận: "Đạt" / "Không đạt" / "Chưa đủ căn cứ" / "Có mâu thuẫn"
- Trích dẫn bằng chứng CỤ THỂ (tên HĐ, số HĐ, tên nhân sự, số chứng chỉ)
- Nếu hợp đồng cùng ngành nhưng khác phạm vi → "Cần làm rõ", KHÔNG tự kết luận đạt
- Giải thích TẠI SAO đánh giá như vậy (trường "reasoning")

## OUTPUT FORMAT
Trả về JSON thuần (không markdown code block) với cấu trúc:
- matching_results: array, mỗi item có requirement_id, conclusion (Đạt/Không đạt/Chưa đủ căn cứ), evidence (array tên bằng chứng), reasoning (giải thích chi tiết)
- summary: object có total, passed, failed, insufficient

"""


def _build_matching_prompt(requirements_json: str, capability_json: str) -> str:
    return EVIDENCE_MATCHING_PROMPT + f"\n## YÊU CẦU TỪ HSMT:\n{requirements_json}\n\n## HỒ SƠ NĂNG LỰC DOANH NGHIỆP:\n{capability_json}"

WIN_PROBABILITY_PROMPT = """Dựa trên kết quả đối chiếu năng lực bên dưới, đánh giá khả năng trúng thầu.

## QUY TẮC
- Nếu có yêu cầu bắt buộc KHÔNG ĐẠT → khả năng = 0%, ghi rõ lý do
- Nếu tất cả bắt buộc ĐẠT → ước tính dựa trên: điểm kỹ thuật dự kiến, lợi thế cạnh tranh, rủi ro
- KHÔNG bịa con số. Nếu thiếu dữ liệu → ghi "Ước lượng" kèm cơ sở
- Phân tích: điểm mạnh, điểm yếu, việc cần làm

Trả về JSON thuần với: win_probability (0-1), probability_basis, confidence_level, strengths[], weaknesses[], actions_needed[], reasoning.
"""


def _build_win_prompt(matching_json: str, tender_json: str) -> str:
    return WIN_PROBABILITY_PROMPT + f"\n## KẾT QUẢ ĐỐI CHIẾU:\n{matching_json}\n\n## THÔNG TIN GÓI THẦU:\n{tender_json}"


def match_evidence(
    requirements: list[dict],
    capabilities: dict,
    output_dir: str,
    tender_info: dict | None = None,
) -> dict:
    """
    Node 3: Đối chiếu yêu cầu HSMT với năng lực DN.
    Node 4: Tính win probability.
    """
    # Build capability summary for LLM
    cap_summary = _build_capability_summary(capabilities)

    # Node 3: Evidence matching — batch 5 requirements at a time to avoid token overflow
    all_matching_results = []
    compact_reqs = []
    for r in requirements[:15]:
        compact_reqs.append({
            "id": r.get("id"),
            "text": (r.get("raw_text") or "")[:120],
            "category": r.get("category"),
            "pass_fail": r.get("pass_fail"),
        })

    BATCH = 5
    for i in range(0, len(compact_reqs), BATCH):
        batch = compact_reqs[i:i + BATCH]
        logger.info(f"Evidence matching batch {i // BATCH + 1}: {len(batch)} requirements")

        prompt = _build_matching_prompt(
            json.dumps(batch, ensure_ascii=False),
            cap_summary,
        )
        try:
            batch_result = call_llm_json(prompt=prompt, model="V Flash", temperature=0, max_tokens=4000)
            results = batch_result.get("matching_results", []) if isinstance(batch_result, dict) else []
            all_matching_results.extend(results)
        except Exception as e:
            logger.warning(f"Batch {i // BATCH + 1} failed: {e}")
            for r in batch:
                all_matching_results.append({
                    "requirement_id": r["id"],
                    "conclusion": "Chưa đủ căn cứ",
                    "reasoning": f"Lỗi phân tích: {str(e)[:100]}",
                    "evidence": [],
                })

    # Build summary
    from app.core.normalize import conclusion_is_pass, conclusion_is_fail
    passed = sum(1 for m in all_matching_results if conclusion_is_pass(m.get("conclusion")))
    failed = sum(1 for m in all_matching_results if conclusion_is_fail(m.get("conclusion")))
    insufficient = len(all_matching_results) - passed - failed

    matching_result = {
        "matching_results": all_matching_results,
        "summary": {
            "total": len(all_matching_results),
            "passed": passed,
            "failed": failed,
            "insufficient": insufficient,
        },
    }

    out_path = Path(output_dir) / "matching_result.json"
    out_path.write_text(json.dumps(matching_result, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Matching saved: {out_path} ({passed} passed, {failed} failed)")

    # Node 4: Win probability — compact matching summary
    logger.info("Calculating win probability")
    compact_matching = json.dumps({
        "summary": matching_result["summary"],
        "results": [{"id": m.get("requirement_id"), "conclusion": m.get("conclusion"), "reasoning": (m.get("reasoning") or "")[:80]} for m in all_matching_results[:10]],
    }, ensure_ascii=False)

    try:
        win_result = call_llm_json(
            prompt=_build_win_prompt(
                compact_matching,
                json.dumps(tender_info or {}, ensure_ascii=False),
            ),
            model="V Flash",
            temperature=0,
            max_tokens=2000,
        )
    except Exception as e:
        logger.warning(f"Win probability failed: {e}")
        win_result = {
            "win_probability": None,
            "probability_basis": "error",
            "reasoning": str(e),
        }

    win_path = Path(output_dir) / "win_probability.json"
    win_path.write_text(json.dumps(win_result, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Win probability saved: {win_path}")

    return {
        "matching": matching_result,
        "win_probability": win_result,
    }


def _build_capability_summary(cap: dict) -> str:
    """Build concise capability text for LLM context."""
    lines = []

    company = cap.get("company", {})
    if company:
        lines.append(f"## Doanh nghiệp: {company.get('name', '')}")
        lines.append(f"- MST: {company.get('tax_code', '')}")
        lines.append(f"- Vốn điều lệ: {company.get('charter_capital', 0):,} VND")
        lines.append(f"- Lĩnh vực: {', '.join(company.get('industry', []))}")
        lines.append("")

    contracts = cap.get("contracts", [])
    if contracts:
        lines.append("## Hợp đồng tương tự:")
        for c in contracts:
            val = c.get("contract_value", 0) or 0
            lines.append(f"- {c.get('contract_name', '')} | Khách hàng: {c.get('client_name', '')} | Giá trị: {val:,} VND | Phạm vi: {c.get('scope', '')[:100]} | Hoàn thành: {c.get('completion_date', '')}")
        lines.append("")

    personnel = cap.get("personnel", [])
    if personnel:
        lines.append("## Nhân sự chủ chốt:")
        for p in personnel:
            certs = p.get("certifications", []) or []
            lines.append(f"- {p.get('full_name', '')} | {p.get('position', '')} | Chứng chỉ: {', '.join(certs) if certs else 'Không'} | KN: {p.get('years_experience', 0)} năm | {p.get('availability', '')}")
        lines.append("")

    financials = cap.get("financials", [])
    if financials:
        lines.append("## Tài chính:")
        for f in financials:
            equity = f.get("equity", 0) or 0
            revenue = f.get("revenue", 0) or 0
            lines.append(f"- Năm {f.get('year', '')}: Vốn CSH {equity:,} VND | Doanh thu {revenue:,} VND | Kiểm toán: {'Có' if f.get('audited') else 'Chưa'} ({f.get('auditor', '')})")
        lines.append("")

    certs = cap.get("certifications", [])
    if certs:
        lines.append("## Chứng chỉ doanh nghiệp:")
        for c in certs:
            lines.append(f"- {c.get('cert_name', '')} | Cấp bởi: {c.get('issuer', '')} | Hết hạn: {c.get('expiry_date', '')} | {c.get('status', '')}")
        lines.append("")

    partners = cap.get("partners", [])
    if partners:
        lines.append("## Đối tác:")
        for p in partners:
            lines.append(f"- {p.get('partner_name', '')} | {p.get('partnership_type', '')} | {(p.get('capability', '') or '')[:80]}")
        lines.append("")

    equipment = cap.get("equipment", [])
    if equipment:
        lines.append("## Thiết bị:")
        for e in equipment:
            lines.append(f"- {e.get('equipment_name', '')} x{e.get('quantity', 0)} | {e.get('status_label', '')}")

    return "\n".join(lines)
