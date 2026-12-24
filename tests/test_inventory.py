"""Tests for inventory transfer mechanics."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState
from dm_engine.persistence import CampaignStore
from dm_engine.inventory_mutations import InventoryMutator


@pytest.fixture
def inventory_env():
    """Create inventory testing environment."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "inventory_test.db"

        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = InventoryMutator(store, event_store)

        # Create campaign with two characters
        store.create_campaign("camp_inv", "Inventory Test Campaign", master_seed=12321)

        campaign = store.load_campaign("camp_inv")
        assert campaign is not None

        # Fighter with potions
        fighter = CharacterState(
            id="fighter_1",
            campaign_id="camp_inv",
            character_type="pc",
            name="Thorin Ironforge",
            hp_current=30,
            hp_max=30,
            ac=18,
            inventory=[
                {"item_id": "potion_of_healing", "quantity": 3},
                {"item_id": "longsword", "quantity": 1},
            ],
        )

        # Wizard with scrolls
        wizard = CharacterState(
            id="wizard_1",
            campaign_id="camp_inv",
            character_type="pc",
            name="Elara Starweaver",
            hp_current=20,
            hp_max=20,
            ac=12,
            inventory=[
                {"item_id": "scroll_of_protection", "quantity": 2},
                {"item_id": "dagger", "quantity": 1},
            ],
        )

        campaign.characters[fighter.id] = fighter
        campaign.characters[wizard.id] = wizard
        store.save_campaign(campaign)

        yield {
            "event_store": event_store,
            "store": store,
            "mutator": mutator,
        }

        store.close()
        event_store.close()


class TestItemTransfer:
    """Test atomic item transfer between characters."""

    def test_transfer_entire_stack(self, inventory_env):
        """Transferring entire stack moves all items."""
        env = inventory_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Transfer all 3 potions from fighter to wizard
        from_char, to_char = mutator.transfer_item(
            "camp_inv", "fighter_1", "wizard_1", "potion_of_healing", 3
        )

        # Check fighter inventory (potion removed)
        assert len(from_char.inventory) == 1  # Only longsword left
        assert all(entry["item_id"] != "potion_of_healing" for entry in from_char.inventory)

        # Check wizard inventory (potion added)
        potion_entry = next(
            (e for e in to_char.inventory if e["item_id"] == "potion_of_healing"),
            None
        )
        assert potion_entry is not None
        assert potion_entry["quantity"] == 3

        # Check event emitted
        events = event_store.get_events("camp_inv")
        transfer_events = [e for e in events if e.event_type == "item_transferred"]
        assert len(transfer_events) == 1
        assert transfer_events[0].payload["quantity"] == 3

    def test_transfer_partial_stack(self, inventory_env):
        """Transferring partial quantity leaves remainder."""
        env = inventory_env
        mutator = env["mutator"]

        # Transfer 2 potions, leaving 1
        from_char, to_char = mutator.transfer_item(
            "camp_inv", "fighter_1", "wizard_1", "potion_of_healing", 2
        )

        # Check fighter inventory
        potion_entry = next(
            (e for e in from_char.inventory if e["item_id"] == "potion_of_healing"),
            None
        )
        assert potion_entry is not None
        assert potion_entry["quantity"] == 1

        # Check wizard inventory
        potion_entry = next(
            (e for e in to_char.inventory if e["item_id"] == "potion_of_healing"),
            None
        )
        assert potion_entry is not None
        assert potion_entry["quantity"] == 2

    def test_transfer_to_existing_stack(self, inventory_env):
        """Transferring to an existing stack increments quantity."""
        env = inventory_env
        mutator = env["mutator"]
        store = env["store"]

        # First, add a potion to wizard's inventory
        campaign = store.load_campaign("camp_inv")
        assert campaign is not None
        wizard = campaign.characters["wizard_1"]
        wizard.inventory.append({"item_id": "potion_of_healing", "quantity": 1})
        store.save_campaign(campaign)

        # Transfer 2 more potions
        from_char, to_char = mutator.transfer_item(
            "camp_inv", "fighter_1", "wizard_1", "potion_of_healing", 2
        )

        # Check wizard's stack incremented
        potion_entry = next(
            (e for e in to_char.inventory if e["item_id"] == "potion_of_healing"),
            None
        )
        assert potion_entry is not None
        assert potion_entry["quantity"] == 3  # 1 + 2

    def test_transfer_insufficient_quantity_raises(self, inventory_env):
        """Transferring more than available raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = inventory_env
        mutator = env["mutator"]

        # Try to transfer 5 potions when only 3 exist
        with pytest.raises(RuleViolationError, match="Insufficient quantity"):
            mutator.transfer_item("camp_inv", "fighter_1", "wizard_1", "potion_of_healing", 5)

    def test_transfer_nonexistent_item_raises(self, inventory_env):
        """Transferring nonexistent item raises EntityNotFoundError."""
        from dm_engine.state import EntityNotFoundError

        env = inventory_env
        mutator = env["mutator"]

        with pytest.raises(EntityNotFoundError, match="not found"):
            mutator.transfer_item("camp_inv", "fighter_1", "wizard_1", "excalibur", 1)

    def test_transfer_to_nonexistent_character_raises(self, inventory_env):
        """Transferring to nonexistent character raises EntityNotFoundError."""
        from dm_engine.state import EntityNotFoundError

        env = inventory_env
        mutator = env["mutator"]

        with pytest.raises(EntityNotFoundError, match="not found"):
            mutator.transfer_item("camp_inv", "fighter_1", "ghost_1", "potion_of_healing", 1)


class TestInventoryQueries:
    """Test inventory query operations."""

    def test_get_inventory(self, inventory_env):
        """Can retrieve character inventory."""
        env = inventory_env
        mutator = env["mutator"]

        inv = mutator.get_inventory("camp_inv", "fighter_1")
        assert len(inv) == 2
        item_ids = [entry["item_id"] for entry in inv]
        assert "potion_of_healing" in item_ids
        assert "longsword" in item_ids

def test_negative_and_self_transfer_do_not_mutate(inventory_env):
    from dm_engine.state import RuleViolationError
    mutator = inventory_env["mutator"]
    initial = mutator.get_inventory("camp_inv", "fighter_1")
    for target, quantity in (("wizard_1", -2), ("wizard_1", 0), ("fighter_1", 1)):
        with pytest.raises(RuleViolationError):
            mutator.transfer_item("camp_inv", "fighter_1", target, "potion_of_healing", quantity)
    assert mutator.get_inventory("camp_inv", "fighter_1") == initial
    assert not [e for e in inventory_env["event_store"].get_events("camp_inv")
                if e.event_type == "item_transferred"]
