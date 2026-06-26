"""ANSI color utilities for terminal output."""

from __future__ import annotations

# ANSI escape codes
_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"

_COLORS = {
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",
    "bright_red": "\033[91m",
    "bright_green": "\033[92m",
    "bright_yellow": "\033[93m",
    "bright_blue": "\033[94m",
    "bright_magenta": "\033[95m",
    "bright_cyan": "\033[96m",
    "dim": "\033[2m",
    "red_bold": "\033[1;31m",
    "yellow_bold": "\033[1;33m",
    "green_bold": "\033[1;32m",
}

# Default level → color mapping
LEVEL_COLORS = {
    "FATAL": "red_bold",
    "CRITICAL": "red_bold",
    "ERROR": "red",
    "WARN": "yellow",
    "WARNING": "yellow",
    "NOTICE": "bright_cyan",
    "INFO": "green",
    "DEBUG": "dim",
    "TRACE": "dim",
}


def colorize(text: str, color_name: str) -> str:
    """Wrap text in ANSI color codes."""
    code = _COLORS.get(color_name, "")
    if not code:
        return text
    return f"{code}{text}{_RESET}"


def level_color(level: str | None) -> str:
    """Get color name for a log level."""
    if not level:
        return "white"
    return LEVEL_COLORS.get(level.upper(), "white")


def supports_color() -> bool:
    """Check if terminal supports ANSI colors."""
    import os
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return hasattr(__import__("sys").stdout, "isatty") and __import__("sys").stdout.isatty()
