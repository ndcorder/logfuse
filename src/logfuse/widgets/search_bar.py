from __future__ import annotations

from textual.widgets import Input
from textual.message import Message


class SearchBar(Input):

    class SearchSubmitted(Message):
        def __init__(self, query: str) -> None:
            super().__init__()
            self.query = query

    def __init__(self, **kwargs) -> None:
        super().__init__(placeholder="Search...", **kwargs)
        self.display = False

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.post_message(self.SearchSubmitted(event.value))

    def toggle(self) -> None:
        self.display = not self.display
        if self.display:
            self.focus()
