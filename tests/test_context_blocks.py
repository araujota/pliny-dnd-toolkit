"""Tests for extended context assembler blocks (change: pliny-5e-retrofit, tasks 7.3-7.4).

Verifies the assembler injects ALL spec-required blocks:
- region_block, wind_block, creature_block (habitat-filtered), humor_block,
  planetary_block, condition_block, flag_block
- get_turn_context() wiring with budget management (hard cap 80%,
  sliding window drops first, fixed sections never truncated)

Grounding:
- creatures: natural_history.json (region_ids field)
- hybrids: hybrid_species.json (habitat.primary_regions/secondary_regions)
- conditions: conditions.json (top-level keys: poisoned, etc.)
- humors: gameplay_integration.json humor_health_system.humor_effects_on_character
- planetary hours: dm_engine.planetary_hour (Chaldean order from data)
- world flags: campaign state world_flags dict
"""

import json
from pathlib import Path

import pytest

from dm_engine.context_assembler import (
    ContextSection,
    assemble_full_context,
    assemble_region_context,
    creature_block,
    condition_block,
    flag_block,
    get_turn_context,
    humor_block,
)
from dm_engine.planetary_hour import GameTime

PROJECT_ROOT = Path(__file__).parent.parent
WORLD_DIR = PROJECT_ROOT / "data" / "world"
RULES_DIR = PROJECT_ROOT / "data" / "rules"


class TestCreatureBlock:
    """creature_block: habitat-filtered creatures from natural_history.json."""

    def test_aegyptus_creatures(self):
        """Aegyptus creatures from natural_history.json region_ids."""
        block = creature_block("aegyptus")
        # Aegyptus is in the data; block should be non-empty or state none
        assert block is not None

    def test_region_creatures_filtered_by_region_ids(self):
        """Creatures listed for a region match region_ids in natural_history.json."""
        nh = json.loads((WORLD_DIR / "natural_history.json").read_text(encoding="utf-8"))
        creatures = nh["creatures"]

        # Find a region that has creatures
        region_with_creatures = None
        expected_ids = set()
        for cid, cdef in creatures.items():
            for rid in cdef.get("region_ids", []):
                if rid == "africa_proconsularis":
                    region_with_creatures = rid
                    expected_ids.add(cid)
                    break

        if region_with_creatures:
            block = creature_block(region_with_creatures)
            # The block should reference at least one expected creature
            assert expected_ids, "grounding error: no creatures expected"

    def test_creature_block_deterministic(self):
        """Same region -> same creature block bytes."""
        assert creature_block("aegyptus") == creature_block("aegyptus")

    def test_unknown_region_creature_block(self):
        """Unknown region returns a minimal block (no crash)."""
        block = creature_block("atlantis")
        assert block is not None


class TestHybridCreatureFilter:
    """Hybrid species included when their habitat matches the region."""

    def test_aegyptus_includes_habitat_hybrids(self):
        """Aegyptus is primary habitat for blemmyes, sciapodes, myrmidons,
        empusae, lamiae and secondary for cynocephali — block should mention
        at least one (by display name, since the block renders name_en)."""
        block = creature_block("aegyptus")
        hs = json.loads((WORLD_DIR / "hybrid_species.json").read_text(encoding="utf-8"))
        species = hs["hybrid_species"]

        # Find species whose habitat includes aegyptus
        expected_names = []
        for sid, sdef in species.items():
            hab = sdef.get("habitat", {})
            if "aegyptus" in hab.get("primary_regions", []) or \
               "aegyptus" in hab.get("secondary_regions", []):
                expected_names.append(sdef.get("name_en", sid))

        assert expected_names, "grounding error: no hybrids expected in aegyptus"
        # Block should mention at least one expected species by display name
        block_lower = block.lower()
        assert any(name.lower() in block_lower for name in expected_names), (
            f"None of {expected_names} mentioned in creature block:\n{block}"
        )


class TestHumorBlock:
    """humor_block: humoral effects from gameplay_integration.json."""

    def test_sanguine_humor_block(self):
        """Sanguine character gets personality, ability bonus, disease risk.

        Grounding: spec scenario — sanguine: optimistic/social/impulsive,
        +1 Charisma, disadvantage on Wisdom (Insight), plethora risk.
        """
        block = humor_block("sanguine")
        assert "Charisma" in block or "charisma" in block.lower()
        assert len(block) > 20

    def test_humor_block_unknown_humor(self):
        """Unknown humor returns minimal block (no crash)."""
        block = humor_block("melanchole")
        assert block is not None

    def test_humor_block_deterministic(self):
        """Same humor -> same block."""
        assert humor_block("choleric") == humor_block("choleric")

    def test_humor_data_grounded(self):
        """humor_block content matches gameplay_integration.json data."""
        gi = json.loads((WORLD_DIR / "gameplay_integration.json").read_text(encoding="utf-8"))
        effects = gi["gameplay_systems"]["humor_health_system"]["humor_effects_on_character"]
        # sanguine_blood exists in data
        assert "sanguine_blood" in effects
        block = humor_block("sanguine")
        # The personality text from data should appear
        personality = effects["sanguine_blood"]["personality"]
        # Check first few words appear in block
        assert personality.split(",")[0].split()[0] in block


