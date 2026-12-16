"""Condition duration mutations and expiry cleanup.

Design decision D9 (design.md): condition expiry uses game-time hours (expiry_time_hours).
Campaign advances game_time, expired conditions cleaned up on advance.
"""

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


class ConditionMutator:
    """Condition duration management and cleanup mutations."""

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

    def set_condition_duration(
        self,
        campaign_id: str,
        character_id: str,
        condition_id: str,
        expiry_time_hours: int,
    ) -> CharacterState:
        """Set or update the expiry time for an existing condition.

        Args:
            expiry_time_hours: Game time (in hours) when the condition expires.

        Raises RuleViolationError if condition doesn't exist.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        if condition_id not in char.conditions:
            raise RuleViolationError(f"Character {character_id} does not have condition {condition_id}")

        # Update condition expiry
        char.conditions[condition_id]["expiry_time_hours"] = expiry_time_hours
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="condition_duration_set",
            payload={
                "character_id": character_id,
                "condition_id": condition_id,
                "expiry_time_hours": expiry_time_hours,
            },
            actor_id=character_id,
        )

        return char

    def cleanup_expired_conditions(self, campaign_id: str, current_time_hours: int) -> dict[str, list[str]]:
        """Remove all expired conditions from all characters in the campaign.

        Args:
            current_time_hours: Current game time in hours.

        Returns:
            Dict mapping character_id -> list of expired condition names.

        Emits a condition_expired event for each removed condition.
        """
        campaign = self._get_campaign(campaign_id)
        expired_by_char: dict[str, list[str]] = {}

        for char_id, char in campaign.characters.items():
            expired_conditions = []

            # Check each condition for expiry
            for cond_name, cond_data in list(char.conditions.items()):
                expiry = cond_data.get("expiry_time_hours")
                if expiry is not None and current_time_hours >= expiry:
                    expired_conditions.append(cond_name)

            # Remove expired conditions
            if expired_conditions:
                for cond_name in expired_conditions:
                    del char.conditions[cond_name]

                    # Emit event
                    self._emit(
                        campaign_id=campaign_id,
                        event_type="condition_expired",
                        payload={
                            "character_id": char_id,
                            "condition_id": cond_name,
                            "expired_at_hours": current_time_hours,
                        },
                        actor_id=char_id,
                    )

                expired_by_char[char_id] = expired_conditions
                char.updated_at = datetime.now(timezone.utc).isoformat()
                campaign.characters[char_id] = char

        # Persist if any changes
        if expired_by_char:
            self._store.save_campaign(campaign)

        return expired_by_char

    def get_expired_conditions(self, campaign_id: str, current_time_hours: int) -> dict[str, list[str]]:
        """Check which conditions are expired without removing them.

        Args:
            current_time_hours: Current game time in hours.

        Returns:
            Dict mapping character_id -> list of expired condition names.
        """
        campaign = self._get_campaign(campaign_id)
        expired_by_char: dict[str, list[str]] = {}

        for char_id, char in campaign.characters.items():
            expired_conditions = []

            for cond_name, cond_data in char.conditions.items():
                expiry = cond_data.get("expiry_time_hours")
                if expiry is not None and current_time_hours >= expiry:
                    expired_conditions.append(cond_name)

            if expired_conditions:
                expired_by_char[char_id] = expired_conditions

        return expired_by_char