"""
Node 2: Priority Section Extraction — Đọc P0 pages (E-BDL + TCDG) để trích xuất dữ liệu có cấu trúc.

Input: markdown content chỉ chứa P0 pages (từ toc_extractor.get_pages_for_priority)
Output: extracted_fields.json + requirements.json
"""
import json
import logging
from pathlib import Path

from app.agents.shared.llm_client import call_llm_json

logger = logging.getLogger(__name__)

# ============================================================
# PROMPT 1: Trích xuất thông tin tổng quan từ E-BDL
# ============================================================
FIELD_EXTRACTION_PROMPT = """Bạn là AI đọc hiểu hồ sơ mời thầu (HSMT) Việt Nam.

Dưới đây là NỘI DUNG phần Bảng dữ liệu đấu thầu (E-BDL) và Tiêu chuẩn đánh giá (TCDG).

Trích xuất TẤT CẢ thông tin sau vào JSON. Nếu không tìm thấy, ghi null. Mỗi trường kèm:
- "value": giá trị trích xuất
- "source_page": số trang tìm thấy (lấy từ comment <!-- bbox:... p:N -->)
- "source_section": phần nào (E-BDL / TCDG / E-CDNT)
- "confidence": 0.0-1.0
- "method": "direct" (đọc nguyên văn) | "inferred" (suy luận) | "calculated" (tính toán)

JSON output (không markdown):
{
  "tender_overview": {
    "tender_name": {"value": "", "source_page": null, "source_section": "", "confidence": 0, "method": "direct"},
    "tender_code": {"value": "", ...},
    "procuring_entity": {"value": "", ...},
    "procuring_entity_address": {"value": "", ...},
    "estimated_value": {"value": 0, "unit": "VND", ...},
    "procurement_method": {"value": "", ...},
    "selection_procedure": {"value": "", ...},
    "evaluation_method": {"value": "", ...},
    "submission_deadline": {"value": "", ...},
    "bid_opening_date": {"value": "", ...},
    "contract_duration": {"value": "", ...},
    "funding_source": {"value": "", ...},
    "bid_security_amount": {"value": 0, ...},
    "technical_weight": {"value": 0, ...},
    "price_weight": {"value": 0, ...},
    "minimum_technical_score": {"value": 0, ...},
    "warranty_period": {"value": "", ...},
    "advance_payment": {"value": "", ...},
    "payment_terms": {"value": "", ...},
    "penalty_clause": {"value": "", ...},
    "performance_security": {"value": "", ...}
  },
  "eligibility": [
    {"requirement": "", "source_page": null, "type": "binary"}
  ],
  "ambiguities": [
    {"description": "", "related_field": "", "source_page": null}
  ]
}

NỘI DUNG P0:
"""

# ============================================================
# PROMPT 2: Phân rã yêu cầu chi tiết từ TCDG
# ============================================================
REQUIREMENT_EXTRACTION_PROMPT = """Bạn là AI phân tích tiêu chuẩn đánh giá trong HSMT Việt Nam.

Dưới đây là phần TIÊU CHUẨN ĐÁNH GIÁ (TCDG). Trích xuất TẤT CẢ yêu cầu thành JSON array.

Mỗi yêu cầu:
{
  "id": "REQ-001",
  "raw_text": "nguyên văn yêu cầu trong HSMT",
  "category": "ELIGIBILITY | MANDATORY_TECHNICAL | SCORED_TECHNICAL | ADMINISTRATIVE | CONTRACTUAL | COMMERCIAL",
  "pass_fail": "BINARY | WEIGHTED",
  "consequence_if_fail": "Loại hồ sơ | Giảm điểm | Rủi ro hợp đồng",
  "parsed_parameters": {
    "type": "similar_contract | personnel | financial | certification | equipment | partnership | scoring",
    "min_count": null,
    "min_value": null,
    "scope": "",
    "time_window_years": null,
    "certification": "",
    "max_score": null,
    "sub_criteria": []
  },
  "source_page": 0,
  "source_section": "TCDG",
  "confidence": 0.95,
  "ambiguity_flags": []
}

Quy tắc phân loại:
- ELIGIBILITY: điều kiện tham gia (đăng ký KD, không bị cấm thầu)
- MANDATORY_TECHNICAL: năng lực bắt buộc (HĐ tương tự, nhân sự, tài chính) → pass/fail
- SCORED_TECHNICAL: tiêu chí chấm điểm kỹ thuật → có max_score
- ADMINISTRATIVE: biểu mẫu, tài liệu phải nộp
- CONTRACTUAL: điều kiện hợp đồng (bảo hành, phạt, thanh toán)
- COMMERCIAL: tài chính (BCTC, giá dự thầu)

Phát hiện mơ hồ:
- "giá trị hợp đồng" vs "giá trị phần công việc tương tự"
- Nhân sự "toàn thời gian" hay "bán thời gian" không rõ
- Mâu thuẫn giữa E-BDL và TCDG
- Tiêu chí thiếu trọng số

Trả về JSON array thuần, không markdown, không giải thích.

NỘI DUNG TCDG:
"""


