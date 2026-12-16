"""Deterministic replay — reconstruct state from event log.

Design decision D3 (design.md): events are the source of truth; snapshots
are an optimization. Replay loads a snapshot, then replays all events
after the snapshot's event_id to reconstruct current state.
"""

from __future__ import annotations

import json
from typing import Any

from dm_engine.events import EventStore, GameEvent
from dm_engine.state import CampaignState


def replay_from_snapshot(
    snapshot_blob: str,
    events: list[GameEvent],
) -> CampaignState:
    """Reconstruct campaign state from a snapshot + event log.

    Args:
        snapshot_blob: JSON-serialized CampaignState at the snapshot point.
        events: List of GameEvents after the snapshot's event_id, in order.

    Returns:
        Reconstructed CampaignState with all events applied.

    Raises:
        ValueError: If events are not in monotonic order or if replay fails.
    """
    # Deserialize snapshot
    state = CampaignState.from_dict(json.loads(snapshot_blob))

    # Verify events are in monotonic order
    for i in range(1, len(events)):
        if events[i].event_id <= events[i - 1].event_id:
            raise ValueError(
                f"Events not in monotonic order: {events[i].event_id} <= {events[i - 1].event_id}"
            )

    # Apply each event
    for event in events:
        _apply_event(state, event)

    return state


def _apply_event(state: CampaignState, event: GameEvent) -> None:
    """Apply a single event to campaign state.

    This is a simplified event application for replay. In a full implementation,
    each event type would have a dedicated handler. For MVP, we handle the
    core event types that affect state.
    """
    payload = event.payload

    if event.event_type == "hp_changed":
        # HP changes are applied directly to character state
        char_id = payload.get("character_id")
        new_hp = payload.get("new_hp")

        if char_id and char_id in state.characters:
            state.characters[char_id].hp_current = new_hp

    elif event.event_type == "condition_added":
        char_id = payload.get("character_id")
        condition_id = payload.get("condition_id")
        duration_hours = payload.get("duration_hours")

        if char_id and char_id in state.characters and condition_id is not None:
            if condition_id not in state.characters[char_id].conditions:
                condition_data: dict[str, Any] = {}
                if duration_hours is not None:
                    condition_data["expiry_time_hours"] = duration_hours
                state.characters[char_id].conditions[condition_id] = condition_data

    elif event.event_type == "condition_removed":
        char_id = payload.get("character_id")
        condition_id = payload.get("condition_id")

        if char_id and char_id in state.characters:
            if condition_id in state.characters[char_id].conditions:
                del state.characters[char_id].conditions[condition_id]

    elif event.event_type == "item_added":
        char_id = payload.get("character_id")
        item_id = payload.get("item_id")
        quantity = payload.get("quantity", 1)

        if char_id and char_id in state.characters:
            char = state.characters[char_id]

            # Check if item already in inventory
            for entry in char.inventory:
                if entry["item_id"] == item_id:
                    entry["quantity"] += quantity
                    break
            else:
                char.inventory.append({"item_id": item_id, "quantity": quantity})

    elif event.event_type == "item_removed":
        char_id = payload.get("character_id")
        item_id = payload.get("item_id")
        quantity = payload.get("quantity", 1)

        if char_id and char_id in state.characters:
            char = state.characters[char_id]

            # Find and remove item
            for i, entry in enumerate(char.inventory):
                if entry["item_id"] == item_id:
                    if entry["quantity"] > quantity:
                        entry["quantity"] -= quantity
                    else:
                        char.inventory.pop(i)
                    break

    elif event.event_type == "world_flag_set":
        flag_key = payload.get("flag_key")
        value = payload.get("value")

        if flag_key:
            state.world_flags[flag_key] = value

    # Combat events (combat_started, combat_round_end, combat_ended) don't
    # mutate campaign state in MVP — they're logged for audit/replay only.


def replay_campaign(
    event_store: EventStore,
    campaign_id: str,
    snapshot_blob: str | None = None,
) -> CampaignState:
    """Replay a full campaign from its most recent snapshot.

    Args:
        event_store: The event store to query.
        campaign_id: The campaign to replay.
        snapshot_blob: Optional explicit snapshot. If None, loads the latest.

    Returns:
        Reconstructed CampaignState.
    """
    if snapshot_blob is None:
        snapshot_blob = event_store.load_latest_snapshot(campaign_id)

    if snapshot_blob is None:
        # No snapshot — replay from the beginning
        events = event_store.get_events(campaign_id)
        if not events:
            raise ValueError(f"No events found for campaign {campaign_id}")

        # Create empty campaign state
        state = CampaignState(
            id=campaign_id,
            name="Replayed Campaign",  # Placeholder
            master_seed=0,  # Will be overwritten by first event
            game_time=events[0].game_time,
        )

        for event in events:
            _apply_event(state, event)

        return state

    # Load snapshot and find the event_id it was taken at
    # (In a full implementation, we'd store event_id in the snapshot record)
    # For MVP, we just replay all events from the snapshot
    snapshot_data = json.loads(snapshot_blob)
    state = CampaignState.from_dict(snapshot_data)

    # Replay all events after the snapshot
    # (In a full implementation, we'd filter events by event_id > snapshot_event_id)
    events = event_store.get_events(campaign_id)

    for event in events:
        _apply_event(state, event)

    return state