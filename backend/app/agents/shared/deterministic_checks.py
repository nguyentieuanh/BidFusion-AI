"""
Deterministic Checks — kiểm toán số học & chấm điểm minh bạch.

Thay thế LLM cho các bài toán có thể tính cứng bằng Python:
  - evaluate_financial_requirement(): So sánh doanh thu/tài sản/tín dụng từ DB
  - detect_external_attachment(): Phát hiện tiêu chí dẫn chiếu file ngoài
  - compute_win_probability(): Công thức minh bạch thay ước lượng % cảm tính
"""
import logging
import re
from datetime import date

logger = logging.getLogger(__name__)


# ============================================================
# Financial Requirement Evaluation
# ============================================================

def evaluate_financial_requirement(
    req: dict,
    financials: list[dict],
    canonical_key: str,
) -> dict | None:
    """Evaluate financial requirements deterministically from DB data.

    Returns result dict if applicable, None if not a financial requirement
    or insufficient data to compute.

    Supported canonical_keys:
      - BCTC_DTBQ: Doanh thu bình quân N năm ≥ min_value
      - BCTC_TSR:  Tài sản ròng (equity) > 0 hoặc ≥ threshold
      - NGUON_LUC_TC: Hạn mức tín dụng / vốn lưu động ≥ threshold
    """
    if canonical_key not in ("BCTC_DTBQ", "BCTC_TSR", "NGUON_LUC_TC"):
        return None

    if not financials:
        return {
            "conclusion": "Chưa đủ căn cứ",
            "reasoning": "Chưa có dữ liệu tài chính trong hồ sơ năng lực",
            "evidence_used": [],
            "computed_values": {},
        }

    parsed = req.get("parsed_params", {}) or {}
    min_value = parsed.get("min_value", 0) or 0
    time_window = parsed.get("time_window_years", 3) or 3

    if canonical_key == "BCTC_DTBQ":
        return _eval_dtbq(financials, min_value, time_window)
    elif canonical_key == "BCTC_TSR":
        return _eval_tsr(financials, min_value)
    elif canonical_key == "NGUON_LUC_TC":
        return _eval_nltc(financials, min_value)

    return None


def _eval_dtbq(financials: list[dict], min_value: int, years: int) -> dict:
    """Doanh thu bình quân N năm gần nhất."""
    current_year = date.today().year
    target_years = list(range(current_year - years, current_year))

    revenues = []
    evidence = []
    for f in financials:
        yr = f.get("year")
        rev = f.get("revenue")
        if yr in target_years and rev is not None:
            revenues.append(rev)
            audited = "✓ đã kiểm toán" if f.get("audited") else "chưa kiểm toán"
            evidence.append(f"Năm {yr}: doanh thu {rev:,.0f} VND ({audited})")

    if not revenues:
        return {
            "conclusion": "Chưa đủ căn cứ",
            "reasoning": f"Chưa có dữ liệu doanh thu cho giai đoạn {target_years[0]}-{target_years[-1]}",
            "evidence_used": [],
            "computed_values": {"target_years": target_years},
        }

    avg_revenue = sum(revenues) / len(revenues)
    passed = avg_revenue >= min_value if min_value > 0 else True

    return {
        "conclusion": "Đạt" if passed else "Không đạt",
        "reasoning": (
            f"Doanh thu bình quân {len(revenues)} năm ({target_years[0]}-{target_years[-1]}): "
            f"{avg_revenue:,.0f} VND. "
            f"{'≥' if passed else '<'} ngưỡng {min_value:,.0f} VND."
            + (f" (Thiếu {years - len(revenues)} năm dữ liệu)" if len(revenues) < years else "")
        ),
        "evidence_used": evidence,
        "computed_values": {
            "avg_revenue": avg_revenue,
            "min_value": min_value,
            "years_available": len(revenues),
            "years_required": years,
        },
    }


def _eval_tsr(financials: list[dict], min_value: int) -> dict:
    """Tài sản ròng (vốn chủ sở hữu / equity)."""
    # Use most recent year
    sorted_fin = sorted(financials, key=lambda f: f.get("year", 0), reverse=True)

    for f in sorted_fin:
        equity = f.get("equity")
        if equity is not None:
            yr = f.get("year")
            threshold = min_value if min_value > 0 else 0
            passed = equity >= threshold

            return {
                "conclusion": "Đạt" if passed else "Không đạt",
                "reasoning": (
                    f"Vốn chủ sở hữu năm {yr}: {equity:,.0f} VND. "
                    f"{'≥' if passed else '<'} ngưỡng {threshold:,.0f} VND."
                ),
                "evidence_used": [f"Năm {yr}: VCSH {equity:,.0f} VND"],
                "computed_values": {"equity": equity, "year": yr, "threshold": threshold},
            }

    return {
        "conclusion": "Chưa đủ căn cứ",
        "reasoning": "Chưa có dữ liệu vốn chủ sở hữu",
        "evidence_used": [],
        "computed_values": {},
    }


