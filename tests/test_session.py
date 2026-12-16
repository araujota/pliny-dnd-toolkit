"""Session save/load — snapshot + restart + reconstruct."""

import json
import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState, AbilityScores
from dm_engine.persistence import CampaignStore
from dm_engine.mutations import CampaignMutator


@pytest.fixture
def session_env():
    """Create a temporary environment for session testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_session.db"
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = CampaignMutator(store, event_store)

        # Create test campaign and character
        store.create_campaign("camp_1", "Test Campaign", master_seed=42)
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

        yield mutator, event_store, store
        store.close()
        event_store.close()


class TestSessionSaveLoad:
    def test_save_and_load_campaign(self, session_env):
        """Campaign state survives save/load cycle."""
        mutator, event_store, store = session_env

        # Modify state
        mutator.update_hp("camp_1", "char_1", delta=-10, source="test_damage")
        mutator.add_condition("camp_1", "char_1", "poisoned")
        mutator.add_item("camp_1", "char_1", "sword_1", quantity=1)

        # Save campaign (this happens automatically in mutations)
        # Now load it fresh
        loaded = store.load_campaign("camp_1")

        assert loaded is not None
        assert loaded.characters["char_1"].hp_current == 18  # 28 - 10
        assert "poisoned" in loaded.characters["char_1"].conditions
        assert len(loaded.characters["char_1"].inventory) == 1

    def test_snapshot_and_replay(self, session_env):
        """Snapshot + event replay reconstructs state."""
        mutator, event_store, store = session_env

        # Take a snapshot at current state
        campaign = store.load_campaign("camp_1")
        assert campaign is not None
        snapshot_blob = json.dumps(campaign.to_dict())

        # Make some changes
        mutator.update_hp("camp_1", "char_1", delta=-5, source="test_damage")
        mutator.set_world_flag("camp_1", "test_flag", "hello")

        # Get events after snapshot
        # (In a full implementation, we'd track which event_id the snapshot was taken at)
        # For MVP, we just get all events
        events = event_store.get_events("camp_1")

        # Replay from snapshot
        from dm_engine.replay import replay_from_snapshot

        replayed = replay_from_snapshot(snapshot_blob, events)

        # The replayed state should have the changes applied
        # Note: This is a simplified test — in reality, we'd filter events
        # by event_id > snapshot_event_id
        assert replayed.world_flags.get("test_flag") == "hello"

    def test_state_survives_process_restart_simulation(self, session_env):
        """State survives simulated process restart (close + reopen)."""
        mutator, event_store, store = session_env

        # Modify state
        mutator.update_hp("camp_1", "char_1", delta=-8, source="test_damage")
        mutator.set_world_flag("camp_1", "quest_started", True)

        # Simulate process restart: close and reopen
        store.close()

        # Reopen
        new_store = CampaignStore(store._db_path, event_store)
        loaded = new_store.load_campaign("camp_1")

        assert loaded is not None
        assert loaded.characters["char_1"].hp_current == 20  # 28 - 8
        assert loaded.world_flags.get("quest_started") is True

        new_store.close()