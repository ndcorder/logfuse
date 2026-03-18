from __future__ import annotations

from textual.widgets import Input
from textual.message import Message

from ..models.filter_state import FilterState


class FilterBar(Input):

    class FilterChanged(Message):
        def __init__(self, filter_state: FilterState) -> None:
            super().__init__()
            self.filter_state = filter_state

    def __init__(self, **kwargs) -> None:
        super().__init__(placeholder="Filter: level=ERROR service=api", **kwargs)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        filter_state = FilterState.parse_filter_string(event.value)
        self.post_message(self.FilterChanged(filter_state))

    def clear_filters(self) -> None:
        self.value = ""
        self.post_message(self.FilterChanged(FilterState()))
