from __future__ import annotations

import csv
from io import StringIO
from typing import Any


def rows_to_csv(headers: list[str], rows: list[dict[str, Any]]) -> str:
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=headers, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({header: _cell(row.get(header)) for header in headers})
    return buffer.getvalue()


def _cell(value: Any) -> Any:
    if value is None:
        return ""
    return value
