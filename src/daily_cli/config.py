"""Configuration loading (TOML)."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

DEFAULT_PATH = Path("~/.config/daily/config.toml").expanduser()


@dataclass
class Config:
    order: list[str]
    providers: dict[str, dict[str, Any]] = field(default_factory=dict)

    def enabled(self) -> list[tuple[str, dict[str, Any]]]:
        """Enabled providers in display order (unlisted ones go last)."""
        names = [n for n in self.order if n in self.providers]
        names += [n for n in self.providers if n not in names]
        return [(n, self.providers[n]) for n in names]


def parse_config(data: dict[str, Any]) -> Config:
    providers = data.get("providers", {})
    if not isinstance(providers, dict):
        raise ValueError("'providers' must be a table")
    order = data.get("order", list(providers))
    return Config(order=list(order), providers=providers)


def load_config(path: Path | None = None) -> Config:
    path = path or DEFAULT_PATH
    with open(path, "rb") as fh:
        return parse_config(tomllib.load(fh))


def example_config_text() -> str:
    return resources.files("daily_cli").joinpath("example_config.toml").read_text("utf-8")


def expand(path: str | Path) -> Path:
    return Path(path).expanduser()
