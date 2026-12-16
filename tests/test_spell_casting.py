"""Tests for spell casting mutations."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.rng import RNGService
from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState, AbilityScores
from dm_engine.persistence import CampaignStore
from dm_engine.spell_mutations import SpellMutator


@pytest.fixture
def spell_env():
    """Create spell casting test environment."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "spell_test.db"

        rng = RNGService(master_seed=12345)
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = SpellMutator(store, event_store)

        # Create campaign with a wizard character
        store.create_campaign("camp_test", "Spell Test Campaign", master_seed=12345)

        wizard = CharacterState(
            id="wizard_1",
            campaign_id="camp_test",
            character_type="pc",
            name="Elara Starweaver",
            ability_scores=AbilityScores(intelligence=16),
            hp_current=20,
            hp_max=20,
            ac=12,
            spell_slots={1: (3, 3), 2: (2, 2)},  # 3 1st-level, 2 2nd-level
        )

        campaign = store.load_campaign("camp_test")
        assert campaign is not None
        campaign.characters[wizard.id] = wizard
        store.save_campaign(campaign)

        yield {
            "rng": rng,
            "event_store": event_store,
            "store": store,
            "mutator": mutator,
        }

        store.close()
        event_store.close()


class TestSpellSlotExpenditure:
    """Test spell slot expenditure mechanics."""

    def test_successful_slot_expenditure(self, spell_env):
        """Casting a spell decrements the slot and emits event."""
        env = spell_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Cast 1st-level spell
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "magic_missile")

        # Check slot decremented
        campaign = env["store"].load_campaign("camp_test")
        assert campaign is not None
        wizard = campaign.characters["wizard_1"]
        assert wizard.spell_slots[1] == (2, 3)  # 2 of 3 remaining

        # Check event emitted
        events = event_store.get_events("camp_test")
        expend_events = [e for e in events if e.event_type == "spell_slot_expend"]
        assert len(expend_events) == 1
        assert expend_events[0].payload["spell_level"] == 1
        assert expend_events[0].payload["slots_remaining"] == 2

    def test_multiple_expenditures(self, spell_env):
        """Multiple casts decrement slots correctly."""
        env = spell_env
        mutator = env["mutator"]

        # Cast three 1st-level spells
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "magic_missile")
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "shield")
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "cure_wounds")

        campaign = env["store"].load_campaign("camp_test")
        assert campaign is not None
        wizard = campaign.characters["wizard_1"]
        assert wizard.spell_slots[1] == (0, 3)  # All 1st-level slots used

    def test_casting_with_no_slots_raises(self, spell_env):
        """Attempting to cast with no slots remaining raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = spell_env
        mutator = env["mutator"]

        # Use all 2nd-level slots
        mutator.expend_spell_slot("camp_test", "wizard_1", 2, "misty_step")
        mutator.expend_spell_slot("camp_test", "wizard_1", 2, "mirror_image")

        # Attempt to cast another 2nd-level spell
        with pytest.raises(RuleViolationError, match="no spell slots remaining at level 2"):
            mutator.expend_spell_slot("camp_test", "wizard_1", 2, "web")

        # Verify no event emitted for failed cast
        events = env["event_store"].get_events("camp_test")
        expend_events = [e for e in events if e.event_type == "spell_slot_expend"]
        assert len(expend_events) == 2  # Only the two successful casts

    def test_casting_invalid_level_raises(self, spell_env):
        """Attempting to cast at a level with no slots defined raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = spell_env
        mutator = env["mutator"]

        # Wizard has no 3rd-level slots
        with pytest.raises(RuleViolationError, match="no spell slots at level 3"):
            mutator.expend_spell_slot("camp_test", "wizard_1", 3, "fireball")


class TestLongRestSlotRecovery:
    """Test spell slot recovery on long rest."""

    def test_long_rest_restores_all_slots(self, spell_env):
        """Long rest restores all spell slots to maximum."""
        env = spell_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Use some slots
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "magic_missile")
        mutator.expend_spell_slot("camp_test", "wizard_1", 1, "shield")
        mutator.expend_spell_slot("camp_test", "wizard_1", 2, "misty_step")

        # Long rest
        mutator.restore_spell_slots_long_rest("camp_test", "wizard_1")

        # Check all slots restored
        campaign = env["store"].load_campaign("camp_test")
        assert campaign is not None
        wizard = campaign.characters["wizard_1"]
        assert wizard.spell_slots[1] == (3, 3)  # Full 1st-level
        assert wizard.spell_slots[2] == (2, 2)  # Full 2nd-level

        # Check event emitted
        events = event_store.get_events("camp_test")
        restore_events = [e for e in events if e.event_type == "spell_slots_restored"]
        assert len(restore_events) == 1
        assert restore_events[0].payload["rest_type"] == "long_rest"


class TestWarlockShortRest:
    """Test Warlock Pact Magic short rest recovery."""

    def test_warlock_short_rest_recovers_pact_magic(self, spell_env):
        """Warlock recovers Pact Magic slots on short rest."""
        env = spell_env
        mutator = env["mutator"]
        store = env["store"]
        event_store = env["event_store"]

        # Add a warlock character with Pact Magic (level 0 convention)
        campaign = store.load_campaign("camp_test")
        assert campaign is not None

        warlock = CharacterState(
            id="warlock_1",
            campaign_id="camp_test",
            character_type="pc",
            name="Zarah the Fiend-Touched",
            ability_scores=AbilityScores(charisma=16),
            hp_current=30,
            hp_max=30,
            ac=15,
            spell_slots={0: (2, 2)},  # Pact Magic: 2 slots
        )
        campaign.characters[warlock.id] = warlock
        store.save_campaign(campaign)

        # Use Pact Magic slots
        mutator.expend_spell_slot("camp_test", "warlock_1", 0, "hex")
        mutator.expend_spell_slot("camp_test", "warlock_1", 0, "armor_of_agathys")

        campaign = store.load_campaign("camp_test")
        assert campaign is not None
        warlock = campaign.characters["warlock_1"]
        assert warlock.spell_slots[0] == (0, 2)  # Both slots used

        # Short rest
        mutator.restore_warlock_slots_short_rest("camp_test", "warlock_1")

        # Check Pact Magic restored
        campaign = store.load_campaign("camp_test")
        assert campaign is not None
        warlock = campaign.characters["warlock_1"]
        assert warlock.spell_slots[0] == (2, 2)  # Full Pact Magic

        # Check event emitted
        events = event_store.get_events("camp_test")
        recover_events = [
            e for e in events
            if e.event_type == "spell_slots_recovered" and e.payload.get("slot_type") == "pact_magic"
        ]
        assert len(recover_events) == 1
        assert recover_events[0].payload["rest_type"] == "short_rest"

    def test_non_warlock_short_rest_raises(self, spell_env):
        """Non-warlock attempting short rest recovery raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = spell_env
        mutator = env["mutator"]

        # Wizard doesn't have Pact Magic (level 0 slots)
        with pytest.raises(RuleViolationError, match="does not have Pact Magic slots"):
            mutator.restore_warlock_slots_short_rest("camp_test", "wizard_1")