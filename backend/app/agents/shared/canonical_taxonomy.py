"""
Canonical Taxonomy v2.1 — Phân loại tiêu chí HSMT.

Mỗi tiêu chí được map vào 1 canonical_key → quyết định:
  - allowed_types: lọc evidence trong Qdrant (MatchAny trên evidence_type)
  - declaration_only: tiêu chí kê khai, không cần evidence matching
  - evaluation_only: tiêu chí phương pháp/quy trình, không cần evidence

Thứ tự ưu tiên: các key cụ thể (nhân sự, thiết bị, bảo hành) xếp TRƯỚC
các key chung (HD tương tự, đối tác) để tránh boilerplate cuối đoạn kéo nhầm.

v2.1: Dùng regex word-boundary trên chuỗi GỐC CÓ DẤU, ưu tiên 200 ký tự
đầu tiêu chí trước khi quét toàn văn.
"""
import re
from typing import TypedDict


class TaxonomyEntry(TypedDict):
    canonical_key: str
    allowed_types: list[str]
    keywords: list[str]       # regex patterns (tiếng Việt có dấu)
    declaration_only: bool
    evaluation_only: bool


# Sắp theo thứ tự ưu tiên — cụ thể trước, chung sau
TAXONOMY: list[TaxonomyEntry] = [
    # ── Cụ thể, ít ambiguous ──
    {
        "canonical_key": "NHAN_SU_CHU_CHOT",
        "allowed_types": ["personnel"],
        "keywords": [
            r"nhân sự chủ chốt", r"nhân sự chính", r"cán bộ chủ chốt",
            r"chủ nhiệm dự án", r"giám đốc dự án", r"trưởng nhóm",
            r"kỹ sư trưởng", r"chỉ huy trưởng", r"chuyên gia",
            r"trình độ chuyên môn", r"bằng cấp.*nhân sự",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "THIET_BI",
        "allowed_types": ["equipment"],
        "keywords": [
            r"danh mục.*thiết bị", r"năng lực.*thiết bị",
            r"thiết bị.*thi công", r"thiết bị.*chính",
            r"máy móc", r"phương tiện",
            r"xe.*tải", r"cần cẩu", r"máy xúc", r"máy đào",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "BAO_HANH_HOP_DONG",
        "allowed_types": [],
        "keywords": [
            r"bảo hành", r"bảo trì", r"warranty",
            r"thời gian bảo hành", r"cam kết bảo hành",
        ],
        "declaration_only": True,
        "evaluation_only": False,
    },
    {
        "canonical_key": "UY_TIN_THAU",
        "allowed_types": ["contract"],
        "keywords": [
            r"uy tín.*nhà thầu", r"uy tín thầu", r"Mẫu 07",
            r"không.*vi phạm", r"không bị xử phạt",
            r"không.*cấm.*tham.*thầu",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "NANG_LUC_SAN_XUAT",
        "allowed_types": ["equipment", "certification"],
        "keywords": [
            r"năng lực sản xuất", r"dây chuyền sản xuất",
            r"nhà máy", r"xưởng sản xuất", r"công suất",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "KHONG_TAM_NGUNG",
        "allowed_types": [],
        "keywords": [
            r"không.*tạm ngừng", r"không.*giải thể",
            r"không.*phá sản", r"đang hoạt động",
        ],
        "declaration_only": True,
        "evaluation_only": False,
    },
    {
        "canonical_key": "PHUONG_PHAP_CHAM_GIA",
        "allowed_types": [],
        "keywords": [
            r"phương pháp.*chấm.*giá", r"phương pháp.*đánh giá.*giá",
            r"giá đánh giá", r"giá dự thầu.*sau.*giảm",
            r"công thức.*tính.*giá",
        ],
        "declaration_only": False,
        "evaluation_only": True,
    },
    {
        "canonical_key": "THOA_THUAN_LIEN_DANH",
        "allowed_types": [],
        "keywords": [
            r"liên danh", r"thỏa thuận liên danh",
            r"thành viên liên danh", r"đối tác liên danh",
        ],
        "declaration_only": True,
        "evaluation_only": False,
    },
    {
        "canonical_key": "GIAI_PHAP_KY_THUAT",
        "allowed_types": ["certification", "equipment"],
        "keywords": [
            r"giải pháp kỹ thuật", r"phương án kỹ thuật",
            r"biện pháp thi công", r"tiến độ thi công",
            r"phương án.*triển khai", r"kế hoạch.*triển khai",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    # ── Chung, dễ ambiguous — xếp SAU ──
    {
        "canonical_key": "HD_TUONG_TU",
        "allowed_types": ["contract"],
        "keywords": [
            r"hợp đồng tương tự", r"HĐTT", r"kinh nghiệm.*thực hiện",
            r"hợp đồng.*đã.*hoàn thành", r"hợp đồng.*tính chất.*tương tự",
            r"kinh nghiệm.*cung cấp", r"kinh nghiệm.*thi công",
            r"CCHĐXD",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "DOI_TAC_THAU_PHU",
        "allowed_types": ["partner"],
        "keywords": [
            r"thầu phụ", r"nhà thầu phụ", r"đối tác",
            r"nhà cung cấp phụ",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    # ── Tài chính ──
    {
        "canonical_key": "BCTC_DTBQ",
        "allowed_types": ["financial"],
        "keywords": [
            r"doanh thu bình quân", r"DTBQ", r"doanh thu.*năm",
            r"doanh thu trung bình", r"tổng doanh thu",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "BCTC_TSR",
        "allowed_types": ["financial"],
        "keywords": [
            r"tài sản ròng", r"vốn chủ sở hữu", r"VCSH",
            r"giá trị tài sản ròng", r"tài sản thuần",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "NGUON_LUC_TC",
        "allowed_types": ["financial"],
        "keywords": [
            r"nguồn lực tài chính", r"NLTC", r"hạn mức tín dụng",
            r"vốn lưu động", r"năng lực tài chính",
            r"khả năng.*tài chính", r"tín dụng",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    {
        "canonical_key": "CHUNG_CHI",
        "allowed_types": ["certification"],
        "keywords": [
            r"chứng chỉ", r"giấy phép", r"chứng nhận",
            r"ISO", r"năng lực.*hoạt động.*xây dựng",
            r"giấy phép.*hành nghề",
        ],
        "declaration_only": False,
        "evaluation_only": False,
    },
    # ── Kê khai / thủ tục ──
    {
        "canonical_key": "BAO_DAM_DU_THAU",
        "allowed_types": [],
        "keywords": [
            r"bảo đảm dự thầu", r"bảo lãnh dự thầu",
            r"tiền bảo đảm", r"BĐDT",
        ],
        "declaration_only": True,
        "evaluation_only": False,
    },
    {
        "canonical_key": "TU_CACH_HOP_LE",
        "allowed_types": [],
        "keywords": [
            r"tư cách hợp lệ", r"đăng ký.*doanh nghiệp",
            r"giấy.*đăng ký.*kinh doanh", r"hạch toán.*độc lập",
            r"đăng ký.*trên.*hệ thống",
        ],
        "declaration_only": True,
        "evaluation_only": False,
    },
]

# Pre-compile regex for each entry (case-insensitive)
_COMPILED_PATTERNS: list[tuple[str, list[re.Pattern], TaxonomyEntry]] = []
for entry in TAXONOMY:
    patterns = [re.compile(kw, re.IGNORECASE) for kw in entry["keywords"]]
    _COMPILED_PATTERNS.append((entry["canonical_key"], patterns, entry))


def classify_requirement(req: dict) -> str:
    """Classify a single requirement using regex. Fallback for LLM classify."""
    raw_text = req.get("raw_text", "")
    header = raw_text[:200]

    for key, patterns, _ in _COMPILED_PATTERNS:
        for pat in patterns:
            if pat.search(header):
                return key

    for key, patterns, _ in _COMPILED_PATTERNS:
        for pat in patterns:
            if pat.search(raw_text):
                return key

    return "KHAC"


def classify_requirements_batch(requirements: list[dict]) -> list[dict]:
    """Classify all requirements using SmartBot LLM in 1 batch call.

    Returns requirements with canonical_key, declaration_only, allowed_types added.
    Falls back to regex if LLM fails.
    """
    import json
    import logging
    from app.agents.shared.llm_client import call_llm_json

    logger = logging.getLogger(__name__)

    if not requirements:
        return requirements

    # Build concise list for LLM
    req_lines = []
    for r in requirements:
        rid = r.get("id", "?")
        raw = r.get("raw_text", "")[:150]
        req_lines.append(f"{rid}: {raw}")

    # All canonical keys with descriptions
    key_descriptions = "\n".join([
        f"- {e['canonical_key']}: {', '.join(e['keywords'][:3])}. "
        f"{'[KÊ KHAI - không cần bằng chứng]' if e['declaration_only'] else ''}"
        f"{'[CHỈ PHƯƠNG PHÁP - không đánh giá]' if e['evaluation_only'] else ''}"
        for e in TAXONOMY
    ])

    prompt = (
        'Phân loại các tiêu chí HSMT vào canonical_key phù hợp nhất. Trả JSON array.\n\n'
        'DANH SÁCH CANONICAL_KEY:\n'
        f'{key_descriptions}\n'
        '- NGHIA_VU_THUE: kê khai thuế, nộp thuế [KÊ KHAI]\n'
        '- KHAC: không thuộc loại nào ở trên\n\n'
        'OUTPUT: [{"id":"TC-001","canonical_key":"BAO_DAM_DU_THAU","declaration_only":true}, ...]\n\n'
        'Lưu ý:\n'
        '- declaration_only=true nếu tiêu chí chỉ cần kê khai/cam kết, không cần bằng chứng năng lực\n'
        '- Phân biệt: "bảo đảm dự thầu" ≠ "uy tín nhà thầu", "nghĩa vụ thuế" = kê khai\n\n'
        'TIÊU CHÍ:\n' + "\n".join(req_lines)
    )

    try:
        results = call_llm_json(
            step="classify_requirements",
            prompt=prompt,
            temperature=0,
            provider="smartbot",
        )

        # Map results back to requirements
        result_map = {r["id"]: r for r in results} if isinstance(results, list) else {}

        for req in requirements:
            rid = req.get("id", "")
            classified = result_map.get(rid, {})
            canonical_key = classified.get("canonical_key", "")

            # Validate canonical_key exists in taxonomy or is known extra key
            valid_keys = {e["canonical_key"] for e in TAXONOMY} | {"NGHIA_VU_THUE", "KHAC"}
            if canonical_key not in valid_keys:
                canonical_key = classify_requirement(req)  # regex fallback

            req["canonical_key"] = canonical_key
            req["declaration_only"] = classified.get("declaration_only", False)

            # Set allowed_types from taxonomy
            entry = get_taxonomy_entry(canonical_key)
            if entry:
                req["declaration_only"] = entry["declaration_only"]

        logger.info(f"[taxonomy] LLM classified {len(requirements)} requirements")
        return requirements

    except Exception as e:
        logger.warning(f"[taxonomy] LLM classify failed, using regex fallback: {e}")
        for req in requirements:
            req["canonical_key"] = classify_requirement(req)
            entry = get_taxonomy_entry(req["canonical_key"])
            req["declaration_only"] = entry["declaration_only"] if entry else False
        return requirements


def get_taxonomy_entry(canonical_key: str) -> TaxonomyEntry | None:
    """Look up taxonomy entry by canonical_key."""
    for entry in TAXONOMY:
        if entry["canonical_key"] == canonical_key:
            return entry
    return None


def get_allowed_types(canonical_key: str) -> list[str]:
    """Get allowed evidence types for Qdrant filtering."""
    entry = get_taxonomy_entry(canonical_key)
    return entry["allowed_types"] if entry else []


def is_declaration_only(canonical_key: str) -> bool:
    """Check if requirement is declaration-only (no evidence matching needed)."""
    entry = get_taxonomy_entry(canonical_key)
    return entry["declaration_only"] if entry else False


def is_evaluation_only(canonical_key: str) -> bool:
    """Check if requirement is evaluation/methodology only."""
    entry = get_taxonomy_entry(canonical_key)
    return entry["evaluation_only"] if entry else False
