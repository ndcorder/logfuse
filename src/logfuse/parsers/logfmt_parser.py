from __future__ import annotations

import re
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

# Matches key=value or key="quoted value" pairs
_LOGFMT_RE = re.compile(r'(\w+)=(?:"((?:[^"\\]|\\.)*)"|(\S+))')


class LogfmtParser:
    def parse(self, line: str, source_file: str, line_number: int = 0) -> LogEntry:
        pairs = _LOGFMT_RE.findall(line)
        if not pairs:
            return LogEntry(
                timestamp=None,
                level=None,
                message=line,
                source_file=source_file,
                raw=line,
                line_number=line_number,
            )

        data: dict[str, str] = {}
        for key, quoted_val, plain_val in pairs:
            value = quoted_val if quoted_val else plain_val
            # Unescape
            value = value.replace('\\"', '"').replace("\\\\", "\\")
            data[key] = value

        timestamp = None
        level = None
        message = ""
        fields: dict = {}
        consumed_keys: set[str] = set()

        for key in TIMESTAMP_FIELDS:
            if key in data:
                timestamp = _parse_timestamp(data[key])
                consumed_keys.add(key)
                break

        for key in LEVEL_FIELDS:
            if key in data:
                raw_level = data[key]
                level = LEVEL_NORMALIZE.get(raw_level.lower(), raw_level.upper())
                consumed_keys.add(key)
                break

        for key in MESSAGE_FIELDS:
            if key in data:
                message = data[key]
                consumed_keys.add(key)
                break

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


def _parse_timestamp(value: str) -> datetime | None:
    # Try numeric (epoch)
    try:
        ts = float(value)
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    except ValueError:
        pass

    try:
        return datetime.fromisoformat(value)
    except ValueError:
        pass

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
