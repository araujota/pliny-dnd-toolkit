"""Tests for the event store."""

import json
import sqlite3
import tempfile
from pathlib import Path

import pytest

from dm_engine.events import EventStore, GameEvent


@pytest.fixture
def event_store():
    """Create a temporary EventStore for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_events.db"
        store = EventStore(db_path)
        yield store
        store.close()


class TestEventStoreAppend:
    def test_append_returns_game_event(self, event_store):
        """Append returns a GameEvent with correct fields."""
        event = event_store.append(
            campaign_id="camp_1",
            game_time="2026-12-13T12:00:00Z",
            event_type="test_event",
            payload={"key": "value"},
        )

        assert isinstance(event, GameEvent)
        assert event.event_id > 0
        assert event.campaign_id == "camp_1"
        assert event.event_type == "test_event"
        assert event.payload == {"key": "value"}

    def test_events_are_monotonic(self, event_store):
        """Event IDs are strictly increasing."""
        event1 = event_store.append("camp_1", "2026-12-13T12:00:00Z", "event_a", {})
        event2 = event_store.append("camp_1", "2026-12-13T12:01:00Z", "event_b", {})
        event3 = event_store.append("camp_1", "2026-12-13T12:02:00Z", "event_c", {})

        assert event1.event_id < event2.event_id < event3.event_id

    def test_events_are_isolated_by_campaign(self, event_store):
        """Events from different campaigns don't interfere."""
        event_store.append("camp_1", "2026-12-13T12:00:00Z", "event_a", {})
        event_store.append("camp_2", "2026-12-13T12:00:00Z", "event_b", {})

        camp1_events = event_store.get_events("camp_1")
        camp2_events = event_store.get_events("camp_2")

        assert len(camp1_events) == 1
        assert len(camp2_events) == 1
        assert camp1_events[0].event_type == "event_a"
        assert camp2_events[0].event_type == "event_b"

    def test_payload_is_canonical_json(self, event_store):
        """Payload is stored as canonical JSON (sort_keys=True)."""
        # Payload with keys in non-alphabetical order
        event = event_store.append(
            "camp_1",
            "2026-12-13T12:00:00Z",
            "test",
            {"zebra": 1, "apple": 2},
        )

        # Retrieve raw payload from DB
        row = event_store._conn.execute(
            "SELECT payload FROM events WHERE event_id = ?",
            (event.event_id,),
        ).fetchone()

        # Should be sorted
        payload_json = row["payload"]
        assert payload_json.index("apple") < payload_json.index("zebra")


class TestEventStoreQuery:
    def test_get_events_returns_chronological_order(self, event_store):
        """Events are returned in event_id order."""
        for i in range(5):
            event_store.append("camp_1", f"2026-12-13T12:0{i}:00Z", f"event_{i}", {})

        events = event_store.get_events("camp_1")

        assert len(events) == 5
        assert [e.event_id for e in events] == sorted([e.event_id for e in events])

    def test_get_events_after_event_id(self, event_store):
        """Can filter events after a given event_id."""
        event1 = event_store.append("camp_1", "2026-12-13T12:00:00Z", "event_a", {})
        event2 = event_store.append("camp_1", "2026-12-13T12:01:00Z", "event_b", {})
        event3 = event_store.append("camp_1", "2026-12-13T12:02:00Z", "event_c", {})

        events = event_store.get_events("camp_1", after_event_id=event1.event_id)

        assert len(events) == 2
        assert events[0].event_id == event2.event_id
        assert events[1].event_id == event3.event_id

    def test_get_latest_event_id(self, event_store):
        """get_latest_event_id returns the highest event_id."""
        assert event_store.get_latest_event_id("camp_1") == 0

        event1 = event_store.append("camp_1", "2026-12-13T12:00:00Z", "event_a", {})
        assert event_store.get_latest_event_id("camp_1") == event1.event_id

        event2 = event_store.append("camp_1", "2026-12-13T12:01:00Z", "event_b", {})
        assert event_store.get_latest_event_id("camp_1") == event2.event_id


class TestEventStoreSnapshots:
    def test_snapshot_roundtrip(self, event_store):
        """Snapshot can be saved and loaded."""
        event = event_store.append("camp_1", "2026-12-13T12:00:00Z", "test", {})

        state = {"hp": 10, "ac": 15, "conditions": []}
        event_store.save_snapshot("camp_1", event.event_id, state, "2026-12-13T12:00:00Z")

        loaded = event_store.load_latest_snapshot("camp_1")

        assert loaded is not None
        loaded_event_id, loaded_state = loaded
        assert loaded_event_id == event.event_id
        assert loaded_state == state

    def test_load_latest_snapshot_returns_most_recent(self, event_store):
        """load_latest_snapshot returns the snapshot with the highest event_id."""
        event1 = event_store.append("camp_1", "2026-12-13T12:00:00Z", "event_a", {})
        event2 = event_store.append("camp_1", "2026-12-13T12:01:00Z", "event_b", {})

        event_store.save_snapshot("camp_1", event1.event_id, {"version": 1}, "2026-12-13T12:00:00Z")
        event_store.save_snapshot("camp_1", event2.event_id, {"version": 2}, "2026-12-13T12:01:00Z")

        loaded = event_store.load_latest_snapshot("camp_1")

        assert loaded is not None
        loaded_event_id, loaded_state = loaded
        assert loaded_event_id == event2.event_id
        assert loaded_state == {"version": 2}

    def test_load_snapshot_returns_none_when_empty(self, event_store):
        """load_latest_snapshot returns None when no snapshots exist."""
        loaded = event_store.load_latest_snapshot("camp_1")
        assert loaded is None