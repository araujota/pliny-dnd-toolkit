"""Tests for patron planetary-hour hooks (change: pliny-5e-retrofit, task 4.3).

Verifies that warlock patrons grant bonuses based on the current planetary hour,
using the Chaldean order from cosmology.json/gameplay_integration.json.
"""

import pytest

from dm_engine.patron_hooks import (
    PatronHourHookResult,
    resolve_planetary_hour,
    apply_patron_hour_bonus,
    get_current_planet_for_hour,
)
from dm_engine.rng import RNGService


@pytest.fixture
def rng():
    """Seeded RNG service for deterministic tests."""
    return RNGService(master_seed=42)


class TestPlanetaryHourResolution:
    """resolve_planetary_hour must compute the ruling planet from day + hour."""

    def test_sunday_first_hour_is_sun(self):
        """Sunday (dies Solis), first hour is ruled by the Sun (Chaldean order day-planet)."""
        planet = resolve_planetary_hour(day_of_week="Sunday", hour=1)
        assert planet == "Sun"

    def test_sunday_second_hour_is_venus(self):
        """Sunday, second hour: Chaldean order from Sun is Venus."""
        planet = resolve_planetary_hour(day_of_week="Sunday", hour=2)
        assert planet == "Venus"

    def test_monday_first_hour_is_moon(self):
        """Monday (dies Lunae), first hour is ruled by the Moon."""
        planet = resolve_planetary_hour(day_of_week="Monday", hour=1)
        assert planet == "Moon"

    def test_tuesday_first_hour_is_mars(self):
        """Tuesday (dies Martis), first hour is ruled by Mars."""
        planet = resolve_planetary_hour(day_of_week="Tuesday", hour=1)
        assert planet == "Mars"

    def test_wednesday_first_hour_is_mercury(self):
        """Wednesday (dies Mercurii), first hour is ruled by Mercury."""
        planet = resolve_planetary_hour(day_of_week="Wednesday", hour=1)
        assert planet == "Mercury"

    def test_thursday_first_hour_is_jupiter(self):
        """Thursday (dies Iovis), first hour is ruled by Jupiter."""
        planet = resolve_planetary_hour(day_of_week="Thursday", hour=1)
        assert planet == "Jupiter"

    def test_friday_first_hour_is_venus(self):
        """Friday (dies Veneris), first hour is ruled by Venus."""
        planet = resolve_planetary_hour(day_of_week="Friday", hour=1)
        assert planet == "Venus"

    def test_saturday_first_hour_is_saturn(self):
        """Saturday (dies Saturni), first hour is ruled by Saturn."""
        planet = resolve_planetary_hour(day_of_week="Saturday", hour=1)
        assert planet == "Saturn"

    def test_chaldean_order_sequential(self):
        """Hours follow Chaldean order DESCENDING: day planet, then next entries in the list.

        Chaldean order: [Saturn, Jupiter, Mars, Sun, Venus, Mercury, Moon].
        Sunday starts at Sun (index 3), then Venus (4), Mercury (5), Moon (6),
        then wraps to Saturn (0), Jupiter (1), Mars (2), then Sun again (3).
        """
        sunday_hours = [resolve_planetary_hour("Sunday", h) for h in range(1, 9)]
        expected = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars", "Sun"]
        assert sunday_hours == expected

    def test_invalid_day_raises(self):
        """Invalid day_of_week raises ValueError."""
        with pytest.raises(ValueError):
            resolve_planetary_hour(day_of_week="Funday", hour=1)

    def test_invalid_hour_raises(self):
        """Hour outside 1-24 raises ValueError."""
        with pytest.raises(ValueError):
            resolve_planetary_hour(day_of_week="Sunday", hour=0)
        with pytest.raises(ValueError):
            resolve_planetary_hour(day_of_week="Sunday", hour=25)


class TestPatronHourBonus:
    """apply_patron_hour_bonus must apply patron-specific bonuses at the right hour."""

    def test_sol_patron_bonus_during_sun_hour(self):
        """Sol patron grants +1 fire damage during Sun hour."""
        result = apply_patron_hour_bonus(
            patron_id="sol",
            day_of_week="Sunday",
            hour=1,  # Sun hour
            base_damage=10,
        )
        assert result.damage_bonus == 1
        assert result.final_damage == 11
        assert result.hook_active is True

    def test_sol_patron_no_bonus_during_mars_hour(self):
        """Sol patron grants no bonus during Mars hour."""
        result = apply_patron_hour_bonus(
            patron_id="sol",
            day_of_week="Sunday",
            hour=4,  # Mars hour (Chaldean: Sun, Venus, Mercury, Mars)
            base_damage=10,
        )
        assert result.damage_bonus == 0
        assert result.final_damage == 10
        assert result.hook_active is False

    def test_mars_patron_weapon_bonus_during_mars_hour(self):
        """Mars patron grants +1 weapon damage during Mars hour."""
        result = apply_patron_hour_bonus(
            patron_id="mars",
            day_of_week="Tuesday",
            hour=1,  # Mars hour
            base_damage=8,
        )
        assert result.damage_bonus == 1
        assert result.final_damage == 9

    def test_luna_patron_divination_bonus_during_moon_hour(self):
        """Luna patron grants advantage on divination during Moon hour."""
        result = apply_patron_hour_bonus(
            patron_id="luna",
            day_of_week="Monday",
            hour=1,  # Moon hour
            base_damage=0,  # No damage, just advantage
        )
        assert result.advantage_granted is True
        assert result.hook_active is True

    def test_notus_wind_patron_bonus_when_wind_active(self):
        """Notus patron grants +1 air damage when Notus wind is active."""
        result = apply_patron_hour_bonus(
            patron_id="notus",
            day_of_week="Sunday",
            hour=1,
            base_damage=10,
            active_wind="notus",
        )
        assert result.damage_bonus == 1
        assert result.hook_active is True

    def test_unknown_patron_no_bonus(self):
        """Unknown patron ID grants no bonus."""
        result = apply_patron_hour_bonus(
            patron_id="unknown_patron",
            day_of_week="Sunday",
            hour=1,
            base_damage=10,
        )
        assert result.damage_bonus == 0
        assert result.hook_active is False

    def test_result_is_dataclass(self):
        """Result is PatronHourHookResult dataclass with narrative hook."""
        result = apply_patron_hour_bonus(
            patron_id="sol",
            day_of_week="Sunday",
            hour=1,
            base_damage=10,
        )
        assert isinstance(result, PatronHourHookResult)
        assert len(result.narrative_hooks) > 0