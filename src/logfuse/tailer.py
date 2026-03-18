from __future__ import annotations

import asyncio
from collections import deque
from pathlib import Path
from typing import AsyncGenerator

from .config import DEFAULT_INITIAL_LINES, POLL_INTERVAL
from .models.log_entry import LogEntry
from .parsers.auto_detect import detect_format, get_parser


class LogTailer:
    def __init__(self, files: list[Path], initial_lines: int = DEFAULT_INITIAL_LINES, follow: bool = True):
        self.files = files
        self.initial_lines = initial_lines
        self.follow = follow
        self._running = False
        self._positions: dict[Path, int] = {}
        self._parsers: dict[Path, object] = {}
        self._line_counts: dict[Path, int] = {}
        self._mtimes: dict[Path, float] = {}

    def stop(self) -> None:
        self._running = False

    async def tail(self) -> AsyncGenerator[LogEntry, None]:
        initial_entries: list[LogEntry] = []

        for file_path in self.files:
            if not file_path.exists():
                continue
            entries = self._read_initial(file_path)
            initial_entries.extend(entries)

        # Sort initial entries by timestamp (None timestamps go last)
        initial_entries.sort(key=lambda e: (e.timestamp is None, e.timestamp or ""))

        for entry in initial_entries:
            yield entry

        if not self.follow:
            return

        self._running = True
        while self._running:
            for file_path in self.files:
                if not file_path.exists():
                    continue

                try:
                    stat = file_path.stat()
                    file_size = stat.st_size
                    mtime = stat.st_mtime
                except OSError:
                    continue

                pos = self._positions.get(file_path, 0)
                old_mtime = self._mtimes.get(file_path, 0)

                # Detect truncation or same-size rewrite
                if file_size < pos or (file_size == pos and mtime != old_mtime and old_mtime > 0):
                    self._positions[file_path] = 0
                    self._line_counts[file_path] = 0
                    pos = 0

                self._mtimes[file_path] = mtime

                if file_size > pos:
                    try:
                        with open(file_path, "r", errors="replace") as f:
                            f.seek(pos)
                            new_data = f.read()
                            self._positions[file_path] = f.tell()
                    except OSError as e:
                        yield LogEntry(
                            timestamp=None,
                            level="ERROR",
                            message=f"Error reading {file_path}: {e}",
                            source_file=str(file_path),
                            raw="",
                        )
                        continue

                    parser = self._parsers.get(file_path)
                    line_num = self._line_counts.get(file_path, 0)

                    for line in new_data.splitlines():
                        if not line.strip():
                            continue
                        line_num += 1
                        if parser is None:
                            fmt = detect_format(line)
                            parser = get_parser(fmt)
                            self._parsers[file_path] = parser
                        if parser:
                            entry = parser.parse(line, str(file_path), line_num)
                        else:
                            entry = LogEntry(
                                timestamp=None,
                                level=None,
                                message=line,
                                source_file=str(file_path),
                                raw=line,
                                line_number=line_num,
                            )
                        yield entry

                    self._line_counts[file_path] = line_num

            await asyncio.sleep(POLL_INTERVAL)

    def _read_initial(self, file_path: Path) -> list[LogEntry]:
        entries: list[LogEntry] = []
        try:
            self._mtimes[file_path] = file_path.stat().st_mtime
            with open(file_path, "r", errors="replace") as f:
                all_lines = f.readlines()
                self._positions[file_path] = f.tell()
        except OSError:
            return entries

        # Take last N lines
        lines = all_lines[-self.initial_lines:]
        start_line = max(0, len(all_lines) - self.initial_lines)

        parser = None
        for i, line in enumerate(lines):
            stripped = line.rstrip("\n")
            if not stripped.strip():
                continue
            line_num = start_line + i + 1
            if parser is None:
                fmt = detect_format(stripped)
                parser = get_parser(fmt)
                self._parsers[file_path] = parser
            if parser:
                entry = parser.parse(stripped, str(file_path), line_num)
            else:
                entry = LogEntry(
                    timestamp=None,
                    level=None,
                    message=stripped,
                    source_file=str(file_path),
                    raw=stripped,
                    line_number=line_num,
                )
            entries.append(entry)

        self._line_counts[file_path] = start_line + len(lines)
        return entries
