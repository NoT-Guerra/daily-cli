from datetime import datetime

from rich.console import Console

from daily_cli.config import example_config_text, parse_config, tomllib
from daily_cli.providers.base import Context, run_provider
from daily_cli.providers.weather import build_url, weather
from daily_cli.render import render

FAKE = {
    "current": {"temperature_2m": 7.4, "weather_code": 3},
    "daily": {
        "time": ["2026-12-11", "2026-12-12", "2026-12-13"],
        "weather_code": [3, 63, 0],
        "temperature_2m_max": [9.1, 8.0, 10.2],
        "temperature_2m_min": [2.3, 4.0, 1.0],
        "precipitation_probability_max": [10, 80, 0],
    },
}


def test_weather_parsing_with_fake_fetch():
    seen = []

    def fake_fetch(url):
        seen.append(url)
        return FAKE

    section = weather(
        {"latitude": 44.14, "longitude": 12.24, "place": "Cesena"},
        Context(datetime(2026, 12, 11, 8)),
        fetch=fake_fetch,
    )
    assert "latitude=44.14" in seen[0]
    assert section.title == "Weather · Cesena"
    texts = [i.text for i in section.items]
    assert texts[0] == "Now: 7°C, Overcast"
    assert texts[1] == "Today: 2–9°C, Overcast"
    assert texts[2].startswith("Tomorrow: 4–8°C, Rain")
    assert section.items[2].highlight  # 80% rain


def test_build_url_has_no_api_key():
    assert "key" not in build_url(1, 2, 3).lower()


def test_broken_provider_becomes_error_section():
    section = run_provider("calendar", {"files": ["/nope.ics"]}, Context(datetime.now()))
    assert section.error and "FileNotFoundError" in section.error
    assert run_provider("nope", {}, Context(datetime.now())).error


def test_example_config_is_valid_and_ordered():
    cfg = parse_config(tomllib.loads(example_config_text()))
    assert [n for n, _ in cfg.enabled()] == ["weather", "calendar", "tasks", "reminders"]


def test_render_smoke():
    console = Console(record=True, width=80)
    sections = [
        run_provider(
            "reminders",
            {"items": [{"text": "Gym", "weekdays": ["fri"]}]},
            Context(datetime(2026, 12, 11, 8)),
        )
    ]
    render(sections, datetime(2026, 12, 11, 8), console)
    out = console.export_text()
    assert "Good morning" in out and "Gym" in out
