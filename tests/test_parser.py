"""Tests for logformat parser."""

import json
import pytest
from logformat.parser import LogEntry, detect_format, parse_line, parse_lines


class TestDetectFormat:
    def test_json_format(self):
        lines = [
            '{"level":"error","msg":"test"}',
            '{"level":"info","msg":"test2"}',
        ]
        assert detect_format(lines) == "json"

    def test_syslog3164_format(self):
        lines = [
            "Jan 15 10:30:00 myhost sshd[1234]: Failed password",
            "Jan 15 10:30:01 myhost sshd[1234]: Accepted publickey",
        ]
        assert detect_format(lines) == "syslog3164"

    def test_syslog5424_format(self):
        lines = [
            "<34>1 2024-01-15T10:30:00Z myhost myapp - - - Error occurred",
            "<34>1 2024-01-15T10:30:01Z myhost myapp - - - Info message",
        ]
        assert detect_format(lines) == "syslog5424"

    def test_apache_format(self):
        lines = [
            '127.0.0.1 - - [15/Jan/2024:10:30:00 +0000] "GET /api HTTP/1.1" 200 1234',
            '127.0.0.1 - - [15/Jan/2024:10:30:01 +0000] "POST /api HTTP/1.1" 500 567',
        ]
        assert detect_format(lines) == "apache"

    def test_plain_text(self):
        lines = ["just a normal log line", "another line here"]
        assert detect_format(lines) == "text"

    def test_empty(self):
        assert detect_format([]) == "empty"


class TestParseJsonLine:
    def test_standard_json(self):
        line = '{"level":"error","msg":"connection refused","ts":"2024-01-15T10:30:00Z"}'
        entry = parse_line(line)
        assert entry.level == "ERROR"
        assert entry.message == "connection refused"
        assert entry.timestamp == "2024-01-15T10:30:00Z"

    def test_json_with_severity_field(self):
        line = '{"severity":"warn","message":"low disk space"}'
        entry = parse_line(line)
        assert entry.level == "WARN"
        assert entry.message == "low disk space"

    def test_json_with_extra_fields(self):
        line = '{"level":"info","msg":"request","request_id":"abc-123","duration_ms":42}'
        entry = parse_line(line)
        assert entry.extra["request_id"] == "abc-123"
        assert entry.extra["duration_ms"] == 42

    def test_json_no_level(self):
        line = '{"message":"hello world"}'
        entry = parse_line(line)
        assert entry.level is None
        assert entry.message == "hello world"

    def test_invalid_json_falls_back_to_text(self):
        line = "not json at all ERROR something"
        entry = parse_line(line, fmt="json")
        assert entry.level == "ERROR"


class TestParseSyslog3164:
    def test_standard_syslog(self):
        line = "Jan 15 10:30:00 myhost sshd[1234]: Failed password for user root"
        entry = parse_line(line, fmt="syslog3164")
        assert entry.timestamp == "Jan 15 10:30:00"
        assert entry.source == "sshd[1234]"
        assert "Failed password" in entry.message

    def test_syslog_with_level_in_message(self):
        line = "Jan 15 10:30:00 myhost app[5678]: ERROR: database connection lost"
        entry = parse_line(line, fmt="syslog3164")
        assert entry.level == "ERROR"


class TestParseApache:
    def test_combined_log(self):
        line = '192.168.1.1 - frank [15/Jan/2024:10:30:00 +0000] "GET /api/users HTTP/1.1" 200 2326'
        entry = parse_line(line, fmt="apache")
        assert entry.level == "INFO"
        assert entry.source == "192.168.1.1"
        assert entry.extra["status"] == 200

    def test_server_error(self):
        line = '10.0.0.1 - - [15/Jan/2024:10:30:00 +0000] "POST /submit HTTP/1.1" 500 123'
        entry = parse_line(line, fmt="apache")
        assert entry.level == "ERROR"

    def test_client_error(self):
        line = '10.0.0.1 - - [15/Jan/2024:10:30:00 +0000] "GET /missing HTTP/1.1" 404 50'
        entry = parse_line(line, fmt="apache")
        assert entry.level == "WARN"


class TestParseText:
    def test_error_in_text(self):
        entry = parse_line("ERROR: something broke", fmt="text")
        assert entry.level == "ERROR"

    def test_no_level(self):
        entry = parse_line("just a plain message", fmt="text")
        assert entry.level is None

    def test_mixed_case(self):
        entry = parse_line("[Warning] disk space low", fmt="text")
        assert entry.level == "WARNING"


class TestParseLines:
    def test_batch_parse(self):
        lines = [
            '{"level":"error","msg":"fail 1"}',
            '{"level":"info","msg":"ok 1"}',
            '{"level":"error","msg":"fail 2"}',
        ]
        entries = parse_lines(lines)
        assert len(entries) == 3
        assert entries[0].level == "ERROR"
        assert entries[1].level == "INFO"


class TestLogEntry:
    def test_to_dict(self):
        entry = LogEntry(
            timestamp="2024-01-15T10:30:00Z",
            level="ERROR",
            message="test",
            source="app",
            raw="original line",
            extra={"request_id": "abc"},
        )
        d = entry.to_dict()
        assert d["timestamp"] == "2024-01-15T10:30:00Z"
        assert d["level"] == "ERROR"
        assert d["message"] == "test"
        assert d["request_id"] == "abc"
