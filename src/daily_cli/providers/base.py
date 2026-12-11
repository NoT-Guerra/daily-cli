"""Common types for providers."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass(frozen=True)
class Context:
    """What every provider gets besides its own options."""

    now: datetime

    @property
    def today(self) -> date:
        return self.now.date()


@dataclass
class Item:
    text: str
    detail: str = ""
    highlight: bool = False  # e.g. overdue task, event happening now


@dataclass
class Section:
    title: str
    items: list[Item] = field(default_factory=list)
    empty_message: str = "Nothing here."
    error: str | None = None


ProviderFn = Callable[[dict[str, Any], Context], Section]
REGISTRY: dict[str, ProviderFn] = {}


def register(name: str) -> Callable[[ProviderFn], ProviderFn]:
    def decorator(fn: ProviderFn) -> ProviderFn:
        if name in REGISTRY:
            raise ValueError(f"Provider '{name}' registered twice")
        REGISTRY[name] = fn
        return fn

    return decorator


def run_provider(name: str, options: dict[str, Any], ctx: Context) -> Section:
    """Run a provider, turning any exception into an error section.

    One broken provider (no network, malformed file...) must never prevent the
    rest of the briefing from showing.
    """
    fn = REGISTRY.get(name)
    if fn is None:
        return Section(title=name, error=f"Unknown provider '{name}'")
    try:
        return fn(options, ctx)
    except Exception as exc:  # noqa: BLE001 - deliberately broad, see docstring
        return Section(title=name.capitalize(), error=f"{type(exc).__name__}: {exc}")
