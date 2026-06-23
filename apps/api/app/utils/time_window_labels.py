TIME_WINDOW_LABELS = {
    "late_night": "Late Night, 00-02",
    "early_morning": "Early Morning, 03-07",
    "morning_peak": "Morning Peak, 08-11",
    "afternoon": "Afternoon, 12-15",
    "evening": "Evening, 16-19",
    "night": "Night, 20-23",
}

TIME_WINDOWS = list(TIME_WINDOW_LABELS.keys())


def label_for_time_window(window: str | None) -> str:
    return TIME_WINDOW_LABELS.get(window or "", "Unknown")
