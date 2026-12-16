"""Tests for location exploration state and item pickup/drop."""

import os
import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState, LocationState
from dm_engine.persistence import CampaignStore
from dm_engine.location_mutations import LocationMutator


@pytest.fixture
def exploration_env():
    """Create exploration testing environment."""
    db_path = Path(os.environ.get('TEMP', '/tmp')) / f"exploration_test_{os.getpid()}_{id(exploration_env.__name__)}.db"
    
    if db_path.exists():
        db_path.unlink()
    
    event_store = EventStore(db_path)
    store = CampaignStore(db_path, event_store)
    mutator = LocationMutator(store, event_store)

    # Create campaign with locations and items
    store.create_campaign("camp_explore", "Exploration Test Campaign", master_seed=77777)

    campaign = store.load_campaign("camp_explore")
    assert campaign is not None

    # Create location with items and NPCs
    cave = LocationState(
        id="cave",
        campaign_id="camp_explore",
        name="Dark Cave",
        description="A dark cave with treasure",
        neighbors=[],
        items_present=["torch", "gold_coins"],
        npcs_present=["goblin_1"],
        exploration_state="unexplored",
    )

    # Create character at the cave
    adventurer = CharacterState(
        id="adventurer_1",
        campaign_id="camp_explore",
        character_type="pc",
        name="Lyra Swiftblade",
        hp_current=25,
        hp_max=25,
        ac=14,
        location_id="cave",
        inventory=[
            {"item_id": "dagger", "quantity": 1},
        ],
    )

    campaign.locations[cave.id] = cave
    campaign.characters[adventurer.id] = adventurer
    store.save_campaign(campaign)

    yield {
        "event_store": event_store,
        "store": store,
        "mutator": mutator,
    }

    store.close()
    event_store.close()
    
    if db_path.exists():
        db_path.unlink()


class TestLocationExploration:
    """Test location exploration state updates."""

    def test_first_visit_marks_partially_explored(self, exploration_env):
        """First visit to unexplored location marks it partially_explored."""
        env = exploration_env
        mutator = env["mutator"]

        # Update exploration state (simulating first visit)
        loc = mutator.update_exploration_state("camp_explore", "cave")

        assert loc.exploration_state == "partially_explored"

    def test_exploration_update_when_npcs_present(self, exploration_env):
        """Location stays partially_explored if NPCs are present."""
        env = exploration_env
        mutator = env["mutator"]

        # First visit
        loc = mutator.update_exploration_state("camp_explore", "cave")
        assert loc.exploration_state == "partially_explored"

        # Second visit (NPCs still present)
        loc = mutator.update_exploration_state("camp_explore", "cave")
        assert loc.exploration_state == "partially_explored"

    def test_exploration_update_when_npcs_cleared(self, exploration_env):
        """Location becomes cleared when NPCs are removed."""
        env = exploration_env
        mutator = env["mutator"]
        store = env["store"]

        # First visit
        mutator.update_exploration_state("camp_explore", "cave")

        # Remove NPCs (simulating combat victory)
        campaign = store.load_campaign("camp_explore")
        assert campaign is not None
        cave = campaign.locations["cave"]
        cave.npcs_present = []
        store.save_campaign(campaign)

        # Second visit (no NPCs)
        loc = mutator.update_exploration_state("camp_explore", "cave")
        assert loc.exploration_state == "cleared"


class TestItemPickupDrop:
    """Test item pickup and drop between characters and locations."""

    def test_pickup_item(self, exploration_env):
        """Character can pick up item from location."""
        env = exploration_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Pick up torch
        char, loc = mutator.pickup_item("camp_explore", "adventurer_1", "cave", "torch")

        # Check character inventory
        torch_entry = next(
            (e for e in char.inventory if e["item_id"] == "torch"),
            None
        )
        assert torch_entry is not None
        assert torch_entry["quantity"] == 1

        # Check location items
        assert "torch" not in loc.items_present
        assert "gold_coins" in loc.items_present

        # Check event emitted
        events = event_store.get_events("camp_explore")
        pickup_events = [e for e in events if e.event_type == "item_picked_up"]
        assert len(pickup_events) == 1
        assert pickup_events[0].payload["item_id"] == "torch"

    def test_pickup_item_not_at_location_raises(self, exploration_env):
        """Picking up item not at location raises EntityNotFoundError."""
        from dm_engine.state import EntityNotFoundError

        env = exploration_env
        mutator = env["mutator"]

        with pytest.raises(EntityNotFoundError, match="not found"):
            mutator.pickup_item("camp_explore", "adventurer_1", "cave", "excalibur")

    def test_drop_item(self, exploration_env):
        """Character can drop item into location."""
        env = exploration_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Drop dagger
        char, loc = mutator.drop_item("camp_explore", "adventurer_1", "cave", "dagger")

        # Check character inventory
        dagger_entry = next(
            (e for e in char.inventory if e["item_id"] == "dagger"),
            None
        )
        assert dagger_entry is None

        # Check location items
        assert "dagger" in loc.items_present

        # Check event emitted
        events = event_store.get_events("camp_explore")
        drop_events = [e for e in events if e.event_type == "item_dropped"]
        assert len(drop_events) == 1
        assert drop_events[0].payload["item_id"] == "dagger"

    def test_drop_item_not_in_inventory_raises(self, exploration_env):
        """Dropping item not in inventory raises EntityNotFoundError."""
        from dm_engine.state import EntityNotFoundError

        env = exploration_env
        mutator = env["mutator"]

        with pytest.raises(EntityNotFoundError, match="not found"):
            mutator.drop_item("camp_explore", "adventurer_1", "cave", "nonexistent_item")

    def test_pickup_partial_stack(self, exploration_env):
        """Can pick up specific quantity from location."""
        env = exploration_env
        mutator = env["mutator"]

        # Note: Location items are just IDs, not quantities
        # This test verifies basic pickup works
        char, loc = mutator.pickup_item("camp_explore", "adventurer_1", "cave", "torch", 1)

        torch_count = sum(
            e["quantity"] for e in char.inventory if e["item_id"] == "torch"
        )
        assert torch_count == 1