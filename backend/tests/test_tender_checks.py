from app.agents.shared.tender_checks import parse_closing_time


def test_parse_closing_time() -> None:
    closing = parse_closing_time("24/12/2026 09:00")
    assert closing is not None and closing.isoformat() == "2026-12-24T09:00:00+07:00"
    assert parse_closing_time("") is None
    assert parse_closing_time("31/02/2026") is None
