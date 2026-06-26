"""Filters and statistics for log entries."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

from logformat.parser import LogEntry


def filter_by_level(entries: list[LogEntry], levels: list[str]) -> list[LogEntry]:
    """Filter entries by log level (case-insensitive)."""
    level_set = {l.upper() for l in levels}
    result = []
    for e in entries:
        if e.level and e.level.upper() in level_set:
            result.append(e)
        elif not e.level and "UNKNOWN" in level_set:
            result.append(e)
    return result


def filter_by_regex(entries: list[LogEntry], pattern: str, context: int = 0) -> list[LogEntry]:
    """Filter entries matching a regex pattern, with optional context lines."""
    regex = re.compile(pattern, re.IGNORECASE)
    matched_indices = set()

    # Find direct matches
    for i, e in enumerate(entries):
        if regex.search(e.raw) or regex.search(e.message):
            matched_indices.add(i)

    # Add context
    if context > 0:
        expanded = set()
        for idx in matched_indices:
            for j in range(max(0, idx - context), min(len(entries), idx + context + 1)):
                expanded.add(j)
        matched_indices = expanded

    return [entries[i] for i in sorted(matched_indices)]


def filter_by_time_range(
    entries: list[LogEntry],
    start: str | None = None,
    end: str | None = None,
) -> list[LogEntry]:
    """Filter entries by timestamp range (string comparison)."""
    result = []
    for e in entries:
        if not e.timestamp:
            continue
        ts = e.timestamp
        if start and ts < start:
            continue
        if end and ts > end:
            continue
        result.append(e)
    return result


def compute_stats(entries: list[LogEntry]) -> dict[str, Any]:
    """Compute statistics about log entries."""
    level_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    hour_counts: Counter[str] = Counter()

    for e in entries:
        level_counts[e.level or "UNKNOWN"] += 1
        if e.source:
            source_counts[e.source] += 1
        if e.timestamp:
            # Try to extract hour
            ts = e.timestamp
            for sep in ["T", " "]:
                if sep in ts:
                    time_part = ts.split(sep, 1)[1]
                    if ":" in time_part:
                        hour = time_part.split(":")[0]
                        hour_counts[hour] += 1
                        break

    total = len(entries)

    # Top sources
    top_sources = source_counts.most_common(10)

    return {
        "total": total,
        "level_counts": dict(level_counts.most_common()),
        "top_sources": dict(top_sources),
        "hour_distribution": dict(sorted(hour_counts.items())),
    }


def format_stats(stats: dict[str, Any]) -> str:
    """Format statistics as readable text."""
    lines = []
    lines.append(f"Total entries: {stats['total']}")
    lines.append("")

    lines.append("Level distribution:")
    max_level_len = max((len(k) for k in stats["level_counts"]), default=5)
    for level, count in stats["level_counts"].items():
        pct = (count / stats["total"] * 100) if stats["total"] > 0 else 0
        bar = "#" * int(pct / 2)
        lines.append(f"  {level.ljust(max_level_len)} {count:>6} ({pct:5.1f}%) {bar}")

    if stats["top_sources"]:
        lines.append("")
        lines.append("Top sources:")
        for src, count in stats["top_sources"].items():
            lines.append(f"  {src}: {count}")

    if stats["hour_distribution"]:
        lines.append("")
        lines.append("Hour distribution:")
        for hour, count in stats["hour_distribution"].items():
            bar = "#" * min(count, 50)
            lines.append(f"  {hour}:00  {count:>4} {bar}")

    return "\n".join(lines)
