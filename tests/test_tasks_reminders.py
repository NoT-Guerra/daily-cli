from datetime import date, datetime

import pytest

from daily_cli.providers.base import Context
from daily_cli.providers.reminders import due_reminders
from daily_cli.providers.tasks import TaskStore, tasks


def test_task_store_roundtrip(tmp_path):
    store = TaskStore(tmp_path / "t.json")
    a = store.add("Write README")
    b = store.add("Send CV", due=date(2026, 12, 10))
    assert (a.id, b.id) == (1, 2)
    store.set_done(1)
    assert [t.done for t in store.load()] == [True, False]
    store.remove(1)
    assert [t.id for t in store.load()] == [2]
    assert store.add("next").id == 3
    with pytest.raises(KeyError):
        store.set_done(99)


def test_tasks_section_orders_and_flags_overdue(tmp_path):
    store = TaskStore(tmp_path / "t.json")
    store.add("No due date")
    store.add("Overdue", due=date(2026, 12, 9))
    store.add("Due today", due=date(2026, 12, 11))
    store.set_done(store.add("Done").id)
    section = tasks({"file": str(tmp_path / "t.json")}, Context(datetime(2026, 12, 11, 8)))
    assert [i.text.split("] ")[1] for i in section.items] == ["Overdue", "Due today", "No due date"]
    assert section.items[0].highlight and section.items[0].detail == "overdue by 2d"


def test_reminders():
    items = [
        {"text": "Rent", "day_of_month": 1},
        {"text": "Gym", "weekdays": ["mon", "wed"]},
        {"text": "Insurance", "date": "2026-12-20", "warn_days": 10},
    ]
    monday_first = date(2027, 2, 1)
    assert [i.text for i in due_reminders(items, monday_first)] == ["Rent", "Gym"]
    friday = date(2026, 12, 11)
    (insurance,) = due_reminders(items, friday)
    assert insurance.detail == "in 9d"
    assert due_reminders(items, date(2026, 12, 22)) == []  # Tuesday, after the date


def test_reminder_without_schedule_is_an_error():
    with pytest.raises(ValueError):
        due_reminders([{"text": "??"}], date.today())
