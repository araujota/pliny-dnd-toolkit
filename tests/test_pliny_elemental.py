"""Tests for Pliny elemental affinity spell modifiers (change: pliny-5e-retrofit, task 2.3).

Verifies that spells gain bonuses/penalties based on regional elemental affinity:
- Matching element in matching region: +1 damage per spell level
- Opposing element in fire region: -1 damage + disadvantage on save DC
- Neutral/balanced: no change
"""

import pytest

from dm_engine.elemental_affinity import (
    ElementalAffinityResult,
    resolve_elemental_affinity,
    get_region_affinity,
)
from dm_engine.rng import RNGService


@pytest.fixture
def rng():
    """Seeded RNG service for deterministic tests."""
    return RNGService(master_seed=42)


class TestRegionAffinityLookup:
    """get_region_affinity must resolve regions from gameplay_integration data."""

    def test_fire_region_returns_fire(self):
        """Aegyptus is a fire-affinity region per gameplay_integration.json."""
        affinity = get_region_affinity("aegyptus")
        assert affinity == "fire"

    def test_water_region_returns_water(self):
        """Britannia is a water-affinity region per gameplay_integration.json."""
        affinity = get_region_affinity("britannia")
        assert affinity == "water"

    def test_unknown_region_returns_balanced(self):
        """Unknown regions default to balanced (no affinity)."""
        affinity = get_region_affinity("atlantis")
        assert affinity == "balanced"

    def test_all_fire_regions_resolve(self):
        """All fire_regions from gameplay_integration.json resolve correctly."""
        fire_regions = ["aegyptus", "africa_byzacium", "mauretania_tingitana", "arabia_petraea"]
        for region in fire_regions:
            assert get_region_affinity(region) == "fire", f"{region} should be fire"

    def test_all_water_regions_resolve(self):
        """All water_regions from gameplay_integration.json resolve correctly."""
        water_regions = ["aethiopia_kush", "india_trade", "serica_trade", "britannia"]
        for region in water_regions:
            assert get_region_affinity(region) == "water", f"{region} should be water"


class TestElementalAffinityResolution:
    """resolve_elemental_affinity must apply correct modifiers per task 2.3."""

    def test_fire_spell_in_fire_region_gets_bonus(self):
        """Fire spell in fire region: +1 damage per spell level."""
        result = resolve_elemental_affinity(
            spell_element="fire",
            region_affinity="fire",
            spell_level=3,
            base_damage=10,
        )
        assert result.damage_bonus == 3  # +1 per level (3)
        assert result.final_damage == 13  # 10 + 3
        assert result.dc_modifier == 0  # No DC change for matching element
        assert result.has_disadvantage is False

    def test_water_spell_in_fire_region_gets_penalty(self):
        """Water spell in fire region: -1 damage + disadvantage on save DC."""
        result = resolve_elemental_affinity(
            spell_element="water",
            region_affinity="fire",
            spell_level=3,
            base_damage=10,
        )
        assert result.damage_penalty == 1  # -1 damage
        assert result.final_damage == 9  # 10 - 1
        assert result.dc_modifier == -2  # Disadvantage on save DC (represented as -2)
        assert result.has_disadvantage is True

    def test_neutral_spell_ignores_affinity(self):
        """Balanced/neutral spells ignore regional affinity."""
        result = resolve_elemental_affinity(
            spell_element="balanced",
            region_affinity="fire",
            spell_level=3,
            base_damage=10,
        )
        assert result.damage_bonus == 0
        assert result.damage_penalty == 0
        assert result.final_damage == 10
        assert result.dc_modifier == 0
        assert result.has_disadvantage is False

    def test_matching_element_water_in_water_region(self):
        """Water spell in water region: +1 damage per spell level."""
        result = resolve_elemental_affinity(
            spell_element="water",
            region_affinity="water",
            spell_level=2,
            base_damage=8,
        )
        assert result.damage_bonus == 2  # +1 per level (2)
        assert result.final_damage == 10  # 8 + 2

    def test_level_zero_spell_no_bonus(self):
        """Cantrips (level 0) get no bonus even in matching region."""
        result = resolve_elemental_affinity(
            spell_element="fire",
            region_affinity="fire",
            spell_level=0,
            base_damage=5,
        )
        assert result.damage_bonus == 0  # No bonus for level 0
        assert result.final_damage == 5

    def test_opposing_element_air_in_earth_region(self):
        """Air spell in earth region: -1 damage + disadvantage."""
        result = resolve_elemental_affinity(
            spell_element="air",
            region_affinity="earth",
            spell_level=3,
            base_damage=12,
        )
        assert result.damage_penalty == 1
        assert result.final_damage == 11
        assert result.has_disadvantage is True

    def test_result_is_dataclass_with_narrative_hook(self):
        """Result includes narrative hook for yarn-spinner consumption."""
        result = resolve_elemental_affinity(
            spell_element="fire",
            region_affinity="fire",
            spell_level=3,
            base_damage=10,
        )
        assert isinstance(result, ElementalAffinityResult)
        assert len(result.narrative_hooks) > 0
        assert "elemental affinity" in result.narrative_hooks[0].lower()