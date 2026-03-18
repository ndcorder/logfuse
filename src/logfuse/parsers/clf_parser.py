from __future__ import annotations

import re
from datetime import datetime

from ..models.log_entry import LogEntry

# Common Log Format regex
_CLF_RE = re.compile(
    r'^(\S+)\s+'           # host
    r'(\S+)\s+'            # ident
    r'(\S+)\s+'            # authuser
    r'\[([^\]]+)\]\s+'     # timestamp
    r'"([^"]+)"\s+'        # request
    r'(\d{3})\s+'          # status
    r'(\S+)'               # bytes
)

_CLF_DATE_FORMAT = "%d/%b/%Y:%H:%M:%S %z"


class ClfParser:
    def parse(self, line: str, source_file: str, line_number: int = 0) -> LogEntry:
        match = _CLF_RE.match(line)
        if not match:
            return LogEntry(
                timestamp=None,
                level=None,
                message=line,
                source_file=source_file,
                raw=line,
                line_number=line_number,
            )

        host, ident, authuser, ts_str, request, status_str, bytes_str = match.groups()

        timestamp = None
        try:
            timestamp = datetime.strptime(ts_str, _CLF_DATE_FORMAT)
        except ValueError:
            pass

        status = int(status_str)
        level = _status_to_level(status)

        # Parse request into method, path, protocol
        request_parts = request.split(" ", 2)
        method = request_parts[0] if len(request_parts) > 0 else ""
        path = request_parts[1] if len(request_parts) > 1 else ""
        protocol = request_parts[2] if len(request_parts) > 2 else ""

        fields = {
            "host": host,
            "ident": ident,
            "authuser": authuser,
            "method": method,
            "path": path,
            "protocol": protocol,
            "status": status,
            "bytes": bytes_str,
        }

        message = request

        return LogEntry(
            timestamp=timestamp,
            level=level,
            message=message,
            source_file=source_file,
            fields=fields,
            raw=line,
            line_number=line_number,
        )


def _status_to_level(status: int) -> str:
    if status >= 500:
        return "ERROR"
    elif status >= 400:
        return "WARN"
    else:
        return "INFO"
