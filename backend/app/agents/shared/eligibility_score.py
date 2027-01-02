"""
Mức đáp ứng điều kiện dự thầu, tính bằng công thức (không gọi AI):
tổng trọng số tiêu chí Đạt / tổng trọng số mọi tiêu chí. Bắt buộc = 3, còn lại = 1.
"""
from typing import Final, Literal, TypedDict

from app.core.normalize import conclusion_is_fail, conclusion_is_pass

MANDATORY_WEIGHT: Final = 3
OPTIONAL_WEIGHT: Final = 1

EligibilityStatus = Literal["eligible", "needs_documents", "not_eligible"]


class Eligibility(TypedDict):
    win_probability: float | None
    eligibility_status: EligibilityStatus | None
    failed_mandatory: int
    insufficient_mandatory: int


def _is_mandatory(result: dict) -> bool:
    return "bắt buộc" in str(result.get("type") or "bắt buộc").lower()


def compute_eligibility(results: list[dict]) -> Eligibility:
    if not results:
        return {
            "win_probability": None, "eligibility_status": None,
            "failed_mandatory": 0, "insufficient_mandatory": 0,
        }

    total = passed = failed_mandatory = insufficient_mandatory = 0
    for result in results:
        mandatory = _is_mandatory(result)
        weight = MANDATORY_WEIGHT if mandatory else OPTIONAL_WEIGHT
        total += weight
        if conclusion_is_pass(result.get("conclusion")):
            passed += weight
        elif mandatory and conclusion_is_fail(result.get("conclusion")):
            failed_mandatory += 1
        elif mandatory:
            insufficient_mandatory += 1

    status: EligibilityStatus = "eligible"
    if failed_mandatory:
        status = "not_eligible"
    elif insufficient_mandatory:
        status = "needs_documents"

    return {
        "win_probability": round(passed / total, 2),
        "eligibility_status": status,
        "failed_mandatory": failed_mandatory,
        "insufficient_mandatory": insufficient_mandatory,
    }
