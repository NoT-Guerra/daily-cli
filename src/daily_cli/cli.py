"""Command line interface."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import typer
from rich.console import Console

from .config import DEFAULT_PATH, example_config_text, load_config
from .providers import Context, run_provider
from .providers.tasks import TaskStore
from .render import render

app = typer.Typer(
    add_completion=False,
    invoke_without_command=True,
    help="Your day at a glance: weather, calendar, tasks and reminders.",
)
task_app = typer.Typer(help="Manage the local task list.")
app.add_typer(task_app, name="task")
console = Console()

ConfigOpt = typer.Option(None, "--config", "-c", help=f"Config file (default {DEFAULT_PATH}).")


def _tasks_store(config: Path | None) -> TaskStore:
    cfg = load_config(config) if (config or DEFAULT_PATH).exists() else None
    path = (cfg.providers.get("tasks", {}) if cfg else {}).get("file", "~/.config/daily/tasks.json")
    return TaskStore(path)


@app.callback()
def main(
    ctx: typer.Context,
    config: Path = ConfigOpt,
    only: list[str] = typer.Option(None, "--only", "-o", help="Show only these providers."),
) -> None:
    """Show the briefing (default command)."""
    if ctx.invoked_subcommand is not None:
        return
    path = config or DEFAULT_PATH
    if not path.exists():
        console.print(f"[yellow]No config at {path}. Run 'daily init' to create one.[/]")
        raise typer.Exit(1)
    cfg = load_config(path)
    context = Context(now=datetime.now())
    sections = [
        run_provider(name, opts, context)
        for name, opts in cfg.enabled()
        if not only or name in only
    ]
    render(sections, context.now, console)


@app.command()
def init(
    path: Path = typer.Option(DEFAULT_PATH, help="Where to write the config."),
    force: bool = typer.Option(False, help="Overwrite an existing file."),
) -> None:
    """Write an example config file."""
    if path.exists() and not force:
        console.print(f"[yellow]{path} already exists (use --force to overwrite).[/]")
        raise typer.Exit(1)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(example_config_text(), encoding="utf-8")
    console.print(f"Config written to [cyan]{path}[/]. Edit it, then run 'daily'.")


@task_app.command("add")
def task_add(
    text: str, due: str = typer.Option(None, help="Due date YYYY-MM-DD."), config: Path = ConfigOpt
) -> None:
    t = _tasks_store(config).add(text, date.fromisoformat(due) if due else None)
    console.print(f"Added task [bold]{t.id}[/]: {t.text}")


@task_app.command("done")
def task_done(task_id: int, config: Path = ConfigOpt) -> None:
    t = _tasks_store(config).set_done(task_id)
    console.print(f"[green]✓[/] {t.text}")


@task_app.command("rm")
def task_rm(task_id: int, config: Path = ConfigOpt) -> None:
    _tasks_store(config).remove(task_id)
    console.print(f"Removed task {task_id}")


@task_app.command("list")
def task_list(config: Path = ConfigOpt, all_: bool = typer.Option(False, "--all")) -> None:
    for t in _tasks_store(config).load():
        if t.done and not all_:
            continue
        console.print(
            f"{'✓' if t.done else '•'} [{t.id}] {t.text}"
            + (f" [dim](due {t.due})[/]" if t.due else "")
        )


if __name__ == "__main__":
    app()
