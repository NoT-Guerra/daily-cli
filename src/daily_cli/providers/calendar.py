"""Upcoming events from local .ics files.

A small, dependency-free iCalendar reader. It supports what typical exports
from Google Calendar / Outlook / Thunderbird contain for simple personal use:
line unfolding, ``DTSTART``/``DTEND`` as date or date-time (UTC ``Z`` or
floating local time), ``SUMMARY``, ``LOCATION`` and simple ``RRULE`` with
``FREQ=DAILY|WEEKLY|MONTHLY|YEARLY`` plus optional ``COUNT``/``UNTIL``/``INTERVAL``.
Time zones given via ``TZID`` are treated as local time.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

from ..config import expand
from .base import Context, Item, Section, register


@dataclass(frozen=True)
class Event:
    start: datetime
    end: datetime | None
    summary: str
    location: str = ""
    all_day: bool = False


def unfold(lines: Iterable[str]) -> Iterator[str]:
    """Join RFC 5545 folded lines (continuation lines start with a space or tab)."""
    current = None
    for raw in lines:
        line = raw.rstrip("\r\n")
        if line[:1] in (" ", "\t") and current is not None:
            current += line[1:]
        else:
            if current is not None:
                yield current
            current = line
    if current is not None:
        yield current


def _unescape(value: str) -> str:
    return (
        value.replace("\\n", "\n")
        .replace("\\N", "\n")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
    )


def parse_dt(value: str, params: dict[str, str]) -> tuple[datetime, bool]:
    """Return (naive local datetime, is_all_day)."""
    if params.get("VALUE") == "DATE" or len(value) == 8:
        return datetime.combine(datetime.strptime(value, "%Y%m%d").date(), time()), True
    if value.endswith("Z"):
        utc = datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        return utc.astimezone().replace(tzinfo=None), False
    return datetime.strptime(value, "%Y%m%dT%H%M%S"), False


def parse_ics(text: str) -> list[tuple[Event, dict[str, str] | None]]:
    """Parse VEVENTs. Returns each base event with its RRULE (if any)."""
    events: list[tuple[Event, dict[str, str] | None]] = []
    props: dict[str, tuple[str, dict[str, str]]] | None = None
    for line in unfold(text.splitlines()):
        if line == "BEGIN:VEVENT":
            props = {}
            continue
        if line == "END:VEVENT" and props is not None:
            if "DTSTART" in props:
                start, all_day = parse_dt(*props["DTSTART"])
                end = parse_dt(*props["DTEND"])[0] if "DTEND" in props else None
                rrule = None
                if "RRULE" in props:
                    rrule = dict(p.split("=", 1) for p in props["RRULE"][0].split(";") if "=" in p)
                events.append(
                    (
                        Event(
                            start,
                            end,
                            _unescape(props.get("SUMMARY", ("(no title)", {}))[0]),
                            _unescape(props.get("LOCATION", ("", {}))[0]),
                            all_day,
                        ),
                        rrule,
                    )
                )
            props = None
            continue
        if props is None or ":" not in line:
            continue
        head, value = line.split(":", 1)
        name, *raw_params = head.split(";")
        params = dict(p.split("=", 1) for p in raw_params if "=" in p)
        props[name.upper()] = (value, params)
    return events


def _step(dt: datetime, freq: str, n: int) -> datetime:
    if freq == "DAILY":
        return dt + timedelta(days=n)
    if freq == "WEEKLY":
        return dt + timedelta(weeks=n)
    if freq == "MONTHLY":
        month = dt.month - 1 + n
        year, month = dt.year + month // 12, month % 12 + 1
        return dt.replace(year=year, month=month)  # ValueError on e.g. 31st: skipped by caller
    if freq == "YEARLY":
        return dt.replace(year=dt.year + n)
    raise ValueError(f"Unsupported RRULE FREQ={freq}")


def expand_occurrences(
    event: Event, rrule: dict[str, str] | None, window_start: datetime, window_end: datetime
) -> Iterator[Event]:
    """Yield occurrences of ``event`` that overlap [window_start, window_end)."""
    duration = (event.end - event.start) if event.end else timedelta(0)
    if not rrule:
        candidates: Iterable[datetime] = [event.start]
    else:
        freq = rrule.get("FREQ", "")
        interval = int(rrule.get("INTERVAL", 1))
        count = int(rrule["COUNT"]) if "COUNT" in rrule else None
        until = parse_dt(rrule["UNTIL"], {})[0] if "UNTIL" in rrule else None

        def gen() -> Iterator[datetime]:
            i = 0
            while count is None or i < count:
                try:
                    dt = _step(event.start, freq, i * interval)
                except ValueError:
                    i += 1
                    continue
                if (until and dt > until) or dt >= window_end:
                    return
                yield dt
                i += 1
                if i > 100_000:  # safety net for absurd rules
                    return

        candidates = gen()
    for start in candidates:
        end = start + duration
        if start < window_end and (end > window_start or start >= window_start):
            yield Event(start, event.end and end, event.summary, event.location, event.all_day)


def upcoming(paths: Iterable[Path], now: datetime, lookahead_days: int) -> list[Event]:
    day_start = datetime.combine(now.date(), time())
    window_end = day_start + timedelta(days=lookahead_days)
    found: list[Event] = []
    for path in paths:
        for event, rrule in parse_ics(Path(path).read_text(encoding="utf-8")):
            found.extend(expand_occurrences(event, rrule, day_start, window_end))
    return sorted(found, key=lambda e: (e.start, e.summary))


def _label(e: Event, today: date) -> str:
    delta = (e.start.date() - today).days
    day = "Today" if delta == 0 else "Tomorrow" if delta == 1 else e.start.strftime("%a %d")
    return f"{day}, all day" if e.all_day else f"{day} {e.start:%H:%M}"


@register("calendar")
def calendar(options: dict[str, Any], ctx: Context) -> Section:
    files = [expand(f) for f in options.get("files", [])]
    missing = [str(f) for f in files if not f.exists()]
    if missing:
        raise FileNotFoundError(", ".join(missing))
    events = upcoming(files, ctx.now, int(options.get("lookahead_days", 2)))
    items = [
        Item(
            f"{_label(e, ctx.today)}  {e.summary}",
            detail=e.location,
            highlight=(not e.all_day and e.end is not None and e.start <= ctx.now < e.end),
        )
        for e in events
    ]
    return Section("Calendar", items, empty_message="No events coming up.")