def _eval_nltc(financials: list[dict], min_value: int) -> dict:
    """Nguồn lực tài chính (hạn mức tín dụng / vốn lưu động)."""
    sorted_fin = sorted(financials, key=lambda f: f.get("year", 0), reverse=True)

    for f in sorted_fin:
        credit = f.get("credit_line")
        if credit is not None:
            yr = f.get("year")
            passed = credit >= min_value if min_value > 0 else credit > 0

            return {
                "conclusion": "Đạt" if passed else "Không đạt",
                "reasoning": (
                    f"Hạn mức tín dụng năm {yr}: {credit:,.0f} VND. "
                    f"{'≥' if passed else '<'} ngưỡng {min_value:,.0f} VND."
                ),
                "evidence_used": [f"Năm {yr}: hạn mức tín dụng {credit:,.0f} VND"],
                "computed_values": {"credit_line": credit, "year": yr, "min_value": min_value},
            }

    return {
        "conclusion": "Chưa đủ căn cứ",
        "reasoning": "Chưa có dữ liệu hạn mức tín dụng",
        "evidence_used": [],
        "computed_values": {},
    }


# ============================================================
# External Attachment Detection
# ============================================================

_ATTACHMENT_PATTERNS = re.compile(
    r"(?:Mục|mục|Phụ lục|phụ lục)\s*\d+\s*\.(?:pdf|docx?|xlsx?)"
    r"|file đính kèm|tài liệu đính kèm|tài liệu kèm theo"
    r"|xem chi tiết tại.*(?:\.pdf|\.docx?)"
    r"|theo bảng.*đính kèm",
    re.IGNORECASE,
)


def detect_external_attachment(req_text: str) -> dict:
    """Detect if a requirement references external attachment files.

    Returns:
        {"needs_attachment_parse": bool, "attachment_hint": str}
    """
    match = _ATTACHMENT_PATTERNS.search(req_text)
    if match:
        return {
            "needs_attachment_parse": True,
            "attachment_hint": match.group(0).strip(),
        }
    return {
        "needs_attachment_parse": False,
        "attachment_hint": "",
    }


# ============================================================
# Win Probability — Transparent Scoring
# ============================================================

def compute_win_probability(
    matching_results: list[dict],
    requirements: list[dict],
) -> dict:
    """Compute win probability using transparent formula.

    Replaces LLM-based estimation with deterministic scoring:
      - Base: 0.15 + 0.70 * pass_rate  → range [0.15, 0.85]
      - If any mandatory requirement fails → 0.05 (near-zero chance)
      - Always confidence_level="low", basis="scoring_model_no_history"
    """
    if not matching_results:
        return {
            "win_probability": None,
            "confidence_level": "low",
            "basis": "scoring_model_no_history",
            "reasoning": "Không có kết quả đối chiếu",
            "strengths": [],
            "weaknesses": [],
        }

    total = len(matching_results)
    passed = sum(1 for r in matching_results if r.get("conclusion") == "Đạt")
    failed = sum(1 for r in matching_results if r.get("conclusion") == "Không đạt")
    insufficient = total - passed - failed

    # Build requirement lookup for type checking
    req_map = {r.get("id"): r for r in requirements}

    # Check mandatory failures
    mandatory_failures = []
    for mr in matching_results:
        if mr.get("conclusion") != "Không đạt":
            continue
        req = req_map.get(mr.get("requirement_id"), {})
        if req.get("type") == "bắt buộc":
            mandatory_failures.append(mr.get("requirement_id", "?"))

    # Strengths / weaknesses — use first line of raw_text as label
    strengths = []
    weaknesses = []
    for mr in matching_results:
        req = req_map.get(mr.get("requirement_id"), {})
        raw = (req.get("raw_text") or mr.get("raw_text") or "").strip()
        # First line or first sentence as label
        label = raw.split("\n")[0][:120]
        rid = mr.get("requirement_id", "")

        if mr.get("conclusion") == "Đạt":
            strengths.append(f"{rid}: {label}")
        elif mr.get("conclusion") == "Không đạt":
            gap = mr.get("gap", "") or ""
            weaknesses.append(f"{rid}: {label} → {gap}"[:150])
        else:
            # "Chưa đủ căn cứ" — cũng là điểm yếu cần bổ sung
            gap = mr.get("gap", "") or "Cần bổ sung hồ sơ"
            weaknesses.append(f"{rid}: {label} → {gap}"[:150])

    # Calculate
    if mandatory_failures:
        win_prob = 0.05
        reasoning = (
            f"Có {len(mandatory_failures)} tiêu chí bắt buộc Không đạt "
            f"({', '.join(mandatory_failures[:3])}). "
            f"Xác suất trúng thầu gần bằng 0."
        )
    else:
        pass_rate = passed / total if total > 0 else 0
        win_prob = round(0.15 + 0.70 * pass_rate, 2)
        reasoning = (
            f"Đạt {passed}/{total} tiêu chí (pass_rate={pass_rate:.0%}). "
            f"Không đạt: {failed}, Chưa đủ căn cứ: {insufficient}. "
            f"Công thức: 0.15 + 0.70 × {pass_rate:.2f} = {win_prob:.2f}"
        )

    return {
        "win_probability": win_prob,
        "confidence_level": "low",
        "basis": "scoring_model_no_history",
        "reasoning": reasoning,
        "strengths": strengths[:10],
        "weaknesses": weaknesses[:10],
    }
