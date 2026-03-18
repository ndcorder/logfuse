from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .models.log_entry import LogEntry


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return json.dumps(value)
    return value


def export_json(entries: list[LogEntry], path: Path) -> int:
    records = []
    for entry in entries:
        record: dict[str, Any] = {
            "timestamp": entry.timestamp.isoformat() if entry.timestamp else None,
            "level": entry.level,
            "message": entry.message,
            "source_file": entry.source_file,
            "line_number": entry.line_number,
        }
        for k, v in entry.fields.items():
            record[k] = _serialize_value(v)
        records.append(record)

    with open(path, "w") as f:
        json.dump(records, f, indent=2, default=str)

    return len(records)


def export_csv(entries: list[LogEntry], path: Path) -> int:
    # Collect all unique field names
    all_field_names: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        for key in entry.fields:
            if key not in seen:
                all_field_names.append(key)
                seen.add(key)

    base_columns = ["timestamp", "level", "message", "source_file", "line_number"]
    headers = base_columns + all_field_names

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for entry in entries:
            row = [
                entry.timestamp.isoformat() if entry.timestamp else "",
                entry.level or "",
                entry.message,
                entry.source_file,
                entry.line_number,
            ]
            for field_name in all_field_names:
                val = entry.fields.get(field_name, "")
                if isinstance(val, dict):
                    val = json.dumps(val)
                row.append(val)
            writer.writerow(row)

    return len(entries)
