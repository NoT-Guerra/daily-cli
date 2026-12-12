"""Static reminders from the config: monthly, weekly or one-off with advance warning."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .base import Context, Item, Section, register

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def due_reminders(items: list[dict[str, Any]], today: date) -> list[Item]:
    out = []
    for r in items:
        text = r["text"]
        if "weekdays" in r:
            days = {WEEKDAYS.index(d.lower()[:3]) for d in r["weekdays"]}
            if today.weekday() in days:
                out.append(Item(text))
        elif "day_of_month" in r:
            if today.day == int(r["day_of_month"]):
                out.append(Item(text, highlight=True))
        elif "date" in r:
            when = date.fromisoformat(str(r["date"]))
            warn = timedelta(days=int(r.get("warn_days", 0)))
            if today <= when <= today + warn:
                left = (when - today).days
                out.append(
                    Item(text, detail="today" if left == 0 else f"in {left}d", highlight=left <= 1)
                )
        else:
            raise ValueError(f"Reminder '{text}' needs weekdays, day_of_month or date")
    return out


@register("reminders")
def reminders(options: dict[str, Any], ctx: Context) -> Section:
    return Section(
        "Reminders",
        due_reminders(options.get("items", []), ctx.today),
        empty_message="No reminders today.",
    )
