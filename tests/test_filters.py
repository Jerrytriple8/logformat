"""Tests for logformat filters and formatters."""

import pytest
from logformat.parser import LogEntry
from logformat.filters import filter_by_level, filter_by_regex, compute_stats
from logformat.formatters import format_table, format_json, format_plain, format_csv


def _make_entries():
    return [
        LogEntry(timestamp="2024-01-15T10:00:00Z", level="ERROR", message="error 1", source="app", raw="error 1"),
        LogEntry(timestamp="2024-01-15T10:01:00Z", level="WARN", message="warn 1", source="app", raw="warn 1"),
        LogEntry(timestamp="2024-01-15T10:02:00Z", level="INFO", message="info 1", source="db", raw="info 1"),
        LogEntry(timestamp="2024-01-15T10:03:00Z", level="DEBUG", message="debug 1", source="db", raw="debug 1"),
        LogEntry(timestamp="2024-01-15T10:04:00Z", level="ERROR", message="error 2", source="app", raw="error 2"),
    ]


class TestFilterByLevel:
    def test_single_level(self):
        entries = _make_entries()
        result = filter_by_level(entries, ["ERROR"])
        assert len(result) == 2
        assert all(e.level == "ERROR" for e in result)

    def test_multiple_levels(self):
        entries = _make_entries()
        result = filter_by_level(entries, ["ERROR", "WARN"])
        assert len(result) == 3

    def test_case_insensitive(self):
        entries = _make_entries()
        result = filter_by_level(entries, ["error"])
        assert len(result) == 2


class TestFilterByRegex:
    def test_basic_match(self):
        entries = _make_entries()
        result = filter_by_regex(entries, "error")
        assert len(result) == 2

    def test_with_context(self):
        entries = _make_entries()
        result = filter_by_regex(entries, "info", context=1)
        # info is at index 2, context=1 means indices 1,2,3
        assert len(result) == 3

    def test_no_match(self):
        entries = _make_entries()
        result = filter_by_regex(entries, "nonexistent")
        assert len(result) == 0


class TestComputeStats:
    def test_stats(self):
        entries = _make_entries()
        stats = compute_stats(entries)
        assert stats["total"] == 5
        assert stats["level_counts"]["ERROR"] == 2
        assert stats["level_counts"]["INFO"] == 1
        assert stats["top_sources"]["app"] == 3
        assert stats["top_sources"]["db"] == 2


class TestFormatters:
    def test_table_format(self):
        entries = _make_entries()
        output = format_table(entries)
        assert "TIMESTAMP" in output
        assert "error 1" in output

    def test_json_format(self):
        entries = _make_entries()
        output = format_json(entries)
        import json
        data = json.loads(output)
        assert len(data) == 5
        assert data[0]["level"] == "ERROR"

    def test_plain_format(self):
        entries = _make_entries()
        output = format_plain(entries)
        assert "error 1" in output
        assert "\033" not in output  # No ANSI codes

    def test_csv_format(self):
        entries = _make_entries()
        output = format_csv(entries)
        assert "timestamp,level,source,message" in output
        lines = output.strip().split("\n")
        assert len(lines) == 6  # header + 5 entries
