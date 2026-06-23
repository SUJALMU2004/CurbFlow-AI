from pathlib import Path
import re
import uuid


def sanitize_filename(filename: str) -> str:
    base_name = Path(filename).name.strip()
    sanitized = re.sub(r"[^A-Za-z0-9._-]+", "_", base_name)
    return sanitized or "dataset.csv"


def validate_csv_filename(filename: str) -> bool:
    return Path(filename).suffix.lower() == ".csv"


def unique_stored_filename(filename: str) -> str:
    sanitized = sanitize_filename(filename)
    return f"{uuid.uuid4()}_{sanitized}"

