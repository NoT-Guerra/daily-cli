"""Render sections with Rich."""

from __future__ import annotations

from datetime import datetime

from rich.console import Console, Group, RenderableType
from rich.panel import Panel
from rich.text import Text

from .providers.base import Section


def greeting(now: datetime) -> str:
    if now.hour < 12:
        return "Good morning"
    if now.hour < 18:
        return "Good afternoon"
    return "Good evening"


def section_panel(section: Section) -> Panel:
    body: RenderableType
    if section.error:
        body = Text(f"⚠ {section.error}", style="yellow")
    elif not section.items:
        body = Text(section.empty_message, style="dim")
    else:
        lines = []
        for item in section.items:
            line = Text(item.text, style="bold red" if item.highlight else "")
            if item.detail:
                line.append(f"  {item.detail}", style="dim")
            lines.append(line)
        body = Group(*lines)
    return Panel(body, title=section.title, title_align="left", border_style="cyan")


def render(sections: list[Section], now: datetime, console: Console | None = None) -> None:
    console = console or Console()
    console.print(f"[bold]{greeting(now)}![/] It's {now:%A %d %B %Y, %H:%M}.\n")
    for s in sections:
        console.print(section_panel(s))
