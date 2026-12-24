"""Tests for combat engine — encounter lifecycle and turn management."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.rng import RNGService
from dm_engine.events import EventStore
from dm_engine.combat import CombatEngine, CombatantState, EncounterState
from dm_engine.state import EntityNotFoundError


@pytest.fixture
def combat_engine():
    """Create a CombatEngine with seeded RNG and event store."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_combat.db"
        event_store = EventStore(db_path)
        rng = RNGService(master_seed=42)
        engine = CombatEngine(rng, event_store)

        yield engine, event_store
        event_store.close()


class TestCombatStart:
    def test_start_combat_rolls_initiative(self, combat_engine):
        """start_combat rolls initiative from the RNG stream."""
        engine, event_store = combat_engine

        encounter = engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc", "dex_modifier": 2, "hp_at_start": 28},
                {"character_id": "char_2", "side": "pc", "dex_modifier": 1, "hp_at_start": 24},
                {"character_id": "goblin_1", "side": "npc", "dex_modifier": 2, "hp_at_start": 7},
            ],
        )

        assert encounter.id == "enc_1"
        assert encounter.campaign_id == "camp_1"
        assert len(encounter.combatants) == 3
        assert all(c.initiative >= 1 and c.initiative <= 20 for c in encounter.combatants)

    def test_initiative_is_deterministic(self, combat_engine):
        """Same seed produces same initiative order."""
        engine, event_store = combat_engine

        specs = [
            {"character_id": "char_1", "side": "pc", "dex_modifier": 2},
            {"character_id": "char_2", "side": "pc", "dex_modifier": 1},
        ]

        enc1 = engine.start_combat("enc_1", "camp_1", specs)
        order1 = [c.character_id for c in enc1.combatants]

        # Reset engine with same seed
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test_combat2.db"
            event_store2 = EventStore(db_path)
            rng2 = RNGService(master_seed=42)
            engine2 = CombatEngine(rng2, event_store2)

            enc2 = engine2.start_combat("enc_1", "camp_1", specs)
            order2 = [c.character_id for c in enc2.combatants]

            event_store2.close()

        assert order1 == order2

    def test_initiative_sorted_descending(self, combat_engine):
        """Combatants are sorted by initiative (descending)."""
        engine, event_store = combat_engine

        encounter = engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc", "dex_modifier": 2},
                {"character_id": "char_2", "side": "pc", "dex_modifier": 1},
                {"character_id": "goblin_1", "side": "npc", "dex_modifier": 2},
            ],
        )

        # Check that initiative is sorted descending (by initiative + dex_modifier)
        inits = [(c.initiative + c.dex_modifier, c.initiative) for c in encounter.combatants]
        for i in range(len(inits) - 1):
            assert inits[i] >= inits[i + 1]

    def test_start_combat_emits_event(self, combat_engine):
        """start_combat emits a combat_started event."""
        engine, event_store = combat_engine

        engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
            ],
        )

        events = event_store.get_events("camp_1")
        combat_events = [e for e in events if e.event_type == "combat_started"]

        assert len(combat_events) == 1
        assert combat_events[0].payload["encounter_id"] == "enc_1"
        assert combat_events[0].payload["combatant_count"] == 1


