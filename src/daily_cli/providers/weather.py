"""Weather from Open-Meteo (free, no API key)."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date
from typing import Any

from .base import Context, Item, Section, register

API_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather interpretation codes -> short description
WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Heavy freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Rain showers",
    81: "Heavy showers",
    82: "Violent showers",
    85: "Snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Severe thunderstorm",
}


def build_url(lat: float, lon: float, days: int) -> str:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "current": "temperature_2m,weather_code",
        "timezone": "auto",
        "forecast_days": days,
    }
    return f"{API_URL}?{urllib.parse.urlencode(params)}"


def fetch_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "daily-cli"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https URL)
        return json.load(resp)


def parse_forecast(data: dict[str, Any], today: date) -> list[Item]:
    items = []
    current = data.get("current")
    if current:
        desc = WMO_CODES.get(current.get("weather_code"), "Unknown")
        items.append(Item(f"Now: {current['temperature_2m']:.0f}°C, {desc}", highlight=True))
    daily = data["daily"]
    for i, day in enumerate(daily["time"]):
        d = date.fromisoformat(day)
        offset = (d - today).days
        label = "Today" if offset == 0 else "Tomorrow" if offset == 1 else d.strftime("%a %d")
        desc = WMO_CODES.get(daily["weather_code"][i], "Unknown")
        rain = daily.get("precipitation_probability_max", [None] * len(daily["time"]))[i]
        detail = f"rain {rain}%" if rain is not None else ""
        items.append(
            Item(
                f"{label}: {daily['temperature_2m_min'][i]:.0f}–"
                f"{daily['temperature_2m_max'][i]:.0f}°C, {desc}",
                detail=detail,
                highlight=rain is not None and rain >= 60,
            )
        )
    return items


@register("weather")
def weather(options: dict[str, Any], ctx: Context, fetch=fetch_json) -> Section:
    lat, lon = float(options["latitude"]), float(options["longitude"])
    days = int(options.get("days", 3))
    data = fetch(build_url(lat, lon, days))
    place = options.get("place", f"{lat:.2f}, {lon:.2f}")
    return Section(title=f"Weather · {place}", items=parse_forecast(data, ctx.today))
