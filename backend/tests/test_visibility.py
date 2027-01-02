from app.agents.shared.visibility import refresh_scores, visible_analysis


def _analysis() -> dict:
    return {
        "requirements": [{"id": "TC-001"}, {"id": "TC-002"}],
        "matching": {"matching_results": [
            {"requirement_id": "TC-001", "conclusion": "Đạt", "type": "bắt buộc"},
            {"requirement_id": "TC-002", "conclusion": "Không đạt", "type": "bắt buộc", "gap": "x"},
        ]},
    }


def test_deleted_requirement_is_not_scored_and_can_come_back() -> None:
    analysis = _analysis()
    assert refresh_scores(analysis, {"TC-002"}) == 1.0
    assert analysis["matching"]["summary"] == {"total": 1, "passed": 1, "failed": 0, "insufficient": 0, "gaps": 0}
    assert len(analysis["matching"]["matching_results"]) == 2  # dữ liệu gốc còn nguyên
    assert refresh_scores(analysis, set()) == 0.5


def test_visible_analysis_hides_without_mutating() -> None:
    analysis = _analysis()
    shown = visible_analysis(analysis, {"TC-001"})
    assert [r["id"] for r in shown["requirements"]] == ["TC-002"]
    assert len(analysis["requirements"]) == 2
