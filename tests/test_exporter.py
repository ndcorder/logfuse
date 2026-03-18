import csv
import json
from datetime import datetime, timezone

from logfuse.exporter import export_json, export_csv
from logfuse.models.log_entry import LogEntry


def _make_entry(message, level="INFO", ts=None, fields=None):
    return LogEntry(
        timestamp=ts or datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
        level=level,
        message=message,
        source_file="test.log",
        fields=fields or {},
        line_number=1,
    )


class TestExportJson:
    def test_export_entries(self, tmp_path):
        entries = [
            _make_entry("hello", fields={"service": "api"}),
            _make_entry("world", level="ERROR"),
        ]
        path = tmp_path / "export.json"
        count = export_json(entries, path)
        assert count == 2

        data = json.loads(path.read_text())
        assert len(data) == 2
        assert data[0]["message"] == "hello"
        assert data[0]["service"] == "api"
        assert data[1]["level"] == "ERROR"

    def test_export_empty(self, tmp_path):
        path = tmp_path / "empty.json"
        count = export_json([], path)
        assert count == 0
        data = json.loads(path.read_text())
        assert data == []


class TestExportCsv:
    def test_export_entries(self, tmp_path):
        entries = [
            _make_entry("hello", fields={"service": "api"}),
            _make_entry("world", fields={"host": "localhost"}),
        ]
        path = tmp_path / "export.csv"
        count = export_csv(entries, path)
        assert count == 2

        with open(path) as f:
            reader = csv.reader(f)
            rows = list(reader)
        # Header + 2 data rows
        assert len(rows) == 3
        headers = rows[0]
        assert "timestamp" in headers
        assert "service" in headers
        assert "host" in headers

    def test_export_different_field_sets(self, tmp_path):
        entries = [
            _make_entry("a", fields={"x": 1}),
            _make_entry("b", fields={"y": 2}),
        ]
        path = tmp_path / "export.csv"
        export_csv(entries, path)

        with open(path) as f:
            reader = csv.reader(f)
            rows = list(reader)
        headers = rows[0]
        assert "x" in headers
        assert "y" in headers

    def test_export_nested_dict_as_json(self, tmp_path):
        entries = [
            _make_entry("a", fields={"meta": {"key": "val"}}),
        ]
        path = tmp_path / "export.csv"
        export_csv(entries, path)

        with open(path) as f:
            reader = csv.reader(f)
            rows = list(reader)
        meta_idx = rows[0].index("meta")
        assert json.loads(rows[1][meta_idx]) == {"key": "val"}

    def test_export_empty(self, tmp_path):
        path = tmp_path / "empty.csv"
        count = export_csv([], path)
        assert count == 0
        with open(path) as f:
            reader = csv.reader(f)
            rows = list(reader)
        # Just headers
        assert len(rows) == 1
