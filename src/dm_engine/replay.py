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

    elif event.event_type == "spell_slot_expend":
        char=state.characters.get(payload["character_id"])
        if char:char.spell_slots[int(payload["spell_level"])]=(payload["slots_remaining"],payload["slots_max"])
    elif event.event_type == "spell_slots_restored":
        char=state.characters.get(payload["character_id"])
        if char:char.spell_slots={int(k):(v,v) for k,v in payload["slots"].items()}
    elif event.event_type == "spell_slots_recovered":
        char=state.characters.get(payload["character_id"])
        if char:char.spell_slots[0]=(payload["slots"],payload["slots"])
    elif event.event_type == "condition_duration_set":
        char=state.characters.get(payload["character_id"])
        if char:char.conditions.setdefault(payload["condition_id"],{})["expiry_time_hours"]=payload["expiry_time_hours"]
    elif event.event_type == "condition_expired":
        char=state.characters.get(payload["character_id"])
        if char:char.conditions.pop(payload["condition_id"],None)
    elif event.event_type == "character_moved":
        char=state.characters.get(payload["character_id"])
        if char:char.location_id=payload["to_location"]
    elif event.event_type == "item_transferred":
        source=payload["from_character"];target=payload["to_character"]
        if source in state.characters and target in state.characters:
            _inventory_delta(state.characters[source],payload["item_id"],-payload["quantity"])
            _inventory_delta(state.characters[target],payload["item_id"],payload["quantity"])
    elif event.event_type == "location_connection_added":
        a,b=payload["location_id"],payload["connected_to"]
        if a in state.locations and b in state.locations:
            if b not in state.locations[a].neighbors:state.locations[a].neighbors.append(b)
            if a not in state.locations[b].neighbors:state.locations[b].neighbors.append(a)
    elif event.event_type == "location_exploration_updated":
        loc=state.locations.get(payload["location_id"])
        if loc:loc.exploration_state=payload["new_state"]
    elif event.event_type in {"item_picked_up","item_dropped"}:
        char=state.characters.get(payload["character_id"]);loc=state.locations.get(payload["location_id"]);item=payload["item_id"]
        if char and loc:
            if event.event_type=="item_picked_up":
                if item in loc.items_present:loc.items_present.remove(item)
                _inventory_delta(char,item,payload["quantity"])
            else:
                _inventory_delta(char,item,-payload["quantity"])
                if item not in loc.items_present:loc.items_present.append(item)
    elif event.event_type == "world_flag_set":
        flag_key = payload.get("flag_key")
        value = payload.get("value")

        if flag_key:
            state.world_flags[flag_key] = value

    # Combat events (combat_started, combat_round_end, combat_ended) don't
    # mutate campaign state in MVP — they're logged for audit/replay only.


def _inventory_delta(char,item,quantity):
    for entry in list(char.inventory):
        if entry["item_id"]==item:
            entry["quantity"]+=quantity
            if entry["quantity"]<0:raise ValueError("Invalid inventory event")
            if entry["quantity"]==0:char.inventory.remove(entry)
            return
    if quantity<0:raise ValueError("Missing inventory item during replay")
    char.inventory.append({"item_id":item,"quantity":quantity})


def replay_campaign(event_store: EventStore,campaign_id: str,snapshot_blob: str|None=None,*,snapshot_event_id:int|None=None)->CampaignState:
    """Replay the isolated legacy SQLite event service from a known anchor.

    Historical SQLite saves may lack creation events. Without a complete
    snapshot they cannot reconstruct entities; refuse instead of silently
    returning an empty campaign. JSON live campaigns use CampaignRepository.
    """
    stored=event_store.load_latest_snapshot(campaign_id)
    if snapshot_blob is None:
        if stored is None:raise ValueError("Legacy replay requires a complete anchored snapshot; export the persisted campaign instead")
        watermark,blob=stored
    else:
        blob=json.loads(snapshot_blob)
        if snapshot_event_id is None:
            if stored is None or blob!=stored[1]:raise ValueError("Explicit snapshot requires snapshot_event_id")
            watermark=stored[0]
        else:watermark=snapshot_event_id
    if type(watermark)is not int or watermark<0 or watermark>event_store.get_latest_event_id(campaign_id):raise ValueError("Invalid snapshot watermark")
    if blob.get("id")!=campaign_id:raise ValueError("Snapshot belongs to different campaign")
    return replay_from_snapshot(json.dumps(blob),event_store.get_events(campaign_id,after_event_id=watermark))
