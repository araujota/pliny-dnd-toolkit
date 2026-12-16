"""Tests for wind selection (change: pliny-5e-retrofit, task 7.2).

The active wind is computed from region + season using the
wind_effects_on_travel mapping in gameplay_integration.json.

Grounding:
- gameplay_integration.json: wind_weather_system.wind_effects_on_travel
  has 6 winds (notus_south, septentrimo_north, eurus_east, zephyrus_west,
  boreas_cold, auster_hot), each with a regions list.
- cosmology.json: humors map elements to seasons (air=Spring, fire=Summer,
  earth=Autumn, water=Winter). Winds carry elemental qualities
  (cosmology.json winds_and_weather: Notus = Fire+Air, Septentrino = Earth+Air, etc.).

Selection rule (deterministic):
1. Candidate winds = winds whose regions include the current region.
2. If a season is given, prefer winds whose element matches the season's
   element (from the humoral season mapping); otherwise pick by stable order.
3. Same inputs -> same wind, always.
"""

import json
from pathlib import Path

import pytest

from dm_engine.wind_selection import (
    WindSelection,
    select_wind,
    load_winds,
    SEASON_ELEMENTS,
)

PROJECT_ROOT = Path(__file__).parent.parent
WORLD_DIR = PROJECT_ROOT / "data" / "world"


class TestWindDataLoading:
    """Wind data must load from gameplay_integration.json."""

    def test_all_six_winds_load(self):
        """All 6 winds from wind_effects_on_travel are loaded."""
        gi = json.loads((WORLD_DIR / "gameplay_integration.json").read_text(encoding="utf-8"))
        expected = set(gi["gameplay_systems"]["wind_weather_system"][
            "wind_effects_on_travel"
        ].keys())
        assert set(load_winds().keys()) == expected

    def test_winds_have_region_mappings(self):
        """Every wind maps to at least one region."""
        winds = load_winds()
        for wind_id, wdef in winds.items():
            assert len(wdef.get("regions", [])) > 0, f"{wind_id} has no regions"


class TestSeasonElementMapping:
    """SEASON_ELEMENTS comes from the humoral system in cosmology.json."""

    def test_four_seasons_mapped(self):
        """All four seasons have an element."""
        assert set(SEASON_ELEMENTS.keys()) == {"spring", "summer", "autumn", "winter"}

    def test_seasons_match_cosmology_humors(self):
        """Season-element mapping matches cosmology.json humors.

        Grounding: cosmology.json humors_and_personality.humors maps
        blood_sanguis->Air/Spring, yellow_choler->Fire/Summer,
        black_bile->Earth/Autumn, phlegm->Water/Winter.
        """
        cosmo = json.loads((WORLD_DIR / "cosmology.json").read_text(encoding="utf-8"))
        humors = cosmo["cosmological_structure"]["humors_and_personality"]["humors"]
        for hdef in humors.values():
            season = hdef["season"].lower()
            # Element strings look like "Air (hot + wet)" — take the leading word
            element = hdef["element"].split("(")[0].strip().lower()
            assert SEASON_ELEMENTS.get(season) == element, (
                f"{season}: expected {element}, got {SEASON_ELEMENTS.get(season)}"
            )


class TestWindSelection:
    """select_wind picks the active wind deterministically."""

    def test_aegyptus_notus(self):
        """Aegyptus gets the south wind (Notus).

        Grounding: aegyptus maps to two winds in the data (notus_south,
        auster_hot). Without a season, the stable-order rule picks the
        first in data-file order: notus_south.
        """
        result = select_wind("aegyptus")
        assert result.wind_id == "notus_south"

    def test_aegyptus_candidates(self):
        """Aegyptus has exactly two candidate winds in the data."""
        candidates = select_wind("aegyptus", all_candidates=True).candidates
        assert set(candidates) == {"notus_south", "auster_hot"}

    def test_germania_boreas(self):
        """Germania Magna gets Boreas (cold wind per data)."""
        result = select_wind("germania_magna")
        assert result.wind_id == "boreas_cold"

    def test_italia_zephyrus(self):
        """Italia gets Zephyrus (west wind per data)."""
        result = select_wind("italia")
        assert result.wind_id == "zephyrus_west"

    def test_region_with_no_winds(self):
        """A region not in any wind mapping returns None wind."""
        result = select_wind("serica_trade")
        # serica_trade is not in any wind's regions list
        assert result.wind_id is None
        assert result.narrative  # still carries narrative guidance

    def test_invalid_region_raises(self):
        """Unknown region raises ValueError."""
        with pytest.raises(ValueError):
            select_wind("atlantis")

    def test_season_prefers_matching_element(self):
        """When a season is given, prefer winds matching the season's element.

        Grounding: cosmology humors map summer->fire. Aegyptus candidates are
        notus_south (Fire+Air) and auster_hot (Fire+Air) — both fire, so
        either is acceptable; the rule must still be deterministic.
        Winter->water: neither candidate matches; stable order decides.
        """
        summer = select_wind("aegyptus", season="summer")
        assert summer.wind_id in {"notus_south", "auster_hot"}

        # Determinism across repeated calls with the same season
        results = [select_wind("aegyptus", season="summer").wind_id for _ in range(5)]
        assert len(set(results)) == 1

    def test_winter_aegyptus_still_deterministic(self):
        """Winter (water) in aegyptus: no wind matches water; stable order wins."""
        result = select_wind("aegyptus", season="winter")
        assert result.wind_id == "notus_south"  # first in data order

    def test_deterministic_same_inputs(self):
        """Same region + season -> same wind, always."""
        for region in ["aegyptus", "italia", "gallia_belgica", "asia_minor"]:
            results = [select_wind(region, season="spring").wind_id for _ in range(10)]
            assert len(set(results)) == 1, f"{region} not deterministic"

    def test_selection_result_has_effects(self):
        """Selection result carries the wind's gameplay effects."""
        result = select_wind("aegyptus")
        assert len(result.effects) > 0

    def test_selection_result_has_narrative(self):
        """Selection result carries narrative text for DM injection."""
        result = select_wind("aegyptus")
        assert "Notus" in result.narrative or "notus" in result.narrative.lower()


class TestWindBlock:
    """wind_block renders the injection block for the DM context."""

    def test_block_contains_wind_name(self):
        """Block names the active wind."""
        from dm_engine.wind_selection import wind_block
        block = wind_block(select_wind("aegyptus"))
        assert "Notus" in block

    def test_block_contains_effects(self):
        """Block lists the wind's gameplay effects."""
        from dm_engine.wind_selection import wind_block
        block = wind_block(select_wind("aegyptus"))
        # Notus effects include DC 12 CON save
        assert "DC 12" in block or "con" in block.lower()

    def test_block_deterministic(self):
        """wind_block produces identical bytes for identical input."""
        from dm_engine.wind_selection import wind_block
        sel = select_wind("italia", season="winter")
        assert wind_block(sel) == wind_block(sel)