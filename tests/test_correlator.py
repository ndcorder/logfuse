from datetime import datetime, timezone

from logfuse.correlator import correlate, find_correlation_fields
from logfuse.models.log_entry import LogEntry


def _make_entry(message, trace_id=None, request_id=None, ts=None, source="test.log"):
    fields = {}
    if trace_id is not None:
        fields["trace_id"] = trace_id
    if request_id is not None:
        fields["request_id"] = request_id
    return LogEntry(
        timestamp=ts,
        level="INFO",
        message=message,
        source_file=source,
        fields=fields,
    )


class TestCorrelate:
    def test_correlate_by_trace_id(self):
        entries = [
            _make_entry("a", trace_id="t1", ts=datetime(2024, 1, 1, 10, 0, 0, tzinfo=timezone.utc)),
            _make_entry("b", trace_id="t2", ts=datetime(2024, 1, 1, 10, 0, 1, tzinfo=timezone.utc)),
            _make_entry("c", trace_id="t1", ts=datetime(2024, 1, 1, 10, 0, 2, tzinfo=timezone.utc)),
            _make_entry("d", trace_id="t3", ts=datetime(2024, 1, 1, 10, 0, 3, tzinfo=timezone.utc)),
        ]
        result = correlate(entries, "trace_id", "t1")
        assert len(result) == 2
        assert result[0].message == "a"
        assert result[1].message == "c"

    def test_correlate_nonexistent_value(self):
        entries = [
            _make_entry("a", trace_id="t1"),
            _make_entry("b", trace_id="t2"),
        ]
        result = correlate(entries, "trace_id", "not_found")
        assert result == []

    def test_correlate_sorted_by_timestamp(self):
        entries = [
            _make_entry("later", trace_id="t1", ts=datetime(2024, 1, 1, 12, 0, tzinfo=timezone.utc)),
            _make_entry("earlier", trace_id="t1", ts=datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc)),
        ]
        result = correlate(entries, "trace_id", "t1")
        assert result[0].message == "earlier"
        assert result[1].message == "later"

    def test_correlate_across_sources(self):
        entries = [
            _make_entry("from_a", trace_id="t1", source="a.log", ts=datetime(2024, 1, 1, 10, 0, tzinfo=timezone.utc)),
            _make_entry("from_b", trace_id="t1", source="b.log", ts=datetime(2024, 1, 1, 10, 1, tzinfo=timezone.utc)),
        ]
        result = correlate(entries, "trace_id", "t1")
        assert len(result) == 2


class TestFindCorrelationFields:
    def test_finds_trace_and_request_fields(self):
        entries = [
            _make_entry("a", trace_id="t1", request_id="r1"),
            _make_entry("b"),
        ]
        fields = find_correlation_fields(entries)
        assert "trace_id" in fields
        assert "request_id" in fields

    def test_no_correlation_fields(self):
        entries = [
            LogEntry(
                timestamp=None,
                level="INFO",
                message="test",
                source_file="test.log",
                fields={"service": "api", "host": "localhost"},
            )
        ]
        fields = find_correlation_fields(entries)
        assert fields == []
