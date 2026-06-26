# 🎨 logformat

Fast CLI tool to parse, colorize, filter, and format log files. Auto-detects JSON, syslog, Apache/Nginx, and custom log formats.

## Features

- **Auto-detect** JSON, syslog (RFC 3164/5424), Apache/Nginx combined log, and plain text formats
- **Colorized output** — log levels highlighted by severity (ERROR=red, WARN=yellow, INFO=green, DEBUG=dim)
- **Filter by level** — show only ERROR, WARN, INFO, DEBUG, etc.
- **Regex search** — grep-like filtering with context lines
- **Tail mode** — follow files in real-time with color
- **Format conversion** — convert between JSON ↔ table ↔ plain text
- **Statistics** — count events by level, time distribution

## Install

```bash
pip install logformat
```

Or from source:
```bash
git clone https://github.com/sickagents/logformat.git
cd logformat
pip install -e .
```

## Usage

```bash
# Colorize a JSON log file
logformat app.log

# Filter only errors and warnings
logformat app.log --level ERROR,WARN

# Search with context
logformat app.log --grep "timeout" --context 2

# Tail with live color
logformat app.log --follow

# Convert JSON logs to table format
logformat app.log --format table

# Show statistics
logformat app.log --stats

# Pipe from stdin
cat app.log | logformat --format json

# Read from stdin directly
logformat < /var/log/syslog
```

## Supported Formats

| Format | Example |
|--------|---------|
| JSON | `{"level":"error","msg":"connection refused","ts":"2024-01-15T10:30:00Z"}` |
| Syslog (RFC 3164) | `Jan 15 10:30:00 hostname sshd[1234]: Failed password` |
| Syslog (RFC 5424) | `<34>1 2024-01-15T10:30:00Z hostname app - - - Error occurred` |
| Apache/Nginx | `127.0.0.1 - - [15/Jan/2024:10:30:00 +0000] "GET /api" 500` |
| Plain text | Any line containing level keywords (error, warn, info, debug) |

## Level Detection

`logformat` auto-detects log levels from:
- JSON fields: `level`, `severity`, `log_level`, `lvl`
- Syslog priority codes
- Text patterns: `ERROR`, `WARN`, `INFO`, `DEBUG`, `FATAL`, `CRITICAL`

## Output Formats

- **color** (default) — ANSI-colored terminal output
- **table** — aligned columns with headers
- **json** — formatted JSON array
- **plain** — stripped of all formatting
- **csv** — CSV with headers

## Configuration

Create `~/.logformat.toml`:

```toml
[display]
timestamp_format = "%Y-%m-%d %H:%M:%S"
max_line_length = 200
show_timestamp = true

[colors]
error = "red"
warn = "yellow"
info = "green"
debug = "dim"
fatal = "red_bold"

[filter]
default_level = "DEBUG"  # Show all by default
```

## License

MIT
