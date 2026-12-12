"""A tiny JSON-backed task list."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Any

from ..config import expand
from .base import Context, Item, Section, register


@dataclass
class Task:
    id: int
    text: str
    due: str | None = None  # ISO date
    done: bool = False

    @property
    def due_date(self) -> date | None:
        return date.fromisoformat(self.due) if self.due else None


class TaskStore:
    def __init__(self, path: str | Path) -> None:
        self.path = expand(path)

    def load(self) -> list[Task]:
        if not self.path.exists():
            return []
        return [Task(**t) for t in json.loads(self.path.read_text(encoding="utf-8"))]

    def save(self, tasks: list[Task]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(t) for t in tasks], indent=2), encoding="utf-8")
        tmp.replace(self.path)  # atomic on POSIX: never leaves a half-written file

    def add(self, text: str, due: date | None = None) -> Task:
        tasks = self.load()
        task = Task(
            id=max((t.id for t in tasks), default=0) + 1,
            text=text,
            due=due.isoformat() if due else None,
        )
        self.save([*tasks, task])
        return task

    def set_done(self, task_id: int, done: bool = True) -> Task:
        tasks = self.load()
        for t in tasks:
            if t.id == task_id:
                t.done = done
                self.save(tasks)
                return t
        raise KeyError(f"No task with id {task_id}")

    def remove(self, task_id: int) -> None:
        tasks = self.load()
        kept = [t for t in tasks if t.id != task_id]
        if len(kept) == len(tasks):
            raise KeyError(f"No task with id {task_id}")
        self.save(kept)


def sort_key(t: Task) -> tuple:
    # Open tasks first, then by due date (no due date last), then by id
    return (t.done, t.due_date or date.max, t.id)


@register("tasks")
def tasks(options: dict[str, Any], ctx: Context) -> Section:
    store = TaskStore(options.get("file", "~/.config/daily/tasks.json"))
    show_done = bool(options.get("show_done", False))
    items = []
    for t in sorted(store.load(), key=sort_key):
        if t.done and not show_done:
            continue
        detail = ""
        overdue = False
        if t.due_date:
            delta = (t.due_date - ctx.today).days
            overdue = delta < 0 and not t.done
            detail = (
                f"overdue by {-delta}d"
                if overdue
                else "due today"
                if delta == 0
                else f"due in {delta}d"
            )
        mark = "✓" if t.done else "•"
        items.append(Item(f"{mark} [{t.id}] {t.text}", detail=detail, highlight=overdue))
    return Section("Tasks", items, empty_message="No open tasks. 🎉")
