"""Tests for location movement and adjacency."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState, LocationState
from dm_engine.persistence import CampaignStore
from dm_engine.location_mutations import LocationMutator


@pytest.fixture
def location_env():
    """Create location testing environment."""
    # Use a path we control, not tempfile.TemporaryDirectory context manager
    import os
    db_path = Path(os.environ.get('TEMP', '/tmp')) / f"location_test_{os.getpid()}_{id(location_env.__name__)}.db"
    
    # Clean up any stale file from previous runs
    if db_path.exists():
        db_path.unlink()
    
    event_store = EventStore(db_path)
    store = CampaignStore(db_path, event_store)
    mutator = LocationMutator(store, event_store)

    # Create campaign with locations
    store.create_campaign("camp_loc", "Location Test Campaign", master_seed=99999)

    campaign = store.load_campaign("camp_loc")
    assert campaign is not None

    # Create a simple location graph: tavern -> market -> castle
    tavern = LocationState(
        id="tavern",
        campaign_id="camp_loc",
        name="The Prancing Pony",
        description="A cozy tavern",
        neighbors=["market"],
    )

    market = LocationState(
        id="market",
        campaign_id="camp_loc",
        name="Market Square",
        description="Bustling marketplace",
        neighbors=["tavern", "castle"],
    )

    castle = LocationState(
        id="castle",
        campaign_id="camp_loc",
        name="The Castle",
        description="A foreboding fortress",
        neighbors=["market"],
    )

    campaign.locations["tavern"] = tavern
    campaign.locations["market"] = market
    campaign.locations["castle"] = castle

    # Create a character at the tavern
    hero = CharacterState(
        id="hero_1",
        campaign_id="camp_loc",
        character_type="pc",
        name="Aria Shadowstep",
        hp_current=25,
        hp_max=25,
        ac=14,
        location_id="tavern",
    )
    campaign.characters[hero.id] = hero

    store.save_campaign(campaign)

    yield {
        "event_store": event_store,
        "store": store,
        "mutator": mutator,
    }

    # Close connections to release file locks
    store.close()
    event_store.close()
    
    # Now safe to delete the database file
    if db_path.exists():
        db_path.unlink()


class TestLocationMovement:
    """Test character movement between locations."""

    def test_move_to_adjacent_location(self, location_env):
        """Moving to an adjacent location succeeds."""
        env = location_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Move from tavern to market
        mutator.move_character("camp_loc", "hero_1", "market")

        # Verify location updated
        campaign = env["store"].load_campaign("camp_loc")
        assert campaign is not None
        hero = campaign.characters["hero_1"]
        assert hero.location_id == "market"

        # Check event emitted
        events = event_store.get_events("camp_loc")
        move_events = [e for e in events if e.event_type == "character_moved"]
        assert len(move_events) == 1
        assert move_events[0].payload["from_location"] == "tavern"
        assert move_events[0].payload["to_location"] == "market"

    def test_move_to_non_adjacent_location_raises(self, location_env):
        """Moving to a non-adjacent location raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = location_env
        mutator = env["mutator"]

        # Try to move from tavern to castle (not adjacent)
        with pytest.raises(RuleViolationError, match="not adjacent"):
            mutator.move_character("camp_loc", "hero_1", "castle")

    def test_move_without_current_location_raises(self, location_env):
        """Moving a character with no current location raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = location_env
        mutator = env["mutator"]
        store = env["store"]

        # Add a character with no location
        campaign = store.load_campaign("camp_loc")
        assert campaign is not None

        wanderer = CharacterState(
            id="wanderer_1",
            campaign_id="camp_loc",
            character_type="pc",
            name="Lost Wanderer",
            hp_current=10,
            hp_max=10,
            ac=10,
            location_id=None,  # No location
        )
        campaign.characters[wanderer.id] = wanderer
        store.save_campaign(campaign)

        with pytest.raises(RuleViolationError, match="not at any location"):
            mutator.move_character("camp_loc", "wanderer_1", "market")

    def test_move_to_nonexistent_location_raises(self, location_env):
        """Moving to a nonexistent location raises EntityNotFoundError."""
        from dm_engine.state import EntityNotFoundError

        env = location_env
        mutator = env["mutator"]

        with pytest.raises(EntityNotFoundError, match="not found"):
            mutator.move_character("camp_loc", "hero_1", "dungeon")


class TestLocationConnections:
    """Test location adjacency graph management."""

    def test_add_connection(self, location_env):
        """Adding a connection updates both locations."""
        env = location_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Connect tavern and castle (currently not connected)
        mutator.add_connection("camp_loc", "tavern", "castle")

        # Check both locations updated
        campaign = env["store"].load_campaign("camp_loc")
        assert campaign is not None

        tavern = campaign.locations["tavern"]
        castle = campaign.locations["castle"]

        assert "castle" in tavern.neighbors
        assert "tavern" in castle.neighbors

        # Check event emitted
        events = event_store.get_events("camp_loc")
        conn_events = [e for e in events if e.event_type == "location_connection_added"]
        assert len(conn_events) == 1
        assert conn_events[0].payload["connected_to"] == "castle"

    def test_add_duplicate_connection_raises(self, location_env):
        """Adding an existing connection raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = location_env
        mutator = env["mutator"]

        # tavern and market are already connected
        with pytest.raises(RuleViolationError, match="already connected"):
            mutator.add_connection("camp_loc", "tavern", "market")

    def test_get_adjacent_locations(self, location_env):
        """Can retrieve adjacent locations."""
        env = location_env
        mutator = env["mutator"]

        # Check tavern adjacents
        adj = mutator.get_adjacent_locations("camp_loc", "tavern")
        assert "market" in adj
        assert len(adj) == 1

        # Check market adjacents
        adj = mutator.get_adjacent_locations("camp_loc", "market")
        assert "tavern" in adj
        assert "castle" in adj
        assert len(adj) == 2


class TestLocationQueries:
    """Test location-based queries."""

    def test_get_characters_at_location(self, location_env):
        """Can query characters at a specific location."""
        env = location_env
        mutator = env["mutator"]
        store = env["store"]

        # Add a second character at the tavern
        campaign = store.load_campaign("camp_loc")
        assert campaign is not None

        companion = CharacterState(
            id="companion_1",
            campaign_id="camp_loc",
            character_type="pc",
            name="Brom the Brave",
            hp_current=30,
            hp_max=30,
            ac=16,
            location_id="tavern",
        )
        campaign.characters[companion.id] = companion
        store.save_campaign(campaign)

        # Query characters at tavern
        chars = mutator.get_characters_at_location("camp_loc", "tavern")
        assert len(chars) == 2
        char_ids = [c.id for c in chars]
        assert "hero_1" in char_ids
        assert "companion_1" in char_ids

        # Move hero to market
        mutator.move_character("camp_loc", "hero_1", "market")

        # Re-query
        chars = mutator.get_characters_at_location("camp_loc", "tavern")
        assert len(chars) == 1
        assert chars[0].id == "companion_1"