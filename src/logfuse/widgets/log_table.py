from __future__ import annotations

from textual.widgets import DataTable
from textual.message import Message

from ..models.log_entry import LogEntry
from ..models.filter_state import FilterState
from ..config import LEVEL_COLORS


class LogTable(DataTable):

    class EntrySelected(Message):
        def __init__(self, entry: LogEntry) -> None:
            super().__init__()
            self.entry = entry

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._all_entries: list[LogEntry] = []
        self._visible_entries: list[LogEntry] = []
        self._filter_state: FilterState = FilterState()
        self._columns_added = False
        self._auto_scroll = True

    def on_mount(self) -> None:
        self.cursor_type = "row"

    def _ensure_columns(self) -> None:
        if not self._columns_added:
            self.add_columns("Timestamp", "Level", "Source", "Message")
            self._columns_added = True

    def set_entries(self, entries: list[LogEntry]) -> None:
        self._all_entries = list(entries)
        self._apply_filter()

    def add_entry(self, entry: LogEntry) -> None:
        self._all_entries.append(entry)
        if self._filter_state.matches(entry):
            self._visible_entries.append(entry)
            self._ensure_columns()
            self._add_row(entry)
            if self._auto_scroll:
                self.scroll_end(animate=False)

    def apply_filter(self, filter_state: FilterState) -> None:
        self._filter_state = filter_state
        self._apply_filter()

    def _apply_filter(self) -> None:
        self._visible_entries = [
            e for e in self._all_entries if self._filter_state.matches(e)
        ]
        self.clear()
        self._columns_added = False
        self._ensure_columns()
        for entry in self._visible_entries:
            self._add_row(entry)

    def _add_row(self, entry: LogEntry) -> None:
        ts_str = entry.timestamp.strftime("%H:%M:%S.%f")[:-3] if entry.timestamp else ""
        level = entry.level or ""
        source = entry.source_file.rsplit("/", 1)[-1] if entry.source_file else ""
        msg = entry.message[:200]
        self.add_row(ts_str, level, source, msg)

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        idx = event.cursor_row
        if 0 <= idx < len(self._visible_entries):
            self.post_message(self.EntrySelected(self._visible_entries[idx]))

    @property
    def all_entries(self) -> list[LogEntry]:
        return self._all_entries

    @property
    def visible_entries(self) -> list[LogEntry]:
        return self._visible_entries
