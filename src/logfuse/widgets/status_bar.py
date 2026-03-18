from __future__ import annotations

from textual.widgets import Static


class LogStatusBar(Static):
    def __init__(self, **kwargs) -> None:
        super().__init__("", **kwargs)
        self._total = 0
        self._filtered = 0
        self._file_count = 0
        self._active_filters = 0
        self._is_tailing = True

    def update_stats(
        self,
        total: int,
        filtered: int,
        file_count: int,
        active_filters: int,
        is_tailing: bool,
    ) -> None:
        self._total = total
        self._filtered = filtered
        self._file_count = file_count
        self._active_filters = active_filters
        self._is_tailing = is_tailing
        tail_status = "LIVE" if is_tailing else "PAUSED"
        text = (
            f" {filtered}/{total} entries | "
            f"{file_count} files | "
            f"{active_filters} filters | "
            f"{tail_status}"
        )
        self.update(text)
