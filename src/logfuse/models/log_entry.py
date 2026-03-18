from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class LogEntry:
    timestamp: datetime | None
    level: str | None
    message: str
    source_file: str
    fields: dict[str, Any] = field(default_factory=dict)
    raw: str = ""
    line_number: int = 0
