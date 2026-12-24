"""Campaign mutation API — typed operations that emit events.

Design decision D6 (design.md): typed exceptions for error cases.
Every mutation emits an event to the event store.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dm_engine.state import (
    CampaignState,
    CharacterState,
    LocationState,
    ItemState,
    QuestState,
    EntityNotFoundError,
    RuleViolationError,
)
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore


class CampaignMutator:
    """High-level mutation API that emits events for every state change."""

    def __init__(self, store: CampaignStore, event_store: EventStore):
        self._store = store
        self._event_store = event_store

    def _get_campaign(self, campaign_id: str) -> CampaignState:
        """Load campaign or raise EntityNotFoundError."""
        campaign = self._store.load_campaign(campaign_id)
        if campaign is None:
            raise EntityNotFoundError(f"Campaign {campaign_id} not found")
        return campaign

    def _get_character(self, campaign_id: str, character_id: str) -> CharacterState:
        """Load character or raise EntityNotFoundError."""
        char = self._store.get_character(campaign_id, character_id)
        if char is None:
            raise EntityNotFoundError(f"Character {character_id} not found in campaign {campaign_id}")
        return char

    def _emit(self, campaign_id: str, event_type: str, payload: dict[str, Any], actor_id: str | None = None) -> None:
        """Emit an event to the event store."""
        now = datetime.now(timezone.utc).isoformat()
        self._event_store.append(
            campaign_id=campaign_id,
            game_time=now,
            event_type=event_type,
            payload=payload,
            actor_id=actor_id,
        )

    def update_hp(
        self,
        campaign_id: str,
        character_id: str,
        delta: int,
        source: str,
    ) -> CharacterState:
        """Update a character's HP and emit an event.

        Positive delta heals, negative delta damages.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        old_hp = char.hp_current
        new_hp = max(0, min(char.hp_max, old_hp + delta))

        char.hp_current = new_hp
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="hp_changed",
            payload={
                "character_id": character_id,
                "old_hp": old_hp,
                "new_hp": new_hp,
                "delta": delta,
                "source": source,
            },
            actor_id=character_id,
        )

        return char

    def add_condition(
        self,
        campaign_id: str,
        character_id: str,
        condition_id: str,
        duration_hours: int | None = None,
    ) -> CharacterState:
        """Add a condition to a character and emit an event."""
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        if condition_id in char.conditions:
            raise RuleViolationError(f"Character {character_id} already has condition {condition_id}")

        # Build condition metadata
        condition_data: dict[str, Any] = {}
        if duration_hours is not None:
            condition_data["expiry_time_hours"] = duration_hours

        char.conditions[condition_id] = condition_data
        char.updated_at = datetime.now(timezone.utc).isoformat()

        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        self._emit(
            campaign_id=campaign_id,
            event_type="condition_added",
            payload={
                "character_id": character_id,
                "condition_id": condition_id,
                "duration_hours": duration_hours,
            },
            actor_id=character_id,
        )

        return char

    def remove_condition(
        self,
        campaign_id: str,
        character_id: str,
        condition_id: str,
    ) -> CharacterState:
        """Remove a condition from a character and emit an event."""
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        if condition_id not in char.conditions:
            raise RuleViolationError(f"Character {character_id} does not have condition {condition_id}")

        del char.conditions[condition_id]
        char.updated_at = datetime.now(timezone.utc).isoformat()

        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        self._emit(
            campaign_id=campaign_id,
            event_type="condition_removed",
            payload={
                "character_id": character_id,
                "condition_id": condition_id,
            },
            actor_id=character_id,
        )

        return char

    def add_item(
        self,
        campaign_id: str,
        character_id: str,
        item_id: str,
        quantity: int = 1,
    ) -> CharacterState:
        """Add an item to a character's inventory and emit an event."""
        if type(quantity) is not int or quantity <= 0:
            raise RuleViolationError("Quantity must be a positive integer")
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        # Check if item already in inventory
        for entry in char.inventory:
            if entry["item_id"] == item_id:
                entry["quantity"] += quantity
                break
        else:
            char.inventory.append({"item_id": item_id, "quantity": quantity})

        char.updated_at = datetime.now(timezone.utc).isoformat()

        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        self._emit(
            campaign_id=campaign_id,
            event_type="item_added",
            payload={
                "character_id": character_id,
                "item_id": item_id,
                "quantity": quantity,
            },
            actor_id=character_id,
        )

        return char

    def remove_item(
        self,
        campaign_id: str,
        character_id: str,
        item_id: str,
        quantity: int = 1,
    ) -> CharacterState:
        """Remove an item from a character's inventory and emit an event."""
        if type(quantity) is not int or quantity <= 0:
            raise RuleViolationError("Quantity must be a positive integer")
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        # Find and remove item
        for i, entry in enumerate(char.inventory):
            if entry["item_id"] == item_id:
                if entry["quantity"] < quantity:
                    raise RuleViolationError("Insufficient quantity to remove")
                if entry["quantity"] > quantity:
                    entry["quantity"] -= quantity
                else:
                    char.inventory.pop(i)
                break
        else:
            raise EntityNotFoundError(f"Item {item_id} not found in character {character_id} inventory")

        char.updated_at = datetime.now(timezone.utc).isoformat()

        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        self._emit(
            campaign_id=campaign_id,
            event_type="item_removed",
            payload={
                "character_id": character_id,
                "item_id": item_id,
                "quantity": quantity,
            },
            actor_id=character_id,
        )

        return char

    def set_world_flag(
        self,
        campaign_id: str,
        flag_key: str,
        value: Any,
    ) -> None:
        """Set a world flag and emit an event."""
        campaign = self._get_campaign(campaign_id)
        campaign.world_flags[flag_key] = value
        self._store.save_campaign(campaign)

        self._emit(
            campaign_id=campaign_id,
            event_type="world_flag_set",
            payload={
                "flag_key": flag_key,
                "value": value,
            },
        )

    def get_world_flag(self, campaign_id: str, flag_key: str) -> Any | None:
        """Get a world flag value."""
        campaign = self._get_campaign(campaign_id)
        return campaign.world_flags.get(flag_key)