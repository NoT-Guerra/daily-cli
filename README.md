# daily-cli

[![CI](https://github.com/NoT-Guerra/daily-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/NoT-Guerra/daily-cli/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

`daily` is a terminal morning briefing: one command shows the weather, today's and
tomorrow's events from your calendar, open tasks and reminders.

The interesting part is the architecture: every block of the briefing is a **provider**
(a plain function registered with a decorator) that is switched on and configured from a
**TOML file**. A provider that fails (no network, missing file) shows a warning in its own
panel and never breaks the others.

## Example

```
$ daily
Good morning! It's Friday 11 December 2026, 08:05.

╭─ Weather · Cesena ─────────────────────────────────────────────────╮
│ Now: 7°C, Overcast                                                 │
│ Today: 2–9°C, Overcast  rain 10%                                   │
│ Tomorrow: 4–8°C, Rain  rain 80%                                    │
│ Sun 13: 1–10°C, Clear sky  rain 0%                                 │
╰────────────────────────────────────────────────────────────────────╯
╭─ Calendar ─────────────────────────────────────────────────────────╮
│ Today 09:00  Stand-up meeting  Room 2, building A                  │
│ Tomorrow, all day  Race weekend: qualifying                        │
╰────────────────────────────────────────────────────────────────────╯
╭─ Tasks ────────────────────────────────────────────────────────────╮
│ • [1] Finish portfolio website  overdue by 1d                      │
│ • [2] Push daily-cli to GitHub                                     │
╰────────────────────────────────────────────────────────────────────╯
╭─ Reminders ────────────────────────────────────────────────────────╮
│ Gym                                                                │
│ Car insurance renewal  in 9d                                       │
╰────────────────────────────────────────────────────────────────────╯
```

Items that need attention (overdue tasks, events happening now, rain ≥ 60%) are shown in
bold red.

## Quick start

```bash
pip install git+https://github.com/NoT-Guerra/daily-cli
daily init            # writes ~/.config/daily/config.toml
daily                 # show the briefing
```

Manage tasks:

```bash
daily task add "Send CV to the team" --due 2026-12-15
daily task list
daily task done 1
daily task rm 1
```

Other options: `daily --only weather --only tasks`, `daily --config path/to/config.toml`.

## Providers

| Provider | Source | Notes |
|---|---|---|
| `weather` | [Open-Meteo](https://open-meteo.com/) | Free, no API key. Current conditions + N-day forecast, WMO codes decoded |
| `calendar` | Local `.ics` files | Built-in parser: folded lines, all-day and UTC/local times, simple `RRULE` (daily/weekly/monthly/yearly with `COUNT`, `UNTIL`, `INTERVAL`) |
| `tasks` | Local JSON file | Atomic writes, due dates, overdue highlighting |
| `reminders` | The config itself | Monthly (`day_of_month`), weekly (`weekdays`) or one-off (`date` + `warn_days`) |

### Configuration

```toml
order = ["weather", "calendar", "tasks", "reminders"]

[providers.weather]
latitude = 44.14
longitude = 12.24
place = "Cesena"
days = 3

[providers.calendar]
files = ["~/.config/daily/calendar.ics"]
lookahead_days = 2

[providers.tasks]
file = "~/.config/daily/tasks.json"

[providers.reminders]
items = [
  { text = "Pay rent", day_of_month = 1 },
  { text = "Gym", weekdays = ["mon", "wed", "fri"] },
  { text = "Car insurance renewal", date = "2027-03-15", warn_days = 14 },
]
```

Remove a `[providers.x]` table to disable that provider.

### Writing a new provider

```python
# src/daily_cli/providers/quote.py
from .base import Context, Item, Section, register


@register("quote")
def quote(options: dict, ctx: Context) -> Section:
    return Section("Quote of the day", [Item(options.get("text", "Keep pushing."))])
```

Import the module in `providers/__init__.py` and add `[providers.quote]` to the config.

## Project structure

```
src/daily_cli/
├── cli.py              # Typer app: briefing, init, task add/done/rm/list
├── config.py           # TOML loading, provider order
├── render.py           # Rich panels
└── providers/
    ├── base.py         # Section/Item types, registry, error isolation
    ├── weather.py      # Open-Meteo client (urllib, no extra deps)
    ├── calendar.py     # minimal iCalendar parser + recurrence expansion
    ├── tasks.py        # JSON task store
    └── reminders.py
tests/                  # pytest, network calls are faked
```

## Development

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

## License

[MIT](LICENSE)
