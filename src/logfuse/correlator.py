from __future__ import annotations

from .models.log_entry import LogEntry

_CORRELATION_KEYWORDS = ("trace", "request", "correlation", "span")


def correlate(entries: list[LogEntry], field: str, value: str) -> list[LogEntry]:
    result = []
    for entry in entries:
        entry_value = entry.fields.get(field)
        if entry_value is not None and str(entry_value) == value:
            result.append(entry)
    result.sort(key=lambda e: (e.timestamp is None, e.timestamp or ""))
    return result


def find_correlation_fields(entries: list[LogEntry]) -> list[str]:
    field_names: set[str] = set()
    for entry in entries:
        for key in entry.fields:
            for keyword in _CORRELATION_KEYWORDS:
                if keyword in key.lower():
                    field_names.add(key)
                    break
    return sorted(field_names)