class TestTurnAdvancement:
    def test_advance_turn_moves_to_next_combatant(self, combat_engine):
        """advance_turn moves to the next combatant."""
        engine, event_store = combat_engine

        encounter = engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
                {"character_id": "char_2", "side": "pc"},
            ],
        )

        # First combatant is char_1 (index 0)
        assert encounter.current_combatant.character_id == encounter.combatants[0].character_id

        # Advance turn
        next_combatant = engine.advance_turn("enc_1")

        # Should be on second combatant
        assert encounter.current_turn_index == 1
        assert next_combatant.character_id == encounter.combatants[1].character_id

    def test_advance_turn_wraps_to_next_round(self, combat_engine):
        """advance_turn wraps to next round when list is exhausted."""
        engine, event_store = combat_engine

        encounter = engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
                {"character_id": "char_2", "side": "pc"},
            ],
        )

        # Start at turn 0
        assert encounter.current_round == 1
        assert encounter.current_turn_index == 0

        # Advance through all combatants
        engine.advance_turn("enc_1")  # turn 1
        engine.advance_turn("enc_1")  # should wrap to round 2, turn 0

        assert encounter.current_round == 2
        assert encounter.current_turn_index == 0

    def test_advance_turn_emits_round_end_event(self, combat_engine):
        """advance_turn emits combat_round_end when round completes."""
        engine, event_store = combat_engine

        engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
            ],
        )

        # Advance through the round
        engine.advance_turn("enc_1")

        events = event_store.get_events("camp_1")
        round_events = [e for e in events if e.event_type == "combat_round_end"]

        assert len(round_events) == 1
        assert round_events[0].payload["round"] == 1

    def test_advance_turn_nonexistent_encounter_raises(self, combat_engine):
        """advance_turn raises EntityNotFoundError for nonexistent encounter."""
        engine, event_store = combat_engine

        with pytest.raises(EntityNotFoundError):
            engine.advance_turn("nonexistent")


class TestEncounterEnd:
    def test_end_combat_sets_status_completed(self, combat_engine):
        """end_combat sets encounter status to completed."""
        engine, event_store = combat_engine

        encounter = engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
            ],
        )

        assert encounter.status == "active"

        engine.end_combat("enc_1")

        assert encounter.status == "completed"

    def test_end_combat_emits_event(self, combat_engine):
        """end_combat emits a combat_ended event."""
        engine, event_store = combat_engine

        engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
            ],
        )

        engine.end_combat("enc_1")

        events = event_store.get_events("camp_1")
        end_events = [e for e in events if e.event_type == "combat_ended"]

        assert len(end_events) == 1
        assert end_events[0].payload["encounter_id"] == "enc_1"

    def test_mark_defeated_all_npcs_ends_combat(self, combat_engine):
        """Marking all NPCs defeated ends the encounter."""
        engine, event_store = combat_engine

        engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
                {"character_id": "goblin_1", "side": "npc"},
            ],
        )

        engine.mark_defeated("enc_1", "goblin_1")

        encounter = engine.get_encounter("enc_1")
        assert encounter.status == "completed"

    def test_mark_defeated_all_pcs_ends_combat(self, combat_engine):
        """Marking all PCs defeated ends the encounter."""
        engine, event_store = combat_engine

        engine.start_combat(
            encounter_id="enc_1",
            campaign_id="camp_1",
            combatant_specs=[
                {"character_id": "char_1", "side": "pc"},
                {"character_id": "goblin_1", "side": "npc"},
            ],
        )

        engine.mark_defeated("enc_1", "char_1")

        encounter = engine.get_encounter("enc_1")
        assert encounter.status == "completed"

    def test_end_combat_nonexistent_encounter_raises(self, combat_engine):
        """end_combat raises EntityNotFoundError for nonexistent encounter."""
        engine, event_store = combat_engine

        with pytest.raises(EntityNotFoundError):
            engine.end_combat("nonexistent")

def test_defeated_combatants_do_not_receive_turns(combat_engine):
    engine, event_store = combat_engine
    encounter = engine.start_combat("enc", "camp", [
        {"character_id": "pc", "side": "pc"},
        {"character_id": "npc1", "side": "npc"},
        {"character_id": "npc2", "side": "npc"},
    ])
    engine.mark_defeated("enc", "npc1")
    for _ in range(6):
        assert engine.advance_turn("enc").character_id != "npc1"
    with pytest.raises(EntityNotFoundError):
        engine.mark_defeated("enc", "unknown")
    engine.mark_defeated("enc", "npc2")
    assert engine.advance_turn("enc") is None
    engine.end_combat("enc")
    assert len([e for e in event_store.get_events("camp") if e.event_type == "combat_ended"]) == 1
