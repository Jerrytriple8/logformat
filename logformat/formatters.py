"""Output formatters for log entries."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from logformat.colors import colorize, level_color, supports_color
from logformat.parser import LogEntry


def format_color(entries: list[LogEntry], show_ts: bool = True) -> str:
    """Format entries with ANSI colors for terminal output."""
    use_color = supports_color()
    lines = []
    for e in entries:
        parts = []

        if show_ts and e.timestamp:
            ts_str = f"[{e.timestamp}]"
            parts.append(colorize(ts_str, "dim") if use_color else ts_str)

        if e.level:
            lvl = e.level.upper().ljust(8)
            color = level_color(e.level)
            parts.append(colorize(lvl, color) if use_color else lvl)

        if e.source:
            src = f"({e.source})"
            parts.append(colorize(src, "cyan") if use_color else src)

        msg = e.message
        if use_color and e.level:
            color = level_color(e.level)
            msg = colorize(msg, color)

        parts.append(msg)

        # Show extra fields
        if e.extra:
            extras = " ".join(f"{k}={v}" for k, v in e.extra.items() if k not in ("host",))
            if extras:
                parts.append(colorize(extras, "dim") if use_color else extras)

        lines.append(" ".join(parts))

    return "\n".join(lines)


def format_table(entries: list[LogEntry]) -> str:
    """Format entries as an aligned table."""
    if not entries:
        return ""

    # Collect columns
    rows = []
    for e in entries:
        row = {
            "TIMESTAMP": e.timestamp or "-",
            "LEVEL": e.level or "-",
            "SOURCE": e.source or "-",
            "MESSAGE": e.message[:120],
        }
        rows.append(row)

    # Calculate column widths
    headers = ["TIMESTAMP", "LEVEL", "SOURCE", "MESSAGE"]
    widths = {h: len(h) for h in headers}
    for row in rows:
        for h in headers:
            widths[h] = max(widths[h], len(str(row[h])))

    # Build table
    sep = "+-" + "-+-".join("-" * widths[h] for h in headers) + "-+"
    header_row = "| " + " | ".join(h.ljust(widths[h]) for h in headers) + " |"

    lines = [sep, header_row, sep]
    for row in rows:
        cells = " | ".join(str(row[h]).ljust(widths[h]) for h in headers)
        lines.append(f"| {cells} |")
    lines.append(sep)

    return "\n".join(lines)


def format_json(entries: list[LogEntry], indent: int = 2) -> str:
    """Format entries as a JSON array."""
    data = [e.to_dict() for e in entries]
    return json.dumps(data, indent=indent, default=str)


def format_plain(entries: list[LogEntry]) -> str:
    """Format entries as plain text (no colors)."""
    lines = []
    for e in entries:
        parts = []
        if e.timestamp:
            parts.append(f"[{e.timestamp}]")
        if e.level:
            parts.append(e.level.upper().ljust(8))
        if e.source:
            parts.append(f"({e.source})")
        parts.append(e.message)
        lines.append(" ".join(parts))
    return "\n".join(lines)


def format_csv(entries: list[LogEntry]) -> str:
    """Format entries as CSV."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["timestamp", "level", "source", "message"])
    for e in entries:
        writer.writerow([
            e.timestamp or "",
            e.level or "",
            e.source or "",
            e.message,
        ])
    return output.getvalue()


FORMATTERS = {
    "color": format_color,
    "table": format_table,
    "json": format_json,
    "plain": format_plain,
    "csv": format_csv,
}
