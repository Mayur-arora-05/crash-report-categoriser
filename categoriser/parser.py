from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re

HEADER_RE = re.compile(r"^=== report(?:\s+(\S+))?\s*===\s*$")
ISO_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[Zz]|[+-]\d{2}:\d{2})$")
REQUIRED_FIELDS = ("time", "release", "device", "crashed")


@dataclass(frozen=True)
class Report:
    report_id: str
    timestamp: str
    release: str
    user_id: str | None
    device: str
    crashed: bool
    trace: list[str]
    raw_trace: str


@dataclass(frozen=True)
class InvalidReport:
    report_id: str
    reason: str


def _parse_timestamp(value: str) -> str | None:
    if not ISO_TS_RE.match(value):
        return None
    try:
        normalized = value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_block(report_id: str, lines: list[str]) -> Report | InvalidReport:
    if not report_id:
        return InvalidReport("<missing-id>", "missing report id")
    headers: dict[str, str] = {}
    i = 0

    # Tolerate stray blank lines right after the report header.
    while i < len(lines) and lines[i].strip() == "":
        i += 1

    while i < len(lines) and lines[i].strip() != "":
        line = lines[i]
        if ":" not in line:
            return InvalidReport(report_id, "malformed header line")
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if not key:
            return InvalidReport(report_id, "empty header key")
        if key in headers:
            return InvalidReport(report_id, f"duplicate header: {key}")
        headers[key] = value
        i += 1

    # Skip blank line(s) between headers and stack trace.
    while i < len(lines) and lines[i].strip() == "":
        i += 1

    # Some messy reports have blank lines inside the trace, so keep all remaining text lines.
    trace_lines = [line for line in lines[i:] if line.strip() != ""]
    if not trace_lines:
        return InvalidReport(report_id, "missing stack trace")

    for field in REQUIRED_FIELDS:
        if not headers.get(field):
            return InvalidReport(report_id, f"missing {field}")

    timestamp = _parse_timestamp(headers["time"])
    if timestamp is None:
        return InvalidReport(report_id, f"invalid time: {headers['time']!r}")

    crashed_raw = headers["crashed"].lower()
    if crashed_raw not in ("yes", "no"):
        return InvalidReport(report_id, f"invalid crashed value: {headers['crashed']!r}")

    release = headers["release"]
    user_id = headers.get("user") or None

    return Report(
        report_id=report_id,
        timestamp=timestamp,
        release=release,
        user_id=user_id,
        device=headers["device"],
        crashed=(crashed_raw == "yes"),
        trace=trace_lines,
        raw_trace="\n".join(trace_lines),
    )


def iter_reports(path: str | Path):
    """Stream Report and InvalidReport items from a weekly crash report file."""
    current_id: str | None = None
    current_lines: list[str] = []

    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for raw_line in f:
            line = raw_line.rstrip("\r\n")
            match = HEADER_RE.match(line)
            if match:
                if current_id is not None:
                    yield _parse_block(current_id, current_lines)
                current_id = match.group(1) or ""
                current_lines = []
            elif current_id is not None:
                current_lines.append(line)

    if current_id is not None:
        yield _parse_block(current_id, current_lines)
