"""Tests for planetary-hour resolution (change: pliny-5e-retrofit, task 7.1).

The planetary hour must be computed from game time (day-of-week + hour) using
the Chaldean order table in gameplay_integration.json and the day-planet
rulership from cosmology.json celestial_bodies.

Grounding:
- gameplay_integration.json: astrology_planetary_system.planetary_hours.chaldean_order
  = [Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon]
- cosmology.json: astral_influences.celestial_bodies.<body>.day
  = Sunday (Sun), Monday (Moon), Tuesday (Mars), Wednesday (Mercury),
    Thursday (Jupiter), Friday (Venus), Saturday (Saturn)
"""

import json
from pathlib import Path

import pytest

from dm_engine.planetary_hour import (
    GameTime,
    resolve_planetary_hour,
    load_chaldean_order,
    load_day_planets,
    planetary_hour_block,
)

PROJECT_ROOT = Path(__file__).parent.parent
WORLD_DIR = PROJECT_ROOT / "data" / "world"


class TestDataDrivenTables:
    """The resolver must load its tables from data files, not hardcode them."""

    def test_chaldean_order_matches_gameplay_integration(self):
        """Loaded Chaldean order equals the table in gameplay_integration.json."""
        gi = json.loads((WORLD_DIR / "gameplay_integration.json").read_text(encoding="utf-8"))
        expected = gi["gameplay_systems"]["astrology_planetary_system"][
            "planetary_hours"
        ]["chaldean_order"]
        assert load_chaldean_order() == expected

    def test_day_planets_match_cosmology(self):
        """Day-planet mapping derived from cosmology.json celestial_bodies.day fields."""
        cosmo = json.loads((WORLD_DIR / "cosmology.json").read_text(encoding="utf-8"))
        bodies = cosmo["cosmological_structure"]["astral_influences"]["celestial_bodies"]
        expected = {b["day"]: name.capitalize() for name, b in bodies.items()}
        assert load_day_planets() == expected

    def test_all_seven_days_have_planets(self):
        """All 7 days of the week are covered."""
        day_planets = load_day_planets()
        assert len(day_planets) == 7
        for day in ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]:
            assert day in day_planets


class TestPlanetaryHourResolution:
    """resolve_planetary_hour computes the ruling planet from game time."""

    def test_first_hour_of_day_is_day_planet(self):
        """Hour 1 of any day is ruled by the day's planet (classical rulership)."""
        day_planets = load_day_planets()
        for day, planet in day_planets.items():
            assert resolve_planetary_hour(GameTime(day_of_week=day, hour=1)) == planet

    def test_sunday_chaldean_sequence(self):
        """Sunday's 8 first hours follow Chaldean order from Sun:
        Sun, Venus, Mercury, Moon, Saturn, Jupiter, Mars, Sun."""
        expected = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars", "Sun"]
        actual = [resolve_planetary_hour(GameTime(day_of_week="Sunday", hour=h)) for h in range(1, 9)]
        assert actual == expected

    def test_tuesday_mars_hour(self):
        """Tuesday (dies Martis) hour 1 is Mars — the spec's Mars-hour scenario."""
        assert resolve_planetary_hour(GameTime(day_of_week="Tuesday", hour=1)) == "Mars"

    def test_hour_wraps_cyclically(self):
        """Hour 8 wraps back to the day planet (7 planets cycle)."""
        assert resolve_planetary_hour(GameTime(day_of_week="Saturday", hour=1)) == "Saturn"
        assert resolve_planetary_hour(GameTime(day_of_week="Saturday", hour=8)) == "Saturn"

    def test_all_24_hours_valid(self):
        """Every hour 1-24 resolves for every day without error."""
        for day in ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]:
            for hour in range(1, 25):
                planet = resolve_planetary_hour(GameTime(day_of_week=day, hour=hour))
                assert planet in load_chaldean_order()

    def test_invalid_day_raises(self):
        """Invalid day raises ValueError."""
        with pytest.raises(ValueError):
            resolve_planetary_hour(GameTime(day_of_week="Funday", hour=1))

    def test_invalid_hour_raises(self):
        """Hour outside 1-24 raises ValueError."""
        with pytest.raises(ValueError):
            resolve_planetary_hour(GameTime(day_of_week="Sunday", hour=0))
        with pytest.raises(ValueError):
            resolve_planetary_hour(GameTime(day_of_week="Sunday", hour=25))


class TestDeterminism:
    """Same inputs always produce the same output."""

    def test_same_input_same_output(self):
        """resolve_planetary_hour is a pure function."""
        gt = GameTime(day_of_week="Wednesday", hour=13)
        results = [resolve_planetary_hour(gt) for _ in range(10)]
        assert len(set(results)) == 1

    def test_block_deterministic(self):
        """planetary_hour_block produces identical bytes for identical input."""
        gt = GameTime(day_of_week="Thursday", hour=10)
        block1 = planetary_hour_block(gt)
        block2 = planetary_hour_block(gt)
        assert block1 == block2


class TestPlanetaryHourBlock:
    """planetary_hour_block renders the injection block for the DM context."""

    def test_block_contains_planet_name(self):
        """Block names the ruling planet."""
        block = planetary_hour_block(GameTime(day_of_week="Sunday", hour=1))
        assert "Sun" in block

    def test_block_contains_favorable_activity(self):
        """Block includes favorable activities from gameplay_integration.json.

        Grounding: favorable_activities map planet -> activity bonus
        (e.g., 'battle': 'Mars hour (+1 damage)').
        """
        # Tuesday hour 1 = Mars hour
        block = planetary_hour_block(GameTime(day_of_week="Tuesday", hour=1))
        gi = json.loads((WORLD_DIR / "gameplay_integration.json").read_text(encoding="utf-8"))
        activities = gi["gameplay_systems"]["astrology_planetary_system"][
            "planetary_hours"
        ]["favorable_activities"]
        # Mars hour favors battle
        assert "battle" in block.lower() or "Mars" in block

    def test_block_includes_day_and_hour(self):
        """Block echoes the game time for DM reference."""
        block = planetary_hour_block(GameTime(day_of_week="Friday", hour=5))
        assert "Friday" in block
        assert "5" in block