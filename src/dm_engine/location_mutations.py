"""Location movement mutations with adjacency graph validation.

Design decision D10 (design.md): location adjacency via LocationState.neighbors list.
Movement validates destination is in connections.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dm_engine.state import (
    CampaignState,
    CharacterState,
    LocationState,
    RuleViolationError,
    EntityNotFoundError,
)
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore


class LocationMutator:
    """Location movement and adjacency management mutations."""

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

    def _get_location(self, campaign_id: str, location_id: str) -> LocationState:
        """Load location or raise EntityNotFoundError."""
        campaign = self._get_campaign(campaign_id)
        loc = campaign.locations.get(location_id)
        if loc is None:
            raise EntityNotFoundError(f"Location {location_id} not found in campaign {campaign_id}")
        return loc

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

    def move_character(
        self,
        campaign_id: str,
        character_id: str,
        destination_id: str,
    ) -> CharacterState:
        """Move a character to a new location, validating adjacency.

        Raises RuleViolationError if destination is not adjacent.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)

        if char.location_id is None:
            raise RuleViolationError(f"Character {character_id} is not at any location yet")

        # Load current and destination locations
        current_loc = campaign.locations.get(char.location_id)
        if current_loc is None:
            raise EntityNotFoundError(f"Character's location {char.location_id} not found")

        dest_loc = campaign.locations.get(destination_id)
        if dest_loc is None:
            raise EntityNotFoundError(f"Destination location {destination_id} not found")

        # Validate adjacency
        if destination_id not in current_loc.neighbors:
            raise RuleViolationError(
                f"Location {destination_id} is not adjacent to {char.location_id}"
            )

        old_location = char.location_id
        char.location_id = destination_id
        char.updated_at = datetime.now(timezone.utc).isoformat()

        # Persist
        campaign.characters[char.id] = char
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="character_moved",
            payload={
                "character_id": character_id,
                "from_location": old_location,
                "to_location": destination_id,
            },
            actor_id=character_id,
        )

        return char

    def add_connection(
        self,
        campaign_id: str,
        location_id: str,
        connected_location_id: str,
    ) -> LocationState:
        """Add a bidirectional connection between two locations.

        This adds connected_location_id to location_id's connections AND
        location_id to connected_location_id's connections.

        Raises RuleViolationError if connection already exists.
        """
        campaign = self._get_campaign(campaign_id)

        loc = self._get_location(campaign_id, location_id)
        connected_loc = self._get_location(campaign_id, connected_location_id)

        # Check if connection already exists
        if connected_location_id in loc.neighbors:
            raise RuleViolationError(
                f"Location {location_id} is already connected to {connected_location_id}"
            )

        # Add bidirectional connections
        loc.neighbors.append(connected_location_id)
        connected_loc.neighbors.append(location_id)

        # Persist
        campaign.locations[loc.id] = loc
        campaign.locations[connected_loc.id] = connected_loc
        self._store.save_campaign(campaign)

        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="location_connection_added",
            payload={
                "location_id": location_id,
                "connected_to": connected_location_id,
            },
        )

        return loc

    def get_adjacent_locations(self, campaign_id: str, location_id: str) -> list[str]:
        """Get all locations adjacent to the given location."""
        campaign = self._get_campaign(campaign_id)
        loc = campaign.locations.get(location_id)
        if loc is None:
            raise EntityNotFoundError(f"Location {location_id} not found in campaign {campaign_id}")

        return loc.neighbors.copy()

    def get_characters_at_location(self, campaign_id: str, location_id: str) -> list[CharacterState]:
        """Get all characters at a given location."""
        campaign = self._get_campaign(campaign_id)
        return [char for char in campaign.characters.values() if char.location_id == location_id]

    def update_exploration_state(self, campaign_id: str, location_id: str) -> LocationState:
        """Update location exploration state based on visit history.
        
        Rules:
        - First visit: unexplored -> partially_explored
        - All enemies/NPCs cleared: partially_explored -> cleared
        - Already explored: no change
        
        Returns updated LocationState.
        """
        campaign = self._get_campaign(campaign_id)
        loc = self._get_location(campaign_id, location_id)
        
        old_state = loc.exploration_state
        
        # Update exploration state
        if old_state == "unexplored":
            loc.exploration_state = "partially_explored"
        elif old_state == "partially_explored":
            # Check if all NPCs/enemies are cleared
            # For MVP: assume cleared if no hostile NPCs remain
            # (In a real implementation, you'd check NPC hostility flags)
            if not loc.npcs_present:
                loc.exploration_state = "cleared"
        
        # Persist
        campaign.locations[loc.id] = loc
        self._store.save_campaign(campaign)
        
        # Emit event if state changed
        if loc.exploration_state != old_state:
            self._emit(
                campaign_id=campaign_id,
                event_type="location_exploration_updated",
                payload={
                    "location_id": location_id,
                    "old_state": old_state,
                    "new_state": loc.exploration_state,
                },
            )
        
        return loc

    def pickup_item(
        self,
        campaign_id: str,
        character_id: str,
        location_id: str,
        item_id: str,
        quantity: int = 1,
    ) -> tuple[CharacterState, LocationState]:
        """Pick up an item from a location into a character's inventory.
        
        Raises EntityNotFoundError if item not present at location.
        Raises RuleViolationError if character not at location.
        
        Returns (character, location) tuple with updated inventories.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)
        loc = self._get_location(campaign_id, location_id)
        
        # Validate character is at location
        if char.location_id != location_id:
            raise RuleViolationError(
                f"Character {character_id} is not at location {location_id}"
            )
        
        # Check item is present at location
        if item_id not in loc.items_present:
            raise EntityNotFoundError(
                f"Item {item_id} not found at location {location_id}"
            )
        
        # Remove from location
        loc.items_present.remove(item_id)
        
        # Add to character inventory
        char_entry = None
        for entry in char.inventory:
            if entry["item_id"] == item_id:
                char_entry = entry
                break
        
        if char_entry is None:
            char.inventory.append({"item_id": item_id, "quantity": quantity})
        else:
            char_entry["quantity"] += quantity
        
        # Update timestamps
        now = datetime.now(timezone.utc).isoformat()
        char.updated_at = now
        
        # Persist
        campaign.characters[char.id] = char
        campaign.locations[loc.id] = loc
        self._store.save_campaign(campaign)
        
        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="item_picked_up",
            payload={
                "character_id": character_id,
                "location_id": location_id,
                "item_id": item_id,
                "quantity": quantity,
            },
            actor_id=character_id,
        )
        
        return char, loc

    def drop_item(
        self,
        campaign_id: str,
        character_id: str,
        location_id: str,
        item_id: str,
        quantity: int = 1,
    ) -> tuple[CharacterState, LocationState]:
        """Drop an item from a character's inventory into a location.
        
        Raises EntityNotFoundError if character doesn't have the item.
        Raises RuleViolationError if character not at location.
        
        Returns (character, location) tuple with updated inventories.
        """
        campaign = self._get_campaign(campaign_id)
        char = self._get_character(campaign_id, character_id)
        loc = self._get_location(campaign_id, location_id)
        
        # Validate character is at location
        if char.location_id != location_id:
            raise RuleViolationError(
                f"Character {character_id} is not at location {location_id}"
            )
        
        # Find item in character inventory
        char_entry = None
        for entry in char.inventory:
            if entry["item_id"] == item_id:
                char_entry = entry
                break
        
        if char_entry is None:
            raise EntityNotFoundError(
                f"Item {item_id} not found in {character_id} inventory"
            )
        
        # Check quantity
        if char_entry["quantity"] < quantity:
            raise RuleViolationError(
                f"Insufficient quantity: {character_id} has {char_entry['quantity']} of {item_id}, "
                f"requested {quantity}"
            )
        
        # Remove from character
        if char_entry["quantity"] == quantity:
            char.inventory.remove(char_entry)
        else:
            char_entry["quantity"] -= quantity
        
        # Add to location
        if item_id not in loc.items_present:
            loc.items_present.append(item_id)
        
        # Update timestamps
        now = datetime.now(timezone.utc).isoformat()
        char.updated_at = now
        
        # Persist
        campaign.characters[char.id] = char
        campaign.locations[loc.id] = loc
        self._store.save_campaign(campaign)
        
        # Emit event
        self._emit(
            campaign_id=campaign_id,
            event_type="item_dropped",
            payload={
                "character_id": character_id,
                "location_id": location_id,
                "item_id": item_id,
                "quantity": quantity,
            },
            actor_id=character_id,
        )
        
        return char, loc