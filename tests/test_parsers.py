from datetime import datetime, timezone

from logfuse.parsers.json_parser import JsonParser
from logfuse.parsers.logfmt_parser import LogfmtParser
from logfuse.parsers.clf_parser import ClfParser
from logfuse.parsers.auto_detect import detect_format


class TestJsonParser:
    def setup_method(self):
        self.parser = JsonParser()

    def test_parse_valid_json(self):
        line = '{"timestamp": "2024-01-15T10:00:00+00:00", "level": "INFO", "message": "hello", "service": "api"}'
        entry = self.parser.parse(line, "test.log", 1)
        assert entry.level == "INFO"
        assert entry.message == "hello"
        assert entry.fields["service"] == "api"
        assert entry.timestamp is not None
        assert entry.source_file == "test.log"
        assert entry.line_number == 1

    def test_parse_alternate_field_names(self):
        line = '{"ts": 1705312800, "lvl": "error", "msg": "fail"}'
        entry = self.parser.parse(line, "test.log", 2)
        assert entry.level == "ERROR"
        assert entry.message == "fail"
        assert entry.timestamp is not None

    def test_parse_malformed_json(self):
        line = "this is not json"
        entry = self.parser.parse(line, "test.log", 3)
        assert entry.message == line
        assert entry.level is None
        assert entry.timestamp is None

    def test_parse_nested_objects(self):
        line = '{"level": "INFO", "message": "test", "metadata": {"user": "bob", "count": 5}}'
        entry = self.parser.parse(line, "test.log", 4)
        assert entry.fields["metadata"] == {"user": "bob", "count": 5}

    def test_extra_fields_in_fields_dict(self):
        line = '{"level": "DEBUG", "message": "hi", "request_id": "abc", "duration_ms": 42}'
        entry = self.parser.parse(line, "test.log", 5)
        assert entry.fields["request_id"] == "abc"
        assert entry.fields["duration_ms"] == 42
        assert "level" not in entry.fields
        assert "message" not in entry.fields


class TestLogfmtParser:
    def setup_method(self):
        self.parser = LogfmtParser()

    def test_parse_basic(self):
        line = 'level=INFO msg="hello world" service=api trace_id=abc123'
        entry = self.parser.parse(line, "app.log", 1)
        assert entry.level == "INFO"
        assert entry.message == "hello world"
        assert entry.fields["service"] == "api"
        assert entry.fields["trace_id"] == "abc123"

    def test_quoted_values_with_spaces(self):
        line = 'level=ERROR msg="something went wrong here" component=db'
        entry = self.parser.parse(line, "app.log", 2)
        assert entry.message == "something went wrong here"
        assert entry.level == "ERROR"

    def test_missing_fields(self):
        line = 'key1=val1 key2=val2'
        entry = self.parser.parse(line, "app.log", 3)
        assert entry.level is None
        assert entry.message == ""
        assert entry.fields["key1"] == "val1"


class TestClfParser:
    def setup_method(self):
        self.parser = ClfParser()

    def test_parse_standard_line(self):
        line = '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.1" 200 2326'
        entry = self.parser.parse(line, "access.log", 1)
        assert entry.fields["host"] == "127.0.0.1"
        assert entry.fields["authuser"] == "frank"
        assert entry.fields["method"] == "GET"
        assert entry.fields["path"] == "/apache_pb.gif"
        assert entry.fields["status"] == 200
        assert entry.timestamp is not None
        assert entry.message == "GET /apache_pb.gif HTTP/1.1"

    def test_500_status_is_error(self):
        line = '10.0.0.1 - - [10/Oct/2000:13:55:36 -0700] "POST /api HTTP/1.1" 500 0'
        entry = self.parser.parse(line, "access.log", 2)
        assert entry.level == "ERROR"

    def test_200_status_is_info(self):
        line = '10.0.0.1 - - [10/Oct/2000:13:55:36 -0700] "GET / HTTP/1.1" 200 1234'
        entry = self.parser.parse(line, "access.log", 3)
        assert entry.level == "INFO"


class TestAutoDetect:
    def test_json_detected(self):
        assert detect_format('{"level": "INFO", "message": "test"}') == "json"

    def test_logfmt_detected(self):
        assert detect_format('level=INFO msg="hello world" service=api') == "logfmt"

    def test_clf_detected(self):
        assert detect_format(
            '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /page HTTP/1.1" 200 2326'
        ) == "clf"

    def test_plain_text_detected(self):
        assert detect_format("just some plain text") == "plain"

    def test_empty_line(self):
        assert detect_format("") == "plain"
