"""Provider registry.

A provider is a function ``(options, context) -> Section``. Adding a new one is
just a matter of decorating it with ``@register("name")`` and importing the
module here; the CLI enables it when ``[providers.name]`` exists in the config.
"""

# Importing the provider modules registers them (side effect of @register).
from . import calendar, reminders, tasks, weather  # noqa: F401
from .base import REGISTRY, Context, Item, Section, register, run_provider  # noqa: F401
