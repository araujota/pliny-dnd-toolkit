"""Campaign state store — characters, locations, items, quests, world flags.

Design decision D4 (design.md): in-memory dataclasses + JSON serialization.
Events are the source of truth; snapshots are an optimization.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class DMEError(Exception):
    """Base exception for DM Engine errors."""


class EntityNotFoundError(DMEError):
    """Raised when a mutation references a nonexistent entity."""


class RuleViolationError(DMEError):
    """Raised when an action violates a rule invariant."""


@dataclass
class AbilityScores:
    """Character ability scores."""

    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10

    def to_dict(self) -> dict[str, int]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, int]) -> "AbilityScores":
        return cls(**data)


@dataclass
class CharacterState:
    """Persistent character state (PC or NPC)."""

    id: str
    campaign_id: str
    character_type: str  # "pc" or "npc"
    name: str
    ability_scores: AbilityScores = field(default_factory=AbilityScores)
    proficiency_bonus: int = 2
    hp_current: int = 10
    hp_max: int = 10
    temp_hp: int = 0
    ac: int = 10
    speed: int = 30
    hit_dice_current: int = 1
    hit_dice_max: int = 1
    hit_dice_size: int = 8
    conditions: dict[str, dict[str, Any]] = field(default_factory=dict)  # condition_name -> {expiry_time?, expiry_round?, source?}
    spell_slots: dict[int, tuple[int, int]] = field(default_factory=dict)  # level -> (current, max)
    wealth: dict[str, Any] = field(default_factory=lambda: {"coins": {}, "gems": [], "trade_goods": []})
    inventory: list[dict[str, Any]] = field(default_factory=list)  # [{item_id, quantity}]
    location_id: str | None = None  # current location
    death_save_successes: int = 0
    death_save_failures: int = 0
    is_dead: bool = False
    is_stable: bool = False
    personality: dict[str, Any] = field(default_factory=dict)
    secrets: dict[str, Any] = field(default_factory=dict)
    relationships: dict[str, int] = field(default_factory=dict)  # target_id -> disposition
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Optional player-equivalent build and frozen action/loot metadata. Legacy
    # characters deserialize with defaults, without altering existing sheets.
    level: int = 1
    race_id: str | None = None
    class_id: str | None = None
    subclass_id: str | None = None
    region_id: str | None = None
    equipment: list[str] = field(default_factory=list)
    known_spells: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    actions: dict[str, dict[str, Any]] = field(default_factory=dict)
    profile: dict[str, Any] = field(default_factory=dict)
    attacks_per_turn: int = 1
    resistances: list[str] = field(default_factory=list)
    vulnerabilities: list[str] = field(default_factory=list)
    immunities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["ability_scores"] = self.ability_scores.to_dict()
        # Convert spell_slots tuples to lists for JSON serialization
        data["spell_slots"] = {level: list(pair) for level, pair in self.spell_slots.items()}
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CharacterState":
        data = data.copy()
        data["ability_scores"] = AbilityScores.from_dict(data["ability_scores"])
        # Convert spell_slots lists back to tuples, handle backward compatibility
        spell_slots_raw = data.get("spell_slots", {})
        if spell_slots_raw:
            # Handle old format: {level: int} -> new format: {level: (current, max)}
            # If value is int, assume current=max (backward compat)
            spell_slots = {}
            for level, value in spell_slots_raw.items():
                if isinstance(value, int):
                    spell_slots[int(level)] = (value, value)
                elif isinstance(value, (list, tuple)) and len(value) == 2:
                    spell_slots[int(level)] = (value[0], value[1])
                else:
                    raise ValueError(f"Invalid spell_slots format for level {level}: {value}")
            data["spell_slots"] = spell_slots
        # Handle backward compatibility for conditions: list[str] -> dict[str, dict]
        conditions_raw = data.get("conditions", [])
        if isinstance(conditions_raw, list):
            # Old format: convert to new dict format with no expiry
            data["conditions"] = {cond: {} for cond in conditions_raw}
        return cls(**data)


@dataclass
class LocationState:
    """Persistent location state."""

    id: str
    campaign_id: str
    name: str
    description: str = ""
    neighbors: list[str] = field(default_factory=list)  # adjacent location IDs
    npcs_present: list[str] = field(default_factory=list)  # character IDs
    items_present: list[str] = field(default_factory=list)  # item IDs
    exploration_state: str = "unexplored"  # unexplored, partially_explored, cleared
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LocationState":
        return cls(**data)


@dataclass
class ItemState:
    """Persistent item state."""

    id: str
    campaign_id: str
    name: str
    item_type: str  # weapon, armor, potion, treasure, etc.
    mechanical_effects: dict[str, Any] = field(default_factory=dict)
    value: int = 0  # copper pieces
    weight: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ItemState":
        return cls(**data)


@dataclass
class QuestState:
    """Persistent quest state."""

    id: str
    campaign_id: str
    name: str
    status: str = "available"  # available, active, completed, failed
    objectives: list[dict[str, Any]] = field(default_factory=list)  # [{id, description, completed}]
    rewards: dict[str, Any] = field(default_factory=dict)
    trigger_conditions: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QuestState":
        return cls(**data)


@dataclass
class CampaignState:
    """Top-level campaign state container."""

    id: str
    name: str
    ruleset_version: str = "5e-srd"
    rules_version: str = "1.0"  # rules data version (conditions.json, spells.json, items.json)
    master_seed: int = 42
    game_time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    characters: dict[str, CharacterState] = field(default_factory=dict)
    locations: dict[str, LocationState] = field(default_factory=dict)
    items: dict[str, ItemState] = field(default_factory=dict)
    quests: dict[str, QuestState] = field(default_factory=dict)
    world_flags: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "ruleset_version": self.ruleset_version,
            "rules_version": self.rules_version,
            "master_seed": self.master_seed,
            "game_time": self.game_time,
            "characters": {k: v.to_dict() for k, v in self.characters.items()},
            "locations": {k: v.to_dict() for k, v in self.locations.items()},
            "items": {k: v.to_dict() for k, v in self.items.items()},
            "quests": {k: v.to_dict() for k, v in self.quests.items()},
            "world_flags": self.world_flags,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CampaignState":
        campaign = cls(
            id=data["id"],
            name=data["name"],
            ruleset_version=data.get("ruleset_version", "5e-srd"),
            rules_version=data.get("rules_version", "1.0"),
            master_seed=data.get("master_seed", 42),
            game_time=data.get("game_time", datetime.now(timezone.utc).isoformat()),
            world_flags=data.get("world_flags", {}),
        )
        campaign.characters = {
            k: CharacterState.from_dict(v) for k, v in data.get("characters", {}).items()
        }
        campaign.locations = {
            k: LocationState.from_dict(v) for k, v in data.get("locations", {}).items()
        }
        campaign.items = {
            k: ItemState.from_dict(v) for k, v in data.get("items", {}).items()
        }
        campaign.quests = {
            k: QuestState.from_dict(v) for k, v in data.get("quests", {}).items()
        }
        return campaign