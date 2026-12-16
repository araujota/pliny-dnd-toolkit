"""Planetary-hour resolution — pure functions, data-driven.

Change: pliny-5e-retrofit, task 7.1.

The planetary hour is computed from game time (day-of-week + hour) using:
- The Chaldean order table from gameplay_integration.json
  (astrology_planetary_system.planetary_hours.chaldean_order)
- Day-planet rulership derived from cosmology.json
  (astral_influences.celestial_bodies.<body>.day)
- Favorable activities from gameplay_integration.json
  (planetary_hours.favorable_activities)

No hardcoded planet/day tables in this module — everything loads from data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

_WORLD_DIR = Path(__file__).parent.parent.parent / "data" / "world"


@lru_cache(maxsize=1)
def _load_gameplay_integration() -> dict[str, Any]:
    """Load gameplay_integration.json (cached)."""
    path = _WORLD_DIR / "gameplay_integration.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_cosmology() -> dict[str, Any]:
    """Load cosmology.json (cached)."""
    path = _WORLD_DIR / "cosmology.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_chaldean_order() -> list[str]:
    """Load the Chaldean planetary order from gameplay_integration.json.

    Returns:
        ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]
        (order as it appears in the data file).
    """
    gi = _load_gameplay_integration()
    planetary_hours = (
        gi.get("gameplay_systems", {})
        .get("astrology_planetary_system", {})
        .get("planetary_hours", {})
    )
    return list(planetary_hours.get("chaldean_order", []))


@lru_cache(maxsize=1)
def load_day_planets() -> dict[str, str]:
    """Build the day-of-week -> planet mapping from cosmology.json.

    Derives from astral_influences.celestial_bodies.<body>.day fields.

    Returns:
        {"Sunday": "Sun", "Monday": "Moon", ...}
    """
    cosmo = _load_cosmology()
    bodies = (
        cosmo.get("cosmological_structure", {})
        .get("astral_influences", {})
        .get("celestial_bodies", {})
    )
    mapping: dict[str, str] = {}
    for body_id, body in bodies.items():
        day = body.get("day")
        if day:
            # Body IDs are lowercase (sun, moon, mars...); planets are capitalized
            mapping[day] = body_id.capitalize()
    return mapping


@lru_cache(maxsize=1)
def _load_favorable_activities() -> dict[str, str]:
    """Load favorable activities per planet from gameplay_integration.json."""
    gi = _load_gameplay_integration()
    planetary_hours = (
        gi.get("gameplay_systems", {})
        .get("astrology_planetary_system", {})
        .get("planetary_hours", {})
    )
    return dict(planetary_hours.get("favorable_activities", {}))


@dataclass(frozen=True)
class GameTime:
    """In-game time: day of week + hour of day."""

    day_of_week: str  # "Sunday" through "Saturday"
    hour: int  # 1-24


def resolve_planetary_hour(game_time: GameTime) -> str:
    """Resolve the ruling planet for a game time.

    The first hour of the day is ruled by the day's planet; subsequent
    hours follow the Chaldean order cyclically.

    Args:
        game_time: GameTime with day_of_week and hour.

    Returns:
        Planet name (e.g., "Sun", "Mars").

    Raises:
        ValueError: If day_of_week is invalid or hour outside 1-24.
    """
    day_planets = load_day_planets()
    chaldean = load_chaldean_order()

    if game_time.day_of_week not in day_planets:
        raise ValueError(
            f"Invalid day_of_week: {game_time.day_of_week}. "
            f"Must be one of {sorted(day_planets.keys())}"
        )

    if not (1 <= game_time.hour <= 24):
        raise ValueError(f"Invalid hour: {game_time.hour}. Must be between 1 and 24.")

    day_planet = day_planets[game_time.day_of_week]
    day_planet_index = chaldean.index(day_planet)

    # First hour is the day's planet, then Chaldean order cyclically
    hour_index = (day_planet_index + (game_time.hour - 1)) % 7
    return chaldean[hour_index]


def planetary_hour_block(game_time: GameTime) -> str:
    """Render the planetary-hour injection block for the DM context.

    Includes:
    - Day, hour, ruling planet
    - Influences of the ruling planet (from cosmology.json effects)
    - Favorable activities matching the ruling planet

    Args:
        game_time: Current game time.

    Returns:
        Formatted context block string.
    """
    planet = resolve_planetary_hour(game_time)
    lines = [
        f"## Planetary Hour: {planet}",
        f"Time: {game_time.day_of_week}, hour {game_time.hour}",
    ]

    # Planet influences from cosmology.json celestial_bodies
    cosmo = _load_cosmology()
    bodies = (
        cosmo.get("cosmological_structure", {})
        .get("astral_influences", {})
        .get("celestial_bodies", {})
    )
    # Find the body whose capitalized id matches the planet
    for body_id, body in bodies.items():
        if body_id.capitalize() == planet:
            effects = body.get("effects", "")
            if effects:
                lines.append(f"Influence: {effects}")
            element = body.get("element", "")
            if element:
                lines.append(f"Element: {element}, Metal: {body.get('metal', '?')}")
            break

    # Favorable activities for this planet
    activities = _load_favorable_activities()
    matching = []
    for activity, description in activities.items():
        # Descriptions look like "Mars hour (+1 damage)" — match planet name
        if description.startswith(planet):
            matching.append(f"{activity}: {description}")
    if matching:
        lines.append("Favorable: " + "; ".join(matching))

    return "\n".join(lines)