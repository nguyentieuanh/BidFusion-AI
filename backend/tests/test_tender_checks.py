from app.agents.shared.tender_checks import (
    COMMITMENT_CONCLUSION,
    has_evaluation_criteria,
    is_commitment_only,
    parse_closing_time,
    summarize_matching,
)


def test_bid_notice_has_no_criteria() -> None:
    assert has_evaluation_criteria(["THÔNG BÁO MỜI THẦU " * 50]) is False
    assert has_evaluation_criteria(["Chương III. TIÊU CHUẨN\nĐÁNH GIÁ " * 50]) is True
    assert has_evaluation_criteria([""]) is None


def test_parse_closing_time() -> None:
    closing = parse_closing_time("24/12/2026 09:00")
    assert closing is not None and closing.isoformat() == "2026-12-24T09:00:00+07:00"
    assert parse_closing_time("") is None
    assert parse_closing_time("31/02/2026") is None


def test_commitment_only() -> None:
    assert is_commitment_only("Hiệu lực hồ sơ dự thầu: 90 ngày")
    assert is_commitment_only("Số tiền: 1 VND; Hình thức đảm bảo dự thầu: Cam kết (...thư bảo lãnh...)")
    assert not is_commitment_only("Có bảo đảm dự thầu. Thư bảo lãnh phải được đại diện hợp pháp ký tên.")


def test_commitment_is_not_counted_as_insufficient() -> None:
    summary = summarize_matching([{"conclusion": COMMITMENT_CONCLUSION}, {"conclusion": "Chưa đủ căn cứ"}])
    assert summary["total"] == 2 and summary["insufficient"] == 1
