"""Patron planetary-hour hooks — pure functions, no I/O.

Design decision D3 (design.md): resolvers are pure functions over dataclass
inputs. Warlock patrons grant bonuses based on the current planetary hour,
using the Chaldean order from gameplay_integration.json (loaded via
dm_engine.planetary_hour — no hardcoded tables).

Planetary hour system:
- Each day is ruled by a planet (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn).
- Hours of that day follow the Chaldean order from the data file.
- The first hour of the day is ruled by the day's planet, then subsequent hours
  follow the Chaldean order cyclically.

Patron bonuses (task 4.3):
- Sol: +1 fire damage during Sun hour
- Luna: advantage on divination checks during Moon hour
- Mars: +1 weapon damage during Mars hour
- Notus (wind spirit): +1 air damage when Notus wind is active
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal

from dm_engine.planetary_hour import (
    GameTime,
    load_chaldean_order,
    load_day_planets,
    resolve_planetary_hour as _resolve_planetary_hour,
)

# Re-export data-driven tables (loaded from gameplay_integration.json / cosmology.json)
CHALDEAN_ORDER = load_chaldean_order()
DAY_PLANETS = load_day_planets()

Planet = Literal["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]


@dataclass(frozen=True)
class PatronHourHookResult:
    """Result of applying a patron's planetary-hour bonus."""

    damage_bonus: int = 0
    final_damage: int = 0
    advantage_granted: bool = False
    hook_active: bool = False
    narrative_hooks: tuple[str, ...] = field(default_factory=tuple)


def resolve_planetary_hour(day_of_week: str, hour: int) -> Planet:
    """Resolve the ruling planet for a specific hour of the day.

    Delegates to dm_engine.planetary_hour (data-driven tables).

    Args:
        day_of_week: Day name ("Sunday" through "Saturday")
        hour: Hour of the day (1-24)

    Returns:
        The ruling planet for that hour.

    Raises:
        ValueError: If day_of_week is invalid or hour is outside 1-24.
    """
    return _resolve_planetary_hour(GameTime(day_of_week=day_of_week, hour=hour))  # type: ignore


def get_current_planet_for_hour(day_of_week: str, hour: int) -> Planet:
    """Alias for resolve_planetary_hour (for API clarity)."""
    return resolve_planetary_hour(day_of_week, hour)


@lru_cache(maxsize=1)
def _load_patron_data() -> dict:
    """Load patron data from patrons.json. Cached to avoid repeated file reads."""
    import json
    from pathlib import Path

    module_dir = Path(__file__).parent
    project_root = module_dir.parent.parent
    data_path = project_root / "data" / "rules" / "patrons.json"

    if not data_path.exists():
        return {}

    with open(data_path, encoding="utf-8") as f:
        return json.load(f).get("patrons", {})


def apply_patron_hour_bonus(
    patron_id: str,
    day_of_week: str,
    hour: int,
    base_damage: int,
    active_wind: str | None = None,
) -> PatronHourHookResult:
    """Apply a patron's planetary-hour bonus to a damage roll or check.

    Rules (task 4.3):
    - Sol: +1 fire damage during Sun hour
    - Luna: advantage on divination checks during Moon hour
    - Mars: +1 weapon damage during Mars hour
    - Notus: +1 air damage when Notus wind is active (regardless of hour)
    - Unknown patrons: no bonus

    Args:
        patron_id: The patron's ID (e.g., "sol", "luna", "mars", "notus")
        day_of_week: Current day of week
        hour: Current hour (1-24)
        base_damage: Base damage before bonus
        active_wind: Currently active wind (optional, for wind spirit patrons)

    Returns:
        PatronHourHookResult with damage bonus, advantage flag, and narrative hooks.
    """
    patrons = _load_patron_data()

    if patron_id not in patrons:
        return PatronHourHookResult(
            damage_bonus=0,
            final_damage=base_damage,
            advantage_granted=False,
            hook_active=False,
            narrative_hooks=("unknown patron, no bonus applied",),
        )

    patron = patrons[patron_id]
    domain = patron.get("domain", "")
    current_planet = resolve_planetary_hour(day_of_week, hour)

    # Sol: +1 fire damage during Sun hour
    if patron_id == "sol" and current_planet == "Sun":
        return PatronHourHookResult(
            damage_bonus=1,
            final_damage=base_damage + 1,
            advantage_granted=False,
            hook_active=True,
            narrative_hooks=("Sol's favor: +1 fire damage during Sun hour",),
        )

    # Luna: advantage on divination during Moon hour
    if patron_id == "luna" and current_planet == "Moon":
        return PatronHourHookResult(
            damage_bonus=0,
            final_damage=base_damage,
            advantage_granted=True,
            hook_active=True,
            narrative_hooks=("Luna's favor: advantage on divination during Moon hour",),
        )

    # Mars: +1 weapon damage during Mars hour
    if patron_id == "mars" and current_planet == "Mars":
        return PatronHourHookResult(
            damage_bonus=1,
            final_damage=base_damage + 1,
            advantage_granted=False,
            hook_active=True,
            narrative_hooks=("Mars's favor: +1 weapon damage during Mars hour",),
        )

    # Notus: +1 air damage when Notus wind is active
    if patron_id == "notus" and active_wind == "notus":
        return PatronHourHookResult(
            damage_bonus=1,
            final_damage=base_damage + 1,
            advantage_granted=False,
            hook_active=True,
            narrative_hooks=("Notus's favor: +1 air damage when south wind is active",),
        )

    # No bonus applied (wrong hour or patron doesn't have hour-based bonus)
    return PatronHourHookResult(
        damage_bonus=0,
        final_damage=base_damage,
        advantage_granted=False,
        hook_active=False,
        narrative_hooks=("patron bonus not active at this hour",),
    )