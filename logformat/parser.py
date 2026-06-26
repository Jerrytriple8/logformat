"""Log format detection and parsing."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class LogEntry:
    """Parsed log entry with normalized fields."""
    timestamp: str | None = None
    level: str | None = None
    message: str = ""
    source: str | None = None
    raw: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = {"message": self.message, "raw": self.raw}
        if self.timestamp:
            d["timestamp"] = self.timestamp
        if self.level:
            d["level"] = self.level
        if self.source:
            d["source"] = self.source
        d.update(self.extra)
        return d


# Level keywords in text (case-insensitive)
_LEVEL_PATTERN = re.compile(
    r"\b(FATAL|CRITICAL|ERROR|WARN(?:ING)?|NOTICE|INFO|DEBUG|TRACE)\b",
    re.IGNORECASE,
)

# JSON log detection
_JSON_RE = re.compile(r"^\s*\{.*\}\s*$")

# Syslog RFC 3164: Jan  1 00:00:00 hostname tag[pid]: message
_SYSLOG_3164_RE = re.compile(
    r"^(?P<timestamp>\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"(?P<host>\S+)\s+(?P<tag>\S+?)(?:\[(?P<pid>\d+)\])?\s*:\s*(?P<msg>.*)$"
)

# Syslog RFC 5424: <pri>version timestamp hostname app procid msgid structured msg
_SYSLOG_5424_RE = re.compile(
    r"^<(?P<pri>\d+)>(?P<ver>\d+)\s+(?P<timestamp>\S+)\s+"
    r"(?P<host>\S+)\s+(?P<app>\S+)\s+(?P<proc>\S+)\s+(?P<msgid>\S+)\s+"
    r"(?P<structured>\S+)\s+(?P<msg>.*)$"
)

# Apache/Nginx combined log
_APACHE_RE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<request>[^"]+)"\s+(?P<status>\d{3})\s+(?P<size>\S+)'
    r'(?:\s+"(?P<referrer>[^"]+)"\s+"(?P<ua>[^"]+)")?'
)

# Common level field names in JSON
_LEVEL_FIELDS = ("level", "severity", "log_level", "lvl", "loglevel")

# Common timestamp field names in JSON
_TS_FIELDS = ("timestamp", "ts", "time", "@timestamp", "datetime", "date")

# Common message field names in JSON
_MSG_FIELDS = ("message", "msg", "text", "log", "body")

# Common source field names in JSON
_SRC_FIELDS = ("source", "logger", "name", "caller", "module", "service")


def detect_format(lines: list[str]) -> str:
    """Detect log format from the first few lines."""
    if not lines:
        return "empty"

    sample = [l for l in lines[:20] if l.strip()]
    if not sample:
        return "empty"

    json_count = sum(1 for l in sample if _JSON_RE.match(l))
    if json_count > len(sample) * 0.5:
        return "json"

    syslog3_count = sum(1 for l in sample if _SYSLOG_3164_RE.match(l))
    syslog5_count = sum(1 for l in sample if _SYSLOG_5424_RE.match(l))
    if syslog5_count > len(sample) * 0.3:
        return "syslog5424"
    if syslog3_count > len(sample) * 0.3:
        return "syslog3164"

    apache_count = sum(1 for l in sample if _APACHE_RE.match(l))
    if apache_count > len(sample) * 0.3:
        return "apache"

    return "text"


def _extract_level_from_json(data: dict) -> str | None:
    for f in _LEVEL_FIELDS:
        if f in data:
            val = str(data[f]).upper()
            # Normalize
            if val in ("ERR", "ERRO"):
                return "ERROR"
            if val in ("WRN", "WARNING"):
                return "WARN"
            return val
    return None


def _extract_ts_from_json(data: dict) -> str | None:
    for f in _TS_FIELDS:
        if f in data:
            return str(data[f])
    return None


def _extract_msg_from_json(data: dict) -> str:
    for f in _MSG_FIELDS:
        if f in data:
            return str(data[f])
    return json.dumps(data)


def _extract_src_from_json(data: dict) -> str | None:
    for f in _SRC_FIELDS:
        if f in data:
            return str(data[f])
    return None


def _detect_level_from_text(line: str) -> str | None:
    m = _LEVEL_PATTERN.search(line)
    return m.group(1).upper() if m else None


def _syslog_priority_to_level(pri: int) -> str:
    severity = pri % 8
    mapping = {
        0: "EMERGENCY", 1: "ALERT", 2: "CRITICAL", 3: "ERROR",
        4: "WARN", 5: "NOTICE", 6: "INFO", 7: "DEBUG",
    }
    return mapping.get(severity, "INFO")


def parse_line(line: str, fmt: str | None = None) -> LogEntry:
    """Parse a single log line into a LogEntry."""
    if not line.strip():
        return LogEntry(raw=line)

    if fmt is None:
        fmt = detect_format([line])

    if fmt == "json":
        return _parse_json_line(line)
    elif fmt == "syslog3164":
        return _parse_syslog3164(line)
    elif fmt == "syslog5424":
        return _parse_syslog5424(line)
    elif fmt == "apache":
        return _parse_apache(line)
    else:
        return _parse_text(line)


def _parse_json_line(line: str) -> LogEntry:
    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return _parse_text(line)

    if not isinstance(data, dict):
        return LogEntry(message=str(data), raw=line)

    level = _extract_level_from_json(data)
    ts = _extract_ts_from_json(data)
    msg = _extract_msg_from_json(data)
    src = _extract_src_from_json(data)

    # Collect extra fields (exclude known ones)
    known = set(_LEVEL_FIELDS + _TS_FIELDS + _MSG_FIELDS + _SRC_FIELDS)
    extra = {k: v for k, v in data.items() if k not in known}

    return LogEntry(
        timestamp=ts, level=level, message=msg,
        source=src, raw=line, extra=extra,
    )


def _parse_syslog3164(line: str) -> LogEntry:
    m = _SYSLOG_3164_RE.match(line)
    if not m:
        return _parse_text(line)

    ts = m.group("timestamp")
    host = m.group("host")
    tag = m.group("tag")
    pid = m.group("pid")
    msg = m.group("msg")

    source = tag
    if pid:
        source = f"{tag}[{pid}]"

    # Try to detect level from message content
    level = _detect_level_from_text(msg)

    return LogEntry(
        timestamp=ts, level=level, message=msg,
        source=source, raw=line, extra={"host": host},
    )


def _parse_syslog5424(line: str) -> LogEntry:
    m = _SYSLOG_5424_RE.match(line)
    if not m:
        return _parse_text(line)

    pri = int(m.group("pri"))
    ts = m.group("timestamp")
    host = m.group("host")
    app = m.group("app")
    msg = m.group("msg")
    level = _syslog_priority_to_level(pri)

    return LogEntry(
        timestamp=ts, level=level, message=msg,
        source=app, raw=line, extra={"host": host},
    )


def _parse_apache(line: str) -> LogEntry:
    m = _APACHE_RE.match(line)
    if not m:
        return _parse_text(line)

    ts = m.group("timestamp")
    request = m.group("request")
    status = int(m.group("status"))
    ip = m.group("ip")
    size = m.group("size")

    # Map HTTP status to log level
    if status >= 500:
        level = "ERROR"
    elif status >= 400:
        level = "WARN"
    else:
        level = "INFO"

    msg = f"{request} → {status} ({size}B)"

    return LogEntry(
        timestamp=ts, level=level, message=msg,
        source=ip, raw=line,
        extra={"status": status, "size": size},
    )


def _parse_text(line: str) -> LogEntry:
    level = _detect_level_from_text(line)
    return LogEntry(message=line.strip(), level=level, raw=line)


def parse_lines(lines: list[str], fmt: str | None = None) -> list[LogEntry]:
    """Parse multiple log lines."""
    if fmt is None:
        fmt = detect_format(lines)

    results = []
    for line in lines:
        entry = parse_line(line, fmt)
        if entry.message or entry.raw:
            results.append(entry)
    return results
