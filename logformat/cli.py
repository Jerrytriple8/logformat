"""CLI entry point for logformat."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from logformat import __version__
from logformat.formatters import FORMATTERS
from logformat.parser import LogEntry, detect_format, parse_lines
from logformat.filters import (
    filter_by_level,
    filter_by_regex,
    compute_stats,
    format_stats,
)


def read_input(source: str | None) -> list[str]:
    """Read lines from file or stdin."""
    if source and source != "-":
        with open(source, "r", errors="replace") as f:
            return f.readlines()
    # Read from stdin
    if sys.stdin.isatty():
        print("logformat: reading from stdin (Ctrl+D to end)...", file=sys.stderr)
    return sys.stdin.readlines()


def follow_file(path: str):
    """Generator that yields new lines as they appear (tail -f)."""
    import time
    try:
        with open(path, "r", errors="replace") as f:
            f.seek(0, 2)  # Seek to end
            while True:
                line = f.readline()
                if line:
                    yield line
                else:
                    time.sleep(0.2)
    except KeyboardInterrupt:
        return


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    p = argparse.ArgumentParser(
        prog="logformat",
        description="Fast CLI tool to parse, colorize, filter, and format log files.",
    )
    p.add_argument(
        "file", nargs="?", default=None,
        help="Log file to process (reads stdin if omitted or '-')",
    )
    p.add_argument(
        "--level", "-l",
        help="Filter by log level (comma-separated: ERROR,WARN)",
    )
    p.add_argument(
        "--grep", "-g",
        help="Regex pattern to filter messages",
    )
    p.add_argument(
        "--context", "-C", type=int, default=0,
        help="Context lines around grep matches",
    )
    p.add_argument(
        "--format", "-f", choices=list(FORMATTERS.keys()), default=None,
        help="Output format (default: color for TTY, plain otherwise)",
    )
    p.add_argument(
        "--stats", "-s", action="store_true",
        help="Show log statistics",
    )
    p.add_argument(
        "--follow", "-F", action="store_true",
        help="Follow file for new entries (tail -f mode)",
    )
    p.add_argument(
        "--detect", "-d", action="store_true",
        help="Detect log format and exit",
    )
    p.add_argument(
        "--max-lines", "-n", type=int, default=None,
        help="Maximum number of lines to process",
    )
    p.add_argument(
        "--version", "-v", action="version", version=f"logformat {__version__}",
    )
    return p


def main(argv: Sequence[str] | None = None) -> int:
    """Main CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    # Determine output format
    output_fmt = args.format
    if output_fmt is None:
        import os
        output_fmt = "color" if (hasattr(sys.stdout, "isatty") and sys.stdout.isatty()) else "plain"

    # Detect mode
    if args.detect:
        lines = read_input(args.file)
        fmt = detect_format(lines)
        print(f"Detected format: {fmt}")
        return 0

    # Follow mode
    if args.follow:
        if not args.file or args.file == "-":
            print("logformat: --follow requires a file path", file=sys.stderr)
            return 1
        fmt = None
        formatter = FORMATTERS[output_fmt]
        levels = args.level.upper().split(",") if args.level else None
        for line in follow_file(args.file):
            entry = parse_line(line, fmt)
            if levels and entry.level and entry.level.upper() not in levels:
                continue
            output = formatter([entry])
            if output:
                print(output, flush=True)
        return 0

    # Normal mode — read and process
    lines = read_input(args.file)

    if args.max_lines:
        lines = lines[: args.max_lines]

    entries = parse_lines(lines)

    # Apply filters
    if args.level:
        level_list = args.level.upper().split(",")
        entries = filter_by_level(entries, level_list)

    if args.grep:
        entries = filter_by_regex(entries, args.grep, context=args.context)

    # Stats mode
    if args.stats:
        stats = compute_stats(entries)
        print(format_stats(stats))
        return 0

    # Format and print
    formatter = FORMATTERS[output_fmt]
    output = formatter(entries)
    if output:
        print(output)

    return 0


# Needed for --follow mode
def parse_line(line: str, fmt=None):
    from logformat.parser import parse_line as _parse_line
    return _parse_line(line, fmt)


if __name__ == "__main__":
    sys.exit(main())
