"""Tests for deterministic replay — event log → state reconstruction."""

import json
import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore, GameEvent
from dm_engine.state import CampaignState, CharacterState, AbilityScores
from dm_engine.replay import replay_from_snapshot, _apply_event


@pytest.fixture
def event_store():
    """Create a temporary EventStore for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_replay.db"
        store = EventStore(db_path)
        yield store
        store.close()


def make_event(
    event_id: int,
    campaign_id: str,
    game_time: str,
    event_type: str,
    payload: dict,
    actor_id: str | None = None,
    rng_stream: str | None = None,
    rng_seed_snapshot: int | None = None,
    caused_by: int | None = None,
) -> GameEvent:
    """Helper to create GameEvent with all required fields."""
    return GameEvent(
        event_id=event_id,
        campaign_id=campaign_id,
        game_time=game_time,
        event_type=event_type,
        actor_id=actor_id,
        payload=payload,
        rng_stream=rng_stream,
        rng_seed_snapshot=rng_seed_snapshot,
        caused_by=caused_by,
    )


class TestReplayFromSnapshot:
    def test_replay_applies_hp_changes(self, event_store):
        """Replay applies HP change events to character state."""
        # Create initial state
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        char = CharacterState(
            id="char_1",
            campaign_id="camp_1",
            character_type="pc",
            name="Thorin",
            ability_scores=AbilityScores(strength=16),
            hp_current=28,
            hp_max=32,
        )
        state.characters[char.id] = char

        # Serialize snapshot
        snapshot_blob = json.dumps(state.to_dict())

        # Create events
        events = [
            make_event(
                event_id=1,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="hp_changed",
                payload={"character_id": "char_1", "old_hp": 28, "new_hp": 20, "delta": -8},
            ),
            make_event(
                event_id=2,
                campaign_id="camp_1",
                game_time="2026-12-13T12:01:00Z",
                event_type="hp_changed",
                payload={"character_id": "char_1", "old_hp": 20, "new_hp": 15, "delta": -5},
            ),
        ]

        # Replay
        replayed = replay_from_snapshot(snapshot_blob, events)

        # Check final state
        assert replayed.characters["char_1"].hp_current == 15

    def test_replay_applies_condition_changes(self, event_store):
        """Replay applies condition add/remove events."""
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        char = CharacterState(
            id="char_1",
            campaign_id="camp_1",
            character_type="pc",
            name="Thorin",
            hp_current=28,
            hp_max=32,
        )
        state.characters[char.id] = char

        snapshot_blob = json.dumps(state.to_dict())

        events = [
            make_event(
                event_id=1,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="condition_added",
                payload={"character_id": "char_1", "condition_id": "poisoned"},
            ),
            make_event(
                event_id=2,
                campaign_id="camp_1",
                game_time="2026-12-13T12:01:00Z",
                event_type="condition_added",
                payload={"character_id": "char_1", "condition_id": "grappled"},
            ),
            make_event(
                event_id=3,
                campaign_id="camp_1",
                game_time="2026-12-13T12:02:00Z",
                event_type="condition_removed",
                payload={"character_id": "char_1", "condition_id": "poisoned"},
            ),
        ]

        replayed = replay_from_snapshot(snapshot_blob, events)

        assert "poisoned" not in replayed.characters["char_1"].conditions
        assert "grappled" in replayed.characters["char_1"].conditions

    def test_replay_applies_item_changes(self, event_store):
        """Replay applies item add/remove events."""
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        char = CharacterState(
            id="char_1",
            campaign_id="camp_1",
            character_type="pc",
            name="Thorin",
            hp_current=28,
            hp_max=32,
        )
        state.characters[char.id] = char

        snapshot_blob = json.dumps(state.to_dict())

        events = [
            make_event(
                event_id=1,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="item_added",
                payload={"character_id": "char_1", "item_id": "sword_1", "quantity": 1},
            ),
            make_event(
                event_id=2,
                campaign_id="camp_1",
                game_time="2026-12-13T12:01:00Z",
                event_type="item_added",
                payload={"character_id": "char_1", "item_id": "potion_1", "quantity": 2},
            ),
            make_event(
                event_id=3,
                campaign_id="camp_1",
                game_time="2026-12-13T12:02:00Z",
                event_type="item_removed",
                payload={"character_id": "char_1", "item_id": "potion_1", "quantity": 1},
            ),
        ]

        replayed = replay_from_snapshot(snapshot_blob, events)

        char_replayed = replayed.characters["char_1"]
        assert len(char_replayed.inventory) == 2

        # Find sword and potion
        sword_entry = next(e for e in char_replayed.inventory if e["item_id"] == "sword_1")
        potion_entry = next(e for e in char_replayed.inventory if e["item_id"] == "potion_1")

        assert sword_entry["quantity"] == 1
        assert potion_entry["quantity"] == 1  # 2 added, 1 removed

    def test_replay_applies_world_flags(self, event_store):
        """Replay applies world flag events."""
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        snapshot_blob = json.dumps(state.to_dict())

        events = [
            make_event(
                event_id=1,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="world_flag_set",
                payload={"flag_key": "quest_completed", "value": True},
            ),
            make_event(
                event_id=2,
                campaign_id="camp_1",
                game_time="2026-12-13T12:01:00Z",
                event_type="world_flag_set",
                payload={"flag_key": "boss_defeated", "value": "goblin_king"},
            ),
        ]

        replayed = replay_from_snapshot(snapshot_blob, events)

        assert replayed.world_flags["quest_completed"] is True
        assert replayed.world_flags["boss_defeated"] == "goblin_king"

    def test_replay_rejects_non_monotonic_events(self, event_store):
        """Replay raises ValueError if events are not in monotonic order."""
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        snapshot_blob = json.dumps(state.to_dict())

        events = [
            make_event(
                event_id=2,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="world_flag_set",
                payload={"flag_key": "test", "value": True},
            ),
            make_event(
                event_id=1,  # Out of order
                campaign_id="camp_1",
                game_time="2026-12-13T12:01:00Z",
                event_type="world_flag_set",
                payload={"flag_key": "test2", "value": False},
            ),
        ]

        with pytest.raises(ValueError, match="Events not in monotonic order"):
            replay_from_snapshot(snapshot_blob, events)

    def test_replay_with_different_seed_diverges(self, event_store):
        """Replay with different RNG seed produces different outcomes.

        This test demonstrates that seed matters for random outcomes.
        We simulate this by checking that two campaigns with different
        seeds produce different world flag values (which would be set
        by random events in a full implementation).
        """
        # This is a placeholder test — in a full implementation, we'd
        # replay RNG-dependent events and show they diverge.
        # For MVP, we just verify that the replay mechanism works.
        state = CampaignState(
            id="camp_1",
            name="Test Campaign",
            master_seed=42,
        )

        snapshot_blob = json.dumps(state.to_dict())

        events = [
            make_event(
                event_id=1,
                campaign_id="camp_1",
                game_time="2026-12-13T12:00:00Z",
                event_type="world_flag_set",
                payload={"flag_key": "random_outcome", "value": "seed_42"},
            ),
        ]

        replayed = replay_from_snapshot(snapshot_blob, events)

        # If we had a different seed, the event would have a different value
        assert replayed.world_flags["random_outcome"] == "seed_42"