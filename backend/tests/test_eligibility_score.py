from app.agents.shared.eligibility_score import compute_eligibility


def _results(kind: str, conclusion: str, count: int) -> list[dict]:
    return [{"type": kind, "conclusion": conclusion} for _ in range(count)]


def test_mandatory_weighs_three_times() -> None:
    results = (
        _results("bắt buộc", "Đạt", 8)
        + _results("bắt buộc", "Chưa đủ căn cứ", 2)
        + _results("chấm điểm", "Chưa đủ căn cứ", 3)
    )
    score = compute_eligibility(results)
    assert score["win_probability"] == 0.73
    assert score["eligibility_status"] == "needs_documents"


def test_mandatory_failure_is_not_eligible() -> None:
    score = compute_eligibility(_results("bắt buộc", "Đạt", 11) + _results("bắt buộc", "Không đạt", 1))
    assert score["eligibility_status"] == "not_eligible" and score["failed_mandatory"] == 1


def test_all_mandatory_passed_and_empty() -> None:
    assert compute_eligibility(_results("bắt buộc", "Đạt", 2))["eligibility_status"] == "eligible"
    assert compute_eligibility([])["win_probability"] is None