def extract_fields(
    markdown_path: str,
    toc_data: dict,
    output_dir: str | None = None,
) -> dict:
    """
    Node 2a: Trích xuất thông tin tổng quan từ P0 pages.
    """
    from app.agents.shared.toc_extractor import get_pages_for_priority

    p0_content = get_pages_for_priority(markdown_path, toc_data, "P0")
    if not p0_content:
        logger.warning("No P0 content found, falling back to first 20 pages")
        content = Path(markdown_path).read_text(encoding="utf-8")
        pages = content.split("# Trang ")
        p0_content = "\n".join(f"# Trang {p}" for p in pages[1:21])

    logger.info(f"Field extraction: {len(p0_content)} chars from P0 pages")

    result = call_llm_json(
        prompt=FIELD_EXTRACTION_PROMPT + p0_content,
        model="V Swift",
        temperature=0,
        max_tokens=4000,
    )

    # Save
    out_dir = Path(output_dir) if output_dir else Path(markdown_path).parent
    out_path = out_dir / (Path(markdown_path).stem + "_fields.json")
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Fields saved: {out_path}")

    return result


def extract_requirements(
    markdown_path: str,
    toc_data: dict,
    output_dir: str | None = None,
) -> list[dict]:
    """
    Node 2b: Phân rã yêu cầu chi tiết từ TCDG section.
    """
    from app.agents.shared.toc_extractor import get_pages_for_section, get_pages_for_priority

    # Try to get TCDG section specifically
    tcdg_content = get_pages_for_section(markdown_path, toc_data, "tiêu chuẩn đánh giá")
    if not tcdg_content:
        tcdg_content = get_pages_for_section(markdown_path, toc_data, "TCDG")
    if not tcdg_content:
        # Fallback: use all P0
        tcdg_content = get_pages_for_priority(markdown_path, toc_data, "P0")

    logger.info(f"Requirement extraction: {len(tcdg_content)} chars from TCDG")

    requirements = call_llm_json(
        prompt=REQUIREMENT_EXTRACTION_PROMPT + tcdg_content,
        model="V Swift",
        temperature=0,
        max_tokens=6000,
    )

    if not isinstance(requirements, list):
        requirements = requirements.get("requirements", []) if isinstance(requirements, dict) else []

    # Save
    out_dir = Path(output_dir) if output_dir else Path(markdown_path).parent
    out_path = out_dir / (Path(markdown_path).stem + "_requirements.json")
    out_path.write_text(json.dumps(requirements, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"Requirements saved: {out_path} ({len(requirements)} items)")

    return requirements


def run_extraction_pipeline(
    markdown_path: str,
    toc_data: dict,
    output_dir: str | None = None,
) -> dict:
    """
    Chạy cả 2 bước: trích xuất fields + phân rã yêu cầu.
    Returns: {"fields": {...}, "requirements": [...]}
    """
    out = output_dir or str(Path(markdown_path).parent)

    fields = extract_fields(markdown_path, toc_data, out)
    requirements = extract_requirements(markdown_path, toc_data, out)

    return {
        "fields": fields,
        "requirements": requirements,
    }
