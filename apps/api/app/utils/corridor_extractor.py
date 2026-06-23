from __future__ import annotations

import re

from app.utils.normalization import normalize_key

KNOWN_CORRIDOR_PATTERNS = [
    "outer ring road",
    "mbt road",
    "mysore road",
    "new horizon college road",
    "80 feet ring road",
    "sahakar nagar road",
    "subedar chatram road",
    "old madras road",
    "dr rajkumar road",
    "dhanvanthri road",
    "central street",
    "as char street",
    "kadubeesanahalli underpass",
]

KNOWN_CORRIDOR_KEYS = [normalize_key(value) for value in KNOWN_CORRIDOR_PATTERNS]
GENERIC_SUFFIXES = (
    "main_road",
    "cross_road",
    "ring_road",
    "road",
    "rd",
    "street",
    "circle",
    "underpass",
    "flyover",
    "market",
    "layout",
)


def normalize_corridor_name(name: str) -> str:
    key = normalize_key(name)
    return key or "unknown_corridor"


def display_corridor_name(corridor_key: str) -> str:
    return " ".join(part.capitalize() for part in corridor_key.split("_") if part)


def extract_corridor_name(location_text: str | None) -> str | None:
    key = normalize_key(location_text)
    if not key:
        return "unknown_corridor"
    for pattern in KNOWN_CORRIDOR_KEYS:
        if pattern in key:
            return pattern
    tokens = [token for token in key.split("_") if token]
    for index, token in enumerate(tokens):
        for suffix in GENERIC_SUFFIXES:
            suffix_tokens = suffix.split("_")
            if tokens[index : index + len(suffix_tokens)] == suffix_tokens:
                start = max(0, index - 3)
                end = min(len(tokens), index + len(suffix_tokens))
                return "_".join(tokens[start:end])
        if re.fullmatch(r"[a-z]*rd", token):
            start = max(0, index - 3)
            return "_".join(tokens[start : index + 1])
    return "unknown_corridor"