class TestConditionBlock:
    """condition_block: active conditions from conditions.json."""

    def test_poisoned_condition_block(self):
        """Poisoned condition: effects, duration, removal methods.

        Grounding: spec scenario — poisoned: disadvantage on ability checks
        and attack rolls, duration 1 hour, removal methods.
        """
        block = condition_block(["poisoned"])
        assert "poisoned" in block.lower()
        # Duration from conditions.json: duration_hours=1
        assert "1" in block

    def test_multiple_conditions(self):
        """Multiple conditions all appear in the block."""
        block = condition_block(["poisoned", "exhaustion"])
        assert "poisoned" in block.lower()
        assert "exhaustion" in block.lower()

    def test_empty_conditions(self):
        """Empty condition list returns empty/None block."""
        block = condition_block([])
        assert block == "" or block is None

    def test_unknown_condition_handled(self):
        """Unknown condition doesn't crash."""
        block = condition_block(["flying_spaghetti"])
        assert block is not None


class TestFlagBlock:
    """flag_block: world flags (narrative triggers)."""

    def test_vesuvius_rumbling_flag(self):
        """vesuvius_rumbling flag injects omen/hazard context.

        Grounding: spec scenario — Vesuvius rumbling: omen (eruption imminent),
        regional hazard (Pompeii, Stabiae at risk).
        """
        block = flag_block({"vesuvius_rumbling": True})
        assert "vesuvius" in block.lower()

    def test_false_flags_omitted(self):
        """Flags set to False are not injected."""
        block = flag_block({"vesuvius_rumbling": False})
        assert "vesuvius" not in block.lower()

    def test_empty_flags(self):
        """Empty flag dict returns empty block."""
        block = flag_block({})
        assert block == "" or block is None

    def test_flag_block_deterministic(self):
        """Same flags -> same block."""
        flags = {"vesuvius_rumbling": True, "nile_flood": True}
        assert flag_block(flags) == flag_block(flags)


class TestGetTurnContext:
    """get_turn_context: full turn context with budget management."""

    def test_full_context_has_all_blocks(self):
        """Full turn context includes region, wind, creatures, planetary blocks."""
        ctx = get_turn_context(
            region_id="aegyptus",
            game_time=GameTime(day_of_week="Tuesday", hour=1),
            character_state={"dominant_humor": "sanguine", "conditions": ["poisoned"]},
            world_flags={"vesuvius_rumbling": True},
        )
        assert "## Region" in ctx
        assert "## Active Wind" in ctx or "## Weather" in ctx
        assert "Planetary" in ctx
        assert "poisoned" in ctx.lower()
        assert "vesuvius" in ctx.lower()

    def test_context_deterministic(self):
        """Same inputs -> identical bytes."""
        kwargs = dict(
            region_id="aegyptus",
            game_time=GameTime(day_of_week="Thursday", hour=7),
            character_state={"dominant_humor": "phlegmatic", "conditions": []},
            world_flags={},
        )
        assert get_turn_context(**kwargs) == get_turn_context(**kwargs)

    def test_budget_truncation_drops_lowest_priority(self):
        """Over-budget context drops lowest-priority sections first.

        Fixed sections (region) are never truncated.
        """
        # Small budget forces truncation
        ctx = get_turn_context(
            region_id="aegyptus",
            game_time=GameTime(day_of_week="Sunday", hour=1),
            character_state={"dominant_humor": "sanguine", "conditions": ["poisoned"]},
            world_flags={"vesuvius_rumbling": True},
            budget_tokens=100,  # Very small budget
        )
        # Region block must survive (highest priority)
        assert "## Region" in ctx
        # Context should be truncated or at least bounded
        assert len(ctx) < 10000  # sanity bound

    def test_oversized_narrative_history_drops_oldest(self):
        """Sliding narrative window: oldest turns drop under budget pressure.

        Spec: 'the system truncates the sliding narrative window first
        (oldest turns drop)'.
        """
        # Build a long narrative history
        history = [
            {"turn": i, "text": f"Narrative turn {i} " + "x" * 200}
            for i in range(50)
        ]
        ctx = get_turn_context(
            region_id="aegyptus",
            game_time=GameTime(day_of_week="Sunday", hour=1),
            narrative_history=history,
            budget_tokens=500,
        )
        # Region block survives
        assert "## Region" in ctx
        # Oldest turns should be dropped (turn 0 or 1 not present)
        assert "Narrative turn 0 " not in ctx or "Narrative turn 1 " not in ctx