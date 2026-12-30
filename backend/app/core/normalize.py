"""
Text normalization utilities — tránh so sánh tuyệt đối.
Tất cả comparisons phải qua đây.
"""
import re
import unicodedata


def normalize_text(text: str | None) -> str:
    """Normalize text for comparison: lowercase, strip, normalize unicode."""
    if not text:
        return ""
    # Unicode NFC normalization (đảm bảo "ồ" == "ồ" dù compose khác)
    text = unicodedata.normalize("NFC", text)
    return text.strip().lower()


def normalize_status(status: str | None) -> str:
    """Normalize tender status for comparison."""
    return normalize_text(status)


def status_eq(a: str | None, b: str) -> bool:
    """Compare statuses case-insensitively."""
    return normalize_status(a) == normalize_status(b)


def status_in(status: str | None, values: list[str]) -> bool:
    """Check if status matches any value (case-insensitive)."""
    n = normalize_status(status)
    return n in [normalize_status(v) for v in values]


def conclusion_eq(conclusion: str | None, target: str) -> bool:
    """
    Compare AI conclusion (Đạt/Không đạt/Chưa đủ căn cứ) normalized.
    Handles: "Đạt", "đạt", "DAT", "Dat", "ĐẠT" etc.
    """
    c = normalize_text(conclusion)
    t = normalize_text(target)

    # Also handle without diacritics
    c_ascii = remove_diacritics(c)
    t_ascii = remove_diacritics(t)

    return c == t or c_ascii == t_ascii


def conclusion_is_pass(conclusion: str | None) -> bool:
    """Check if conclusion means "passed" in any form."""
    c = normalize_text(conclusion)
    c_ascii = remove_diacritics(c)
    return c in ["đạt", "dat", "pass", "passed", "đã đạt"] or c_ascii in ["dat"]


def conclusion_is_fail(conclusion: str | None) -> bool:
    """Check if conclusion means "failed" in any form."""
    c = normalize_text(conclusion)
    c_ascii = remove_diacritics(c)
    return "không đạt" in c or "khong dat" in c_ascii or c in ["fail", "failed"]


def conclusion_is_insufficient(conclusion: str | None) -> bool:
    """Check if conclusion means "insufficient evidence"."""
    c = normalize_text(conclusion)
    return "chưa đủ" in c or "chua du" in remove_diacritics(c) or "insufficient" in c


def remove_diacritics(text: str) -> str:
    """Remove Vietnamese diacritics for fuzzy comparison."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).replace("đ", "d").replace("Đ", "D")


def fuzzy_contains(haystack: str | None, needle: str) -> bool:
    """Check if haystack contains needle (case + diacritics insensitive)."""
    if not haystack:
        return False
    h = remove_diacritics(normalize_text(haystack))
    n = remove_diacritics(normalize_text(needle))
    return n in h
