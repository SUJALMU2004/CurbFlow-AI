from datetime import datetime, timezone
from typing import Any

from dateutil import parser
from zoneinfo import ZoneInfo

from app.utils.normalization import is_blank


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


IST = ZoneInfo("Asia/Kolkata")


def classify_time_window(hour: int) -> tuple[str, str]:
    if 0 <= hour <= 2:
        return "late_night", "Late Night, 00-02"
    if 3 <= hour <= 7:
        return "early_morning", "Early Morning, 03-07"
    if 8 <= hour <= 11:
        return "morning_peak", "Morning Peak, 08-11"
    if 12 <= hour <= 15:
        return "afternoon", "Afternoon, 12-15"
    if 16 <= hour <= 19:
        return "evening", "Evening, 16-19"
    return "night", "Night, 20-23"


def parse_datetime_features(value: Any) -> tuple[dict[str, Any], str | None]:
    empty_features = {
        "created_datetime_utc": None,
        "created_datetime_ist": None,
        "created_date": None,
        "created_hour": None,
        "day_of_week": None,
        "day_name": None,
        "is_weekend": False,
        "month": None,
        "time_window": None,
        "time_window_label": None,
    }
    if is_blank(value):
        return empty_features, "missing_timestamp"
    try:
        parsed = parser.parse(str(value).strip())
    except (TypeError, ValueError, OverflowError):
        return empty_features, "invalid_timestamp"
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    utc_value = parsed.astimezone(timezone.utc)
    ist_value = utc_value.astimezone(IST)
    time_window, time_window_label = classify_time_window(ist_value.hour)
    return {
        "created_datetime_utc": utc_value,
        "created_datetime_ist": ist_value,
        "created_date": ist_value.date(),
        "created_hour": ist_value.hour,
        "day_of_week": ist_value.weekday(),
        "day_name": ist_value.strftime("%A"),
        "is_weekend": ist_value.weekday() >= 5,
        "month": ist_value.month,
        "time_window": time_window,
        "time_window_label": time_window_label,
    }, None
