from __future__ import annotations

import json

from textual.widgets import RichLog

from ..models.log_entry import LogEntry


class DetailPanel(RichLog):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.display = False

    def show_entry(self, entry: LogEntry) -> None:
        self.clear()
        self.write(f"[bold]Timestamp:[/bold] {entry.timestamp}")
        self.write(f"[bold]Level:[/bold] {entry.level}")
        self.write(f"[bold]Message:[/bold] {entry.message}")
        self.write(f"[bold]Source:[/bold] {entry.source_file}:{entry.line_number}")
        self.write("")
        for key, value in entry.fields.items():
            if isinstance(value, dict):
                formatted = json.dumps(value, indent=2)
                self.write(f"[bold]{key}:[/bold]\n{formatted}")
            else:
                highlight = ""
                if "trace" in key.lower() or "request_id" in key.lower():
                    highlight = "[yellow]"
                    end = "[/yellow]"
                else:
                    highlight = ""
                    end = ""
                self.write(f"[bold]{key}:[/bold] {highlight}{value}{end}")

    def toggle(self) -> None:
        self.display = not self.display
