"""Inventory transfer mutations — atomic item transfer between characters.

Design decision D5 (design.md): inventory transfer uses a single event to ensure atomicity.
All state updates and event emission happen in one transaction.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dm_engine.state import (
    CampaignState,
    CharacterState,
    EntityNotFoundError,
    RuleViolationError,
)
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore


class InventoryMutator:
    """Inventory management and transfer mutations."""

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

    def transfer_item(
        self,
        campaign_id: str,
        from_character_id: str,
        to_character_id: str,
        item_id: str,
        quantity: int = 1,
    ) -> tuple[CharacterState, CharacterState]:
        """Transfer items from one character to another atomically.

        Raises RuleViolationError if insufficient quantity.
        Raises EntityNotFoundError if either character doesn't exist.

        Returns (from_char, to_char) tuple with updated inventories.
        """
        if type(quantity) is not int or quantity <= 0:
            raise RuleViolationError("Quantity must be a positive integer")
        if from_character_id == to_character_id:
            raise RuleViolationError("Cannot transfer an item to the same character")
        campaign = self._get_campaign(campaign_id)

        from_char = self._get_character(campaign_id, from_character_id)
        to_char = self._get_character(campaign_id, to_character_id)

        # Find item in from_char inventory
        from_entry = None
        for entry in from_char.inventory:
            if entry["item_id"] == item_id:
                from_entry = entry
                break

        if from_entry is None:
            raise EntityNotFoundError(
                f"Item {item_id} not found in {from_character_id} inventory"
            )

        # Check quantity
        if from_entry["quantity"] < quantity:
            raise RuleViolationError(
                f"Insufficient quantity: {from_character_id} has {from_entry['quantity']} of {item_id}, "
                f"requested {quantity}"
            )

        # Remove from from_char
        if from_entry["quantity"] == quantity:
            from_char.inventory.remove(from_entry)
        else:
            from_entry["quantity"] -= quantity

        # Add to to_char
        to_entry = None
        for entry in to_char.inventory:
            if entry["item_id"] == item_id:
                to_entry = entry
                break

        if to_entry is None:
            to_char.inventory.append({"item_id": item_id, "quantity": quantity})
        else:
            to_entry["quantity"] += quantity

        # Update timestamps
        now = datetime.now(timezone.utc).isoformat()
        from_char.updated_at = now
        to_char.updated_at = now

        # Persist both characters
        campaign.characters[from_char.id] = from_char
        campaign.characters[to_char.id] = to_char
        self._store.save_campaign(campaign)

        # Emit single atomic event
        self._emit(
            campaign_id=campaign_id,
            event_type="item_transferred",
            payload={
                "from_character": from_character_id,
                "to_character": to_character_id,
                "item_id": item_id,
                "quantity": quantity,
            },
            actor_id=from_character_id,
        )

        return from_char, to_char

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

    def get_inventory(self, campaign_id: str, character_id: str) -> list[dict[str, Any]]:
        """Get a character's inventory."""
        char = self._get_character(campaign_id, character_id)
        return char.inventory.copy()