"""Tests for campaign mutations and event emission."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.state import CharacterState, AbilityScores, EntityNotFoundError, RuleViolationError
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore
from dm_engine.mutations import CampaignMutator


@pytest.fixture
def mutator():
    """Create a temporary CampaignMutator for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_mutations.db"
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = CampaignMutator(store, event_store)

        # Create test campaign and character
        store.create_campaign("camp_1", "Test Campaign")
        char = CharacterState(
            id="char_1",
            campaign_id="camp_1",
            character_type="pc",
            name="Thorin",
            ability_scores=AbilityScores(strength=16),
            hp_current=28,
            hp_max=32,
            ac=18,
        )
        campaign = store.load_campaign("camp_1")
        assert campaign is not None
        campaign.characters[char.id] = char
        store.save_campaign(campaign)

        yield mutator, event_store
        store.close()
        event_store.close()


class TestHPMutations:
    def test_update_hp_emits_event(self, mutator):
        """update_hp emits an hp_changed event."""
        mutator, event_store = mutator

        char = mutator.update_hp("camp_1", "char_1", delta=-5, source="test_damage")

        assert char.hp_current == 23  # 28 - 5

        events = event_store.get_events("camp_1")
        hp_events = [e for e in events if e.event_type == "hp_changed"]

        assert len(hp_events) == 1
        assert hp_events[0].payload["delta"] == -5
        assert hp_events[0].payload["old_hp"] == 28
        assert hp_events[0].payload["new_hp"] == 23

    def test_update_hp_capped_at_max(self, mutator):
        """HP cannot exceed maximum."""
        mutator, event_store = mutator

        char = mutator.update_hp("camp_1", "char_1", delta=10, source="test_heal")

        assert char.hp_current == 32  # Capped at hp_max

    def test_update_hp_floored_at_zero(self, mutator):
        """HP cannot go below zero."""
        mutator, event_store = mutator

        char = mutator.update_hp("camp_1", "char_1", delta=-50, source="test_damage")

        assert char.hp_current == 0

    def test_update_hp_nonexistent_character_raises(self, mutator):
        """Updating HP of nonexistent character raises EntityNotFoundError."""
        mutator, event_store = mutator

        with pytest.raises(EntityNotFoundError):
            mutator.update_hp("camp_1", "nonexistent", delta=-5, source="test")


class TestConditionMutations:
    def test_add_condition_emits_event(self, mutator):
        """add_condition emits a condition_added event."""
        mutator, event_store = mutator

        char = mutator.add_condition("camp_1", "char_1", "poisoned", duration_hours=1)

        assert "poisoned" in char.conditions

        events = event_store.get_events("camp_1")
        cond_events = [e for e in events if e.event_type == "condition_added"]

        assert len(cond_events) == 1
        assert cond_events[0].payload["condition_id"] == "poisoned"

    def test_add_duplicate_condition_raises(self, mutator):
        """Adding a duplicate condition raises RuleViolationError."""
        mutator, event_store = mutator

        mutator.add_condition("camp_1", "char_1", "poisoned")

        with pytest.raises(RuleViolationError):
            mutator.add_condition("camp_1", "char_1", "poisoned")

    def test_remove_condition_emits_event(self, mutator):
        """remove_condition emits a condition_removed event."""
        mutator, event_store = mutator

        mutator.add_condition("camp_1", "char_1", "poisoned")
        char = mutator.remove_condition("camp_1", "char_1", "poisoned")

        assert "poisoned" not in char.conditions

        events = event_store.get_events("camp_1")
        cond_events = [e for e in events if e.event_type == "condition_removed"]

        assert len(cond_events) == 1

    def test_remove_nonexistent_condition_raises(self, mutator):
        """Removing a condition that doesn't exist raises RuleViolationError."""
        mutator, event_store = mutator

        with pytest.raises(RuleViolationError):
            mutator.remove_condition("camp_1", "char_1", "poisoned")


class TestItemMutations:
    def test_add_item_emits_event(self, mutator):
        """add_item emits an item_added event."""
        mutator, event_store = mutator

        char = mutator.add_item("camp_1", "char_1", "sword_1", quantity=1)

        assert len(char.inventory) == 1
        assert char.inventory[0]["item_id"] == "sword_1"
        assert char.inventory[0]["quantity"] == 1

        events = event_store.get_events("camp_1")
        item_events = [e for e in events if e.event_type == "item_added"]

        assert len(item_events) == 1

    def test_add_existing_item_increments_quantity(self, mutator):
        """Adding an item already in inventory increments quantity."""
        mutator, event_store = mutator

        mutator.add_item("camp_1", "char_1", "potion_1", quantity=1)
        char = mutator.add_item("camp_1", "char_1", "potion_1", quantity=2)

        assert len(char.inventory) == 1
        assert char.inventory[0]["quantity"] == 3

    def test_remove_item_emits_event(self, mutator):
        """remove_item emits an item_removed event."""
        mutator, event_store = mutator

        mutator.add_item("camp_1", "char_1", "sword_1", quantity=1)
        char = mutator.remove_item("camp_1", "char_1", "sword_1", quantity=1)

        assert len(char.inventory) == 0

        events = event_store.get_events("camp_1")
        item_events = [e for e in events if e.event_type == "item_removed"]

        assert len(item_events) == 1

    def test_remove_nonexistent_item_raises(self, mutator):
        """Removing an item not in inventory raises EntityNotFoundError."""
        mutator, event_store = mutator

        with pytest.raises(EntityNotFoundError):
            mutator.remove_item("camp_1", "char_1", "nonexistent", quantity=1)


class TestWorldFlagMutations:
    def test_set_world_flag_emits_event(self, mutator):
        """set_world_flag emits a world_flag_set event."""
        mutator, event_store = mutator

        mutator.set_world_flag("camp_1", "quest_completed", True)

        events = event_store.get_events("camp_1")
        flag_events = [e for e in events if e.event_type == "world_flag_set"]

        assert len(flag_events) == 1
        assert flag_events[0].payload["flag_key"] == "quest_completed"
        assert flag_events[0].payload["value"] is True

    def test_get_world_flag(self, mutator):
        """get_world_flag retrieves the flag value."""
        mutator, event_store = mutator

        mutator.set_world_flag("camp_1", "test_flag", "hello")
        value = mutator.get_world_flag("camp_1", "test_flag")

        assert value == "hello"

    def test_get_nonexistent_flag_returns_none(self, mutator):
        """get_world_flag returns None for nonexistent flag."""
        mutator, event_store = mutator

        value = mutator.get_world_flag("camp_1", "nonexistent")

        assert value is None

def test_inventory_requires_positive_quantity_and_sufficient_stock(mutator):
    m, _ = mutator
    m.add_item("camp_1", "char_1", "torch", 2)
    with pytest.raises(RuleViolationError):
        m.remove_item("camp_1", "char_1", "torch", 3)
    with pytest.raises(RuleViolationError):
        m.add_item("camp_1", "char_1", "torch", -1)
    with pytest.raises(RuleViolationError):
        m.remove_item("camp_1", "char_1", "torch", -1)
    assert m._get_character("camp_1", "char_1").inventory == [{"item_id": "torch", "quantity": 2}]
