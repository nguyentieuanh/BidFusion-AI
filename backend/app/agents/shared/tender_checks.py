"""Đọc thời điểm đóng thầu bằng quy tắc cố định (không gọi AI)."""
import re
from datetime import datetime, timedelta, timezone
from typing import Final

_VN_TZ: Final = timezone(timedelta(hours=7))
_CLOSING_TIME: Final = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}))?")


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
