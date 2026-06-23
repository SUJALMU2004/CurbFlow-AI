from __future__ import annotations

import hashlib
from typing import Any

from app.utils.normalization import clean_text, normalize_key


def stable_record_hash(values: list[Any]) -> str:
    normalized_values: list[str] = []
    for value in values:
        cleaned = clean_text(value)
        normalized_values.append(normalize_key(cleaned) if cleaned is not None else "")
    payload = "|".join(normalized_values)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
