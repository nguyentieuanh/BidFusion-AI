"""
AI Capability Extractor — extract structured capability data from evidence text.

Given an evidence description + document_type + key_fields from document_preview,
produces a structured capability record draft (e.g. Contract, Personnel, Certification).
"""
import json
import logging

from app.agents.shared.llm_client import call_llm_json

logger = logging.getLogger(__name__)

EXTRACT_PROMPT = """Bạn là AI hỗ trợ đấu thầu Việt Nam.

Từ mô tả bằng chứng năng lực bên dưới, hãy trích xuất thông tin cấu trúc để bổ sung vào hồ sơ năng lực doanh nghiệp.

LOẠI TÀI LIỆU: {document_type}
MÔ TẢ NĂNG LỰC: {evidence_text}
THÔNG TIN CHÍNH: {key_fields}
TIÊU CHÍ GỐC: {requirement_text}

Xác định loại năng lực phù hợp nhất và trích xuất dữ liệu theo cấu trúc tương ứng.

CÁC LOẠI NĂNG LỰC VÀ CẤU TRÚC:

1. contract (Hợp đồng tương tự):
   {{"contract_name":"","contract_number":"","client_name":"","contract_value":0,"scope":"","signed_date":"YYYY-MM-DD","completion_date":"YYYY-MM-DD","status":"completed","relevant_keywords":[]}}

2. personnel (Nhân sự chủ chốt):
   {{"full_name":"","position":"","years_experience":0,"certifications":[],"education":"","availability":"available"}}

3. financial (Báo cáo tài chính):
   {{"year":2024,"revenue":0,"equity":0,"total_assets":0,"audited":false,"auditor":""}}

4. certification (Chứng chỉ):
   {{"cert_name":"","issuer":"","issue_date":"YYYY-MM-DD","expiry_date":"YYYY-MM-DD","scope":"","status":"valid"}}

5. equipment (Thiết bị):
   {{"equipment_name":"","quantity":1,"status_label":"","description":""}}

6. partner (Đối tác):
   {{"partner_name":"","partnership_type":"","capability":"","cooperation_since":""}}

7. guarantee (Bảo lãnh, bảo đảm dự thầu/thực hiện HĐ):
   {{"document_name":"","issuer":"","value":0,"valid_from":"YYYY-MM-DD","valid_to":"YYYY-MM-DD","description":""}}

8. legal (Pháp lý, tư cách hợp lệ — ĐKKD, lý lịch tư pháp, cam kết không vi phạm):
   {{"document_name":"","issuer":"","issue_date":"YYYY-MM-DD","description":""}}

9. declaration (Cam kết, kê khai — bảo hành, liên danh, nghĩa vụ thuế):
   {{"document_name":"","content_summary":"","signed_by":"","date":"YYYY-MM-DD"}}

QUY TẮC:
- Chỉ trích xuất thông tin CÓ trong bằng chứng, KHÔNG bịa
- Giá trị tiền tệ tính bằng VND (1 tỷ = 1000000000)
- Ngày tháng format YYYY-MM-DD, nếu chỉ có năm thì dùng YYYY-01-01
- LUÔN chọn loại phù hợp nhất, kể cả guarantee/legal/declaration
- Chỉ trả capability_type = null khi text hoàn toàn không liên quan đến năng lực

Trả JSON thuần:
{{
  "capability_type": "contract|personnel|financial|certification|equipment|partner|guarantee|legal|declaration" hoặc null,
  "suggested_data": {{...dữ liệu theo cấu trúc loại đã chọn...}},
  "summary": "tóm tắt 1 câu năng lực được phát hiện",
  "confidence": 0.0-1.0
}}"""


def extract_capability_from_evidence(
    evidence_text: str,
    document_type: str | None = None,
    key_fields: dict | None = None,
    requirement_text: str | None = None,
) -> dict | None:
    """Extract structured capability from evidence text.

    Returns dict with: capability_type, suggested_data, summary, confidence.
    Returns None if extraction fails or no capability found.
    """
    if not evidence_text or len(evidence_text.strip()) < 20:
        return None

    prompt = EXTRACT_PROMPT.format(
        document_type=document_type or "Không rõ",
        evidence_text=evidence_text,
        key_fields=json.dumps(key_fields or {}, ensure_ascii=False),
        requirement_text=requirement_text or "",
    )

    try:
        result = call_llm_json(
            prompt=prompt,
            model="V Flash",
            temperature=0,
            max_tokens=800,
            step="capability_extract",
        )

        cap_type = result.get("capability_type")
        if not cap_type or cap_type == "null":
            logger.info("[cap_extract] No capability type identified")
            return None

        valid_types = {"contract", "personnel", "financial", "certification", "equipment", "partner", "guarantee", "legal", "declaration"}
        if cap_type not in valid_types:
            logger.warning(f"[cap_extract] Invalid type: {cap_type}")
            return None

        suggested_data = result.get("suggested_data", {})
        if not suggested_data or not isinstance(suggested_data, dict):
            return None

        return {
            "capability_type": cap_type,
            "suggested_data": suggested_data,
            "summary": result.get("summary", ""),
            "confidence": min(max(float(result.get("confidence", 0)), 0.0), 1.0),
        }

    except Exception as e:
        logger.warning(f"[cap_extract] Failed: {e}")
        return None


# Mapping from capability_type to DB table plural name (used in API)
TYPE_TO_KIND = {
    "contract": "contracts",
    "personnel": "personnel",
    "financial": "financials",
    "certification": "certifications",
    "equipment": "equipment",
    "partner": "partners",
}
