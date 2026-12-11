from datetime import datetime
from pathlib import Path

from daily_cli.providers.base import Context
from daily_cli.providers.calendar import calendar, parse_ics, unfold, upcoming

ICS = Path(__file__).parent / "fixtures" / "sample.ics"


def test_unfold_joins_continuation_lines():
    assert list(unfold(["SUMMARY:ab", " cd", "X:1"])) == ["SUMMARY:abcd", "X:1"]


def test_parse_basic_fields():
    events = parse_ics(ICS.read_text())
    assert len(events) == 4
    standup, rrule = events[0]
    assert standup.summary == "Stand-up meeting"
    assert standup.location == "Room 2, building A"
    assert rrule is None
    assert events[1][0].all_day
    assert events[2][0].summary.endswith("physical lines")
    assert events[2][1] == {"FREQ": "WEEKLY", "COUNT": "10"}


def test_upcoming_window_and_recurrence():
    now = datetime(2026, 12, 15, 8, 0)  # Tuesday: weekly gym is on Tuesdays
    events = upcoming([ICS], now, lookahead_days=2)
    assert [e.summary[:3] for e in events] == ["Gym"]
    assert events[0].start == datetime(2026, 12, 15, 18, 30)


def test_recurrence_respects_count():
    # COUNT=10 weekly from 1 Dec ends on 2 Feb 2027
    assert upcoming([ICS], datetime(2027, 2, 2, 8), 1)
    assert not upcoming([ICS], datetime(2027, 2, 9, 8), 1)


def test_provider_highlights_current_event():
    section = calendar({"files": [str(ICS)], "lookahead_days": 2},
                       Context(datetime(2026, 12, 11, 9, 30)))
    texts = [i.text for i in section.items]
    assert texts[0] == "Today 09:00  Stand-up meeting"
    assert section.items[0].highlight
    assert "Tomorrow, all day  Race weekend: qualifying" in texts
