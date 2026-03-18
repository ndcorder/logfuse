from __future__ import annotations

import asyncio
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical

from .models.filter_state import FilterState
from .tailer import LogTailer
from .correlator import correlate
from .widgets.log_table import LogTable
from .widgets.filter_bar import FilterBar
from .widgets.detail_panel import DetailPanel
from .widgets.status_bar import LogStatusBar
from .widgets.search_bar import SearchBar


class LogFuseApp(App):
    CSS = """
    FilterBar {
        dock: top;
        height: 3;
    }
    SearchBar {
        dock: top;
        height: 3;
    }
    LogTable {
        height: 1fr;
    }
    DetailPanel {
        dock: bottom;
        height: 12;
    }
    LogStatusBar {
        dock: bottom;
        height: 1;
        background: $surface;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("slash", "toggle_search", "Search", key_display="/"),
        Binding("f", "focus_filter", "Filter"),
        Binding("d", "toggle_detail", "Detail"),
        Binding("t", "correlate_trace", "Trace"),
        Binding("space", "toggle_tail", "Pause/Resume"),
        Binding("c", "clear_filters", "Clear"),
        Binding("escape", "close_panels", "Close"),
    ]

    def __init__(
        self,
        files: list[Path],
        initial_filter: str | None = None,
        follow: bool = True,
        initial_lines: int = 1000,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.log_files = files
        self.initial_filter = initial_filter
        self.follow = follow
        self.initial_lines = initial_lines
        self._filter_state = FilterState()
        self._is_tailing = follow
        self._tailer: LogTailer | None = None
        self._tail_task: asyncio.Task | None = None

    def compose(self) -> ComposeResult:
        yield FilterBar(id="filter-bar")
        yield SearchBar(id="search-bar")
        yield LogTable(id="log-table")
        yield DetailPanel(id="detail-panel")
        yield LogStatusBar(id="status-bar")

    async def on_mount(self) -> None:
        if self.initial_filter:
            self._filter_state = FilterState.parse_filter_string(self.initial_filter)
            table = self.query_one("#log-table", LogTable)
            table.apply_filter(self._filter_state)

        self._tailer = LogTailer(
            self.log_files,
            initial_lines=self.initial_lines,
            follow=self.follow,
        )
        self._tail_task = asyncio.create_task(self._run_tailer())

    async def _run_tailer(self) -> None:
        if self._tailer is None:
            return
        table = self.query_one("#log-table", LogTable)
        async for entry in self._tailer.tail():
            if self._is_tailing:
                table.add_entry(entry)
                self._update_status()

    def _update_status(self) -> None:
        table = self.query_one("#log-table", LogTable)
        status = self.query_one("#status-bar", LogStatusBar)
        status.update_stats(
            total=len(table.all_entries),
            filtered=len(table.visible_entries),
            file_count=len(self.log_files),
            active_filters=len(self._filter_state.filters),
            is_tailing=self._is_tailing,
        )

    def on_filter_bar_filter_changed(self, event: FilterBar.FilterChanged) -> None:
        self._filter_state = event.filter_state
        table = self.query_one("#log-table", LogTable)
        table.apply_filter(self._filter_state)
        self._update_status()

    def on_search_bar_search_submitted(self, event: SearchBar.SearchSubmitted) -> None:
        self._filter_state.search_query = event.query if event.query else None
        table = self.query_one("#log-table", LogTable)
        table.apply_filter(self._filter_state)
        self._update_status()

    def on_log_table_entry_selected(self, event: LogTable.EntrySelected) -> None:
        detail = self.query_one("#detail-panel", DetailPanel)
        detail.show_entry(event.entry)
        detail.display = True

    def action_toggle_search(self) -> None:
        search = self.query_one("#search-bar", SearchBar)
        search.toggle()

    def action_focus_filter(self) -> None:
        filter_bar = self.query_one("#filter-bar", FilterBar)
        filter_bar.focus()

    def action_toggle_detail(self) -> None:
        detail = self.query_one("#detail-panel", DetailPanel)
        detail.toggle()

    def action_correlate_trace(self) -> None:
        table = self.query_one("#log-table", LogTable)
        if not table.visible_entries:
            return
        cursor = table.cursor_row
        if 0 <= cursor < len(table.visible_entries):
            entry = table.visible_entries[cursor]
            trace_id = entry.fields.get("trace_id")
            if trace_id:
                correlated = correlate(table.all_entries, "trace_id", str(trace_id))
                table.set_entries(correlated)
                self._update_status()

    def action_toggle_tail(self) -> None:
        self._is_tailing = not self._is_tailing
        self._update_status()

    def action_clear_filters(self) -> None:
        self._filter_state = FilterState()
        filter_bar = self.query_one("#filter-bar", FilterBar)
        filter_bar.clear_filters()
        table = self.query_one("#log-table", LogTable)
        table.apply_filter(self._filter_state)
        self._update_status()

    def action_close_panels(self) -> None:
        detail = self.query_one("#detail-panel", DetailPanel)
        detail.display = False
        search = self.query_one("#search-bar", SearchBar)
        search.display = False

    async def on_unmount(self) -> None:
        if self._tailer:
            self._tailer.stop()
        if self._tail_task:
            self._tail_task.cancel()
