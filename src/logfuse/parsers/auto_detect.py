from __future__ import annotations

import re

from .json_parser import JsonParser
from .logfmt_parser import LogfmtParser
from .clf_parser import ClfParser

_CLF_RE = re.compile(
    r'^\S+\s+\S+\s+\S+\s+\[[^\]]+\]\s+"[^"]+"\s+\d{3}\s+\S+'
)
_LOGFMT_RE = re.compile(r'(\w+=(?:"[^"]*"|\S+)\s*){2,}')


def detect_format(line: str) -> str:
    stripped = line.strip()
    if not stripped:
        return "plain"

    if stripped.startswith("{"):
        try:
            import json
            json.loads(stripped)
            return "json"
        except (ValueError, Exception):
            pass

    if _CLF_RE.match(stripped):
        return "clf"

    if _LOGFMT_RE.match(stripped):
        return "logfmt"

    return "plain"


_PARSERS = {
    "json": JsonParser,
    "logfmt": LogfmtParser,
    "clf": ClfParser,
}


def get_parser(format: str) -> JsonParser | LogfmtParser | ClfParser | None:
    cls = _PARSERS.get(format)
    if cls:
        return cls()
    return None
