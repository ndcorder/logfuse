from __future__ import annotations

import json
from datetime import datetime, timezone

from ..models.log_entry import LogEntry

TIMESTAMP_FIELDS = ("timestamp", "time", "@timestamp", "ts", "datetime")
LEVEL_FIELDS = ("level", "log_level", "severity", "lvl")
MESSAGE_FIELDS = ("message", "msg", "text")

LEVEL_NORMALIZE = {
    "debug": "DEBUG",
    "info": "INFO",
    "information": "INFO",
    "warn": "WARN",
    "warning": "WARNING",
    "error": "ERROR",
    "err": "ERROR",
    "fatal": "FATAL",
    "critical": "CRITICAL",
    "trace": "TRACE",
}


class JsonParser:
    def parse(self, line: str, source_file: str, line_number: int = 0) -> LogEntry:
        try:
            data = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            return LogEntry(
                timestamp=None,
                level=None,
                message=line,
                source_file=source_file,
                raw=line,
                line_number=line_number,
            )

        if not isinstance(data, dict):
            return LogEntry(
                timestamp=None,
                level=None,
                message=line,
                source_file=source_file,
                raw=line,
                line_number=line_number,
            )

        timestamp = None
        level = None
        message = ""
        fields: dict = {}
        consumed_keys: set[str] = set()

        # Extract timestamp
        for key in TIMESTAMP_FIELDS:
            if key in data:
                timestamp = _parse_timestamp(data[key])
                consumed_keys.add(key)
                break

        # Extract level
        for key in LEVEL_FIELDS:
            if key in data:
                raw_level = str(data[key])
                level = LEVEL_NORMALIZE.get(raw_level.lower(), raw_level.upper())
                consumed_keys.add(key)
                break

        # Extract message
        for key in MESSAGE_FIELDS:
            if key in data:
                message = str(data[key])
                consumed_keys.add(key)
                break

        # Remaining keys go into fields
        for k, v in data.items():
            if k not in consumed_keys:
                fields[k] = v

        return LogEntry(
            timestamp=timestamp,
            level=level,
            message=message,
            source_file=source_file,
            fields=fields,
            raw=line,
            line_number=line_number,
        )


def _parse_timestamp(value: object) -> datetime | None:
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except (OSError, ValueError):
            return None

    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            pass
        # Try replacing Z with +00:00 for older Python
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    return None
