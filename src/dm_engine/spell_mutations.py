"""Spell casting mutations — slot expenditure and recovery."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dm_engine.state import (
    CampaignState,
    CharacterState,
    RuleViolationError,
    EntityNotFoundError,
)
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore


class SpellMutator:
    """Spell slot management mutations."""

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

    def expend_spell_slot(
        self,
        campaign_id: str,
        character_id: str,
        spell_level: int,
        spell_name: str,
    ) -> CharacterState:
        """Expend a spell slot of the given level and emit an event.

        Raises RuleViolationError if no slots remain at that level.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        # Check if character has any slots at this level
        if spell_level not in char.spell_slots:
            raise RuleViolationError(
                f"Character {character_id} has no spell slots at level {spell_level}"
            )

        current, max_slots = char.spell_slots[spell_level]
        if current <= 0:
            raise RuleViolationError(
                f"Character {character_id} has no spell slots remaining at level {spell_level}"
            )

        # Decrement slot
        char.spell_slots[spell_level] = (current - 1, max_slots)
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="spell_slot_expend",
            payload={
                "character_id": character_id,
                "spell_level": spell_level,
                "spell_name": spell_name,
                "slots_remaining": current - 1,
                "slots_max": max_slots,
            },
            actor_id=character_id,
        )

        return char

    def restore_spell_slots_long_rest(
        self,
        campaign_id: str,
        character_id: str,
    ) -> CharacterState:
        """Restore all spell slots to maximum (for long rest).

        Emits a spell_slots_restored event.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        # Restore all slots to max
        old_slots = char.spell_slots.copy()
        restored_slots = {level: (max_slots, max_slots) for level, (_, max_slots) in char.spell_slots.items()}
        char.spell_slots = restored_slots
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="spell_slots_restored",
            payload={
                "character_id": character_id,
                "rest_type": "long_rest",
                "slots": {level: max_slots for level, (_, max_slots) in restored_slots.items()},
            },
            actor_id=character_id,
        )

        return char

    def restore_warlock_slots_short_rest(
        self,
        campaign_id: str,
        character_id: str,
    ) -> CharacterState:
        """Restore Warlock Pact Magic slots on short rest.

        Warlocks regain all Pact Magic slots on a short rest.
        This method assumes the character has a special 'pact_magic' slot type.

        Raises RuleViolationError if character doesn't have Pact Magic slots.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        # Warlock Pact Magic is typically stored as a special level (e.g., level 0 or flagged)
        # For this implementation, we'll use a convention: level 0 = Pact Magic
        if 0 not in char.spell_slots:
            raise RuleViolationError(
                f"Character {character_id} does not have Pact Magic slots (Warlock only)"
            )

        current, max_slots = char.spell_slots[0]
        if current >= max_slots:
            # Already full, no event emitted
            return char

        # Restore Pact Magic slots
        char.spell_slots[0] = (max_slots, max_slots)
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="spell_slots_recovered",
            payload={
                "character_id": character_id,
                "rest_type": "short_rest",
                "slot_type": "pact_magic",
                "slots": max_slots,
            },
            actor_id=character_id,
        )

        return char