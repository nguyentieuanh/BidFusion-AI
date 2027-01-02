"""Lọc nội dung đã xoá mềm và tính lại số liệu trên phần còn hiệu lực."""
from collections.abc import Collection

from app.agents.shared.eligibility_score import compute_eligibility
from app.core.normalize import conclusion_is_fail, conclusion_is_pass


def visible_results(results: list[dict], hidden: Collection[str]) -> list[dict]:
    return [r for r in results if r.get("requirement_id") not in hidden]


def refresh_scores(analysis: dict, hidden: Collection[str]) -> float | None:
    """Ghi lại summary và mức đáp ứng điều kiện; trả về tỷ lệ để lưu vào tender."""
    matching = analysis.get("matching") or {}
    results = visible_results(matching.get("matching_results") or [], hidden)
    passed = sum(1 for r in results if conclusion_is_pass(r.get("conclusion")))
    failed = sum(1 for r in results if conclusion_is_fail(r.get("conclusion")))
    matching["summary"] = {
        "total": len(results), "passed": passed, "failed": failed,
        "insufficient": len(results) - passed - failed,
        "gaps": sum(1 for r in results if r.get("gap")),
    }
    analysis["matching"] = matching
    eligibility = compute_eligibility(results)
    analysis["win_probability"] = {**(analysis.get("win_probability") or {}), **eligibility}
    return eligibility["win_probability"]


def visible_analysis(analysis: dict, hidden: Collection[str]) -> dict:
    """Bản sao kết quả phân tích, đã bỏ tiêu chí bị xoá."""
    if not hidden or not analysis.get("matching"):
        return analysis
    return {
        **analysis,
        "requirements": [r for r in analysis.get("requirements") or [] if r.get("id") not in hidden],
        "matching": {
            **analysis["matching"],
            "matching_results": visible_results(analysis["matching"].get("matching_results") or [], hidden),
        },
    }
