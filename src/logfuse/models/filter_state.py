from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .log_entry import LogEntry


@dataclass
class FilterCondition:
    field: str
    operator: str  # "=", "!=", "~="
    value: str

    def matches(self, entry: LogEntry) -> bool:
        entry_value = None
        # Check top-level attributes first
        if self.field == "level":
            entry_value = entry.level
        elif self.field == "message":
            entry_value = entry.message
        elif self.field == "source_file":
            entry_value = entry.source_file
        else:
            entry_value = entry.fields.get(self.field)

        if entry_value is None:
            return self.operator == "!="

        entry_value = str(entry_value)

        if self.operator == "=":
            return entry_value == self.value
        elif self.operator == "!=":
            return entry_value != self.value
        elif self.operator == "~=":
            return bool(re.search(self.value, entry_value))
        return False


@dataclass
class FilterState:
    filters: dict[str, FilterCondition] = field(default_factory=dict)
    search_query: str | None = None
    time_start: datetime | None = None
    time_end: datetime | None = None

    def matches(self, entry: LogEntry) -> bool:
        for condition in self.filters.values():
            if not condition.matches(entry):
                return False

        if self.search_query:
            query = self.search_query.lower()
            found = query in entry.message.lower()
            if not found:
                for v in entry.fields.values():
                    if query in str(v).lower():
                        found = True
                        break
            if not found:
                return False

        if self.time_start and entry.timestamp:
            if entry.timestamp < self.time_start:
                return False

        if self.time_end and entry.timestamp:
            if entry.timestamp > self.time_end:
                return False

        return True

    @staticmethod
    def parse_filter_string(text: str) -> FilterState:
        state = FilterState()
        if not text or not text.strip():
            return state

        tokens = _tokenize(text.strip())
        for token in tokens:
            # Time filters
            time_match = re.match(r"^time([><])(.+)$", token)
            if time_match:
                op = time_match.group(1)
                val = time_match.group(2)
                dt = _parse_time_value(val)
                if dt:
                    if op == ">":
                        state.time_start = dt
                    else:
                        state.time_end = dt
                continue

            # Regex match
            m = re.match(r"^(\w+)(~=|!=|=)(.+)$", token)
            if m:
                field_name, operator, value = m.group(1), m.group(2), m.group(3)
                condition = FilterCondition(field=field_name, operator=operator, value=value)
                state.filters[field_name] = condition

        return state


def _tokenize(text: str) -> list[str]:
    tokens = []
    current = []
    in_quotes = False
    for ch in text:
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == " " and not in_quotes:
            if current:
                tokens.append("".join(current))
                current = []
        else:
            current.append(ch)
    if current:
        tokens.append("".join(current))
    return tokens


def _parse_time_value(val: str) -> datetime | None:
    # Relative: -1h, -30m, -7d
    rel_match = re.match(r"^-(\d+)([hmd])$", val)
    if rel_match:
        amount = int(rel_match.group(1))
        unit = rel_match.group(2)
        now = datetime.now(timezone.utc)
        if unit == "h":
            return now - timedelta(hours=amount)
        elif unit == "m":
            return now - timedelta(minutes=amount)
        elif unit == "d":
            return now - timedelta(days=amount)

    # ISO format
    try:
        return datetime.fromisoformat(val)
    except ValueError:
        return None
