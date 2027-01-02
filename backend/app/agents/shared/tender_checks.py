"""
Kiểm tra gói thầu bằng quy tắc cố định (không gọi AI):
file có phải HSMT không, thời điểm đóng thầu, và tiêu chí chỉ cần cam kết.
"""
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Final, TypedDict

from app.core.normalize import conclusion_is_fail, conclusion_is_pass

COMMITMENT_CONCLUSION: Final = "Cần cam kết"
MISSING_CRITERIA_REASON: Final = (
    "Chưa có hồ sơ mời thầu: tài liệu đã tải lên không có phần tiêu chuẩn đánh giá, "
    "nên chưa thể ước tính khả năng trúng thầu."
)

# File scan cho rất ít chữ, khi đó không đủ căn cứ để kết luận thiếu HSMT
_MIN_READABLE_CHARS: Final = 500
_VN_TZ: Final = timezone(timedelta(hours=7))
_CLOSING_TIME: Final = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?")
_COMMITMENT_ONLY: Final = (
    re.compile(r"^hiệu lực (của )?(hồ sơ dự thầu|e-hsdt)"),
    re.compile(r"hình thức (đảm bảo|bảo đảm) dự thầu\s*:\s*cam kết"),
)


class MatchingSummary(TypedDict):
    total: int
    passed: int
    failed: int
    insufficient: int
    gaps: int


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).lower().split())


def has_evaluation_criteria(texts: list[str]) -> bool | None:
    """False khi tài liệu đọc được nhưng không có phần tiêu chuẩn đánh giá; None khi không đọc được."""
    joined = _normalize(" ".join(texts))
    if len(joined) < _MIN_READABLE_CHARS:
        return None
    return "tiêu chuẩn đánh giá" in joined


def parse_closing_time(value: str | None) -> datetime | None:
    """Đọc 'dd/mm/yyyy hh:mm' (giờ Việt Nam)."""
    match = _CLOSING_TIME.search(value or "")
    if not match:
        return None
    day, month, year, hour, minute = (int(part or 0) for part in match.groups())
    try:
        return datetime(year, month, day, hour, minute, tzinfo=_VN_TZ)
    except ValueError:
        return None


def is_commitment_only(requirement_text: str) -> bool:
    text = _normalize(requirement_text)
    return any(pattern.search(text) for pattern in _COMMITMENT_ONLY)


def summarize_matching(results: list[dict]) -> MatchingSummary:
    passed = sum(1 for r in results if conclusion_is_pass(r.get("conclusion")))
    failed = sum(1 for r in results if conclusion_is_fail(r.get("conclusion")))
    commitments = sum(1 for r in results if r.get("conclusion") == COMMITMENT_CONCLUSION)
    return {
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "insufficient": len(results) - passed - failed - commitments,
        "gaps": sum(1 for r in results if r.get("gap")),
    }
