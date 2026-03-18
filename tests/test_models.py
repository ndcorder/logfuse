from datetime import datetime, timedelta, timezone

from logfuse.models.filter_state import FilterState, FilterCondition
from logfuse.models.log_entry import LogEntry


def _make_entry(level="INFO", message="test", fields=None, ts=None):
    return LogEntry(
        timestamp=ts or datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
        level=level,
        message=message,
        source_file="test.log",
        fields=fields or {},
    )


class TestParseFilterString:
    def test_single_equality(self):
        state = FilterState.parse_filter_string("level=ERROR")
        assert "level" in state.filters
        assert state.filters["level"].operator == "="
        assert state.filters["level"].value == "ERROR"

    def test_two_conditions(self):
        state = FilterState.parse_filter_string("level=ERROR service!=web")
        assert len(state.filters) == 2
        assert state.filters["level"].operator == "="
        assert state.filters["service"].operator == "!="
        assert state.filters["service"].value == "web"

    def test_regex_condition(self):
        state = FilterState.parse_filter_string("level~=ERR|WARN")
        assert state.filters["level"].operator == "~="
        assert state.filters["level"].value == "ERR|WARN"

    def test_time_filter(self):
        state = FilterState.parse_filter_string("time>-1h")
        assert state.time_start is not None
        # Should be approximately 1 hour ago
        now = datetime.now(timezone.utc)
        diff = now - state.time_start
        assert abs(diff.total_seconds() - 3600) < 5

    def test_empty_string(self):
        state = FilterState.parse_filter_string("")
        assert len(state.filters) == 0
        assert state.time_start is None


class TestFilterStateMatches:
    def test_equality_match(self):
        state = FilterState.parse_filter_string("level=ERROR")
        assert state.matches(_make_entry(level="ERROR"))
        assert not state.matches(_make_entry(level="INFO"))

    def test_not_equal_match(self):
        state = FilterState.parse_filter_string("level!=DEBUG")
        assert state.matches(_make_entry(level="ERROR"))
        assert not state.matches(_make_entry(level="DEBUG"))

    def test_regex_match(self):
        state = FilterState.parse_filter_string("level~=ERR|WARN")
        assert state.matches(_make_entry(level="ERROR"))
        assert state.matches(_make_entry(level="WARNING"))
        assert not state.matches(_make_entry(level="INFO"))

    def test_field_filter(self):
        state = FilterState.parse_filter_string("service=api")
        assert state.matches(_make_entry(fields={"service": "api"}))
        assert not state.matches(_make_entry(fields={"service": "web"}))
        assert not state.matches(_make_entry(fields={}))

    def test_empty_filter_matches_everything(self):
        state = FilterState.parse_filter_string("")
        assert state.matches(_make_entry())

    def test_search_query(self):
        state = FilterState()
        state.search_query = "error"
        assert state.matches(_make_entry(message="An error occurred"))
        assert not state.matches(_make_entry(message="All good"))

    def test_time_range_filter(self):
        now = datetime.now(timezone.utc)
        state = FilterState()
        state.time_start = now - timedelta(hours=1)

        recent = _make_entry(ts=now - timedelta(minutes=30))
        old = _make_entry(ts=now - timedelta(hours=2))
        assert state.matches(recent)
        assert not state.matches(old)
