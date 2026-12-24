"""Campaign persistence layer — SQLite-backed state management.

Design decision D4 (design.md): events are the source of truth; snapshots
are an optimization. This module provides CRUD operations and mutation API.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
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


# Stored alongside existing stats, so old databases require no schema rewrite.
_ACTOR_FIELDS = (
    "level", "race_id", "class_id", "subclass_id", "region_id", "equipment",
    "known_spells", "features", "languages", "actions", "profile",
    "attacks_per_turn", "resistances", "vulnerabilities", "immunities",
)


def _parse_spell_slots(raw: dict[str, Any]) -> dict[int, tuple[int, int]]:
    """Parse spell_slots JSON into {level: (current, max)} with backward compatibility."""
    slots: dict[int, tuple[int, int]] = {}
    for k, v in raw.items():
        level = int(k)
        if isinstance(v, list) and len(v) == 2:
            slots[level] = (v[0], v[1])
        elif isinstance(v, int):
            # Old format: assume current=max
            slots[level] = (v, v)
        else:
            raise ValueError(f"Invalid spell_slots format for level {level}: {v}")
    return slots


def _normalize_conditions(raw: Any) -> dict[str, dict[str, Any]]:
    """Normalize conditions JSON to {name: {expiry_time_hours: ...}} format."""
    if isinstance(raw, list):
        # Old format: list of condition names
        return {name: {} for name in raw}
    elif isinstance(raw, dict):
        # Already in new format
        return raw
    else:
        raise ValueError(f"Invalid conditions format: {raw}")


class CampaignStore:
    """SQLite-backed campaign persistence with event emission."""

    def __init__(self, db_path: str | Path, event_store: EventStore):
        self._db_path = Path(db_path)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.row_factory = sqlite3.Row
        self._event_store = event_store
        self._init_schema()

    def _init_schema(self) -> None:
        """Create tables if they don't exist."""
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS campaigns (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                ruleset_version TEXT NOT NULL,
                master_seed INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                game_time TEXT,
                status TEXT DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS characters (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                character_type TEXT NOT NULL,
                name TEXT NOT NULL,
                stats TEXT NOT NULL,
                inventory TEXT NOT NULL,
                conditions TEXT NOT NULL,
                spell_slots TEXT NOT NULL,
                personality TEXT,
                secrets TEXT,
                relationships TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS locations (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                connections TEXT NOT NULL,
                npcs_present TEXT NOT NULL,
                items_present TEXT NOT NULL,
                exploration_state TEXT NOT NULL,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS items (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                name TEXT NOT NULL,
                item_type TEXT NOT NULL,
                mechanical_effects TEXT,
                value INTEGER,
                weight REAL,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS quests (
                id TEXT PRIMARY KEY,
                campaign_id TEXT NOT NULL,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                objectives TEXT NOT NULL,
                rewards TEXT,
                trigger_conditions TEXT,
                metadata TEXT
            );

            CREATE TABLE IF NOT EXISTS world_flags (
                campaign_id TEXT NOT NULL,
                flag_key TEXT NOT NULL,
                flag_value TEXT NOT NULL,
                PRIMARY KEY (campaign_id, flag_key)
            );

            CREATE INDEX IF NOT EXISTS idx_characters_campaign
                ON characters(campaign_id);
            CREATE INDEX IF NOT EXISTS idx_locations_campaign
                ON locations(campaign_id);
            CREATE INDEX IF NOT EXISTS idx_items_campaign
                ON items(campaign_id);
            CREATE INDEX IF NOT EXISTS idx_quests_campaign
                ON quests(campaign_id);
            """
        )
        self._conn.commit()

    def create_campaign(self, campaign_id: str, name: str, master_seed: int = 42) -> CampaignState:
        """Create a new campaign."""
        now = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """
            INSERT INTO campaigns (id, name, ruleset_version, master_seed, created_at, game_time, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (campaign_id, name, "5e-srd", master_seed, now, now, "active"),
        )
        self._conn.commit()

        # Emit event
        self._event_store.append(
            campaign_id=campaign_id,
            game_time=now,
            event_type="campaign_created",
            payload={"name": name, "master_seed": master_seed},
        )

        return CampaignState(
            id=campaign_id,
            name=name,
            master_seed=master_seed,
            game_time=now,
        )

    def load_campaign(self, campaign_id: str) -> CampaignState | None:
        """Load a campaign by ID."""
        row = self._conn.execute(
            "SELECT * FROM campaigns WHERE id = ?",
            (campaign_id,),
        ).fetchone()

        if row is None:
            return None

        campaign = CampaignState(
            id=row["id"],
            name=row["name"],
            ruleset_version=row["ruleset_version"],
            master_seed=row["master_seed"],
            game_time=row["game_time"],
        )

        # Load characters
        char_rows = self._conn.execute(
            "SELECT * FROM characters WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchall()
        for char_row in char_rows:
            char = CharacterState(
                id=char_row["id"],
                campaign_id=char_row["campaign_id"],
                character_type=char_row["character_type"],
                name=char_row["name"],
                inventory=json.loads(char_row["inventory"]),
                conditions=_normalize_conditions(json.loads(char_row["conditions"])),
                spell_slots=_parse_spell_slots(json.loads(char_row["spell_slots"])),
                personality=json.loads(char_row["personality"]) if char_row["personality"] else {},
                secrets=json.loads(char_row["secrets"]) if char_row["secrets"] else {},
                relationships=json.loads(char_row["relationships"]) if char_row["relationships"] else {},
                created_at=char_row["created_at"],
                updated_at=char_row["updated_at"],
            )
            # Load stats (ability scores, HP, AC, etc.)
            stats = json.loads(char_row["stats"])
            char.ability_scores = char.ability_scores.__class__.from_dict(stats.get("ability_scores", {}))
            char.proficiency_bonus = stats.get("proficiency_bonus", 2)
            char.hp_current = stats.get("hp_current", 10)
            char.hp_max = stats.get("hp_max", 10)
            char.temp_hp = stats.get("temp_hp", 0)
            char.ac = stats.get("ac", 10)
            char.speed = stats.get("speed", 30)
            char.hit_dice_current = stats.get("hit_dice_current", 1)
            char.hit_dice_max = stats.get("hit_dice_max", 1)
            char.hit_dice_size = stats.get("hit_dice_size", 8)
            char.death_save_successes = stats.get("death_save_successes", 0)
            char.death_save_failures = stats.get("death_save_failures", 0)
            char.is_dead = stats.get("is_dead", False)
            char.is_stable = stats.get("is_stable", False)
            char.location_id = stats.get("location_id")  # Phase 2: location tracking
            for field in _ACTOR_FIELDS:
                if field in stats:
                    setattr(char, field, stats[field])
            campaign.characters[char.id] = char

        # Load locations
        loc_rows = self._conn.execute(
            "SELECT * FROM locations WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchall()
        for loc_row in loc_rows:
            loc = LocationState(
                id=loc_row["id"],
                campaign_id=loc_row["campaign_id"],
                name=loc_row["name"],
                description=loc_row["description"] or "",
                neighbors=json.loads(loc_row["connections"]),  # DB column is "connections", Python field is "neighbors"
                npcs_present=json.loads(loc_row["npcs_present"]),
                items_present=json.loads(loc_row["items_present"]),
                exploration_state=loc_row["exploration_state"],
                metadata=json.loads(loc_row["metadata"]) if loc_row["metadata"] else {},
            )
            campaign.locations[loc.id] = loc

        # Load items
        item_rows = self._conn.execute(
            "SELECT * FROM items WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchall()
        for item_row in item_rows:
            item = ItemState(
                id=item_row["id"],
                campaign_id=item_row["campaign_id"],
                name=item_row["name"],
                item_type=item_row["item_type"],
                mechanical_effects=json.loads(item_row["mechanical_effects"]) if item_row["mechanical_effects"] else {},
                value=item_row["value"] or 0,
                weight=item_row["weight"] or 0.0,
                metadata=json.loads(item_row["metadata"]) if item_row["metadata"] else {},
            )
            campaign.items[item.id] = item

        # Load quests
        quest_rows = self._conn.execute(
            "SELECT * FROM quests WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchall()
        for quest_row in quest_rows:
            quest = QuestState(
                id=quest_row["id"],
                campaign_id=quest_row["campaign_id"],
                name=quest_row["name"],
                status=quest_row["status"],
                objectives=json.loads(quest_row["objectives"]),
                rewards=json.loads(quest_row["rewards"]) if quest_row["rewards"] else {},
                trigger_conditions=json.loads(quest_row["trigger_conditions"]) if quest_row["trigger_conditions"] else {},
                metadata=json.loads(quest_row["metadata"]) if quest_row["metadata"] else {},
            )
            campaign.quests[quest.id] = quest

        # Load world flags
        flag_rows = self._conn.execute(
            "SELECT flag_key, flag_value FROM world_flags WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchall()
        for flag_row in flag_rows:
            campaign.world_flags[flag_row["flag_key"]] = json.loads(flag_row["flag_value"])

        return campaign

    def save_campaign(self, campaign: CampaignState) -> None:
        """Persist campaign state to database."""
        # Update campaign metadata
        self._conn.execute(
            """
            UPDATE campaigns
            SET name = ?, game_time = ?
            WHERE id = ?
            """,
            (campaign.name, campaign.game_time, campaign.id),
        )

        # Upsert characters
        for char in campaign.characters.values():
            stats = {
                "ability_scores": char.ability_scores.to_dict(),
                "proficiency_bonus": char.proficiency_bonus,
                "hp_current": char.hp_current,
                "hp_max": char.hp_max,
                "temp_hp": char.temp_hp,
                "ac": char.ac,
                "speed": char.speed,
                "hit_dice_current": char.hit_dice_current,
                "hit_dice_max": char.hit_dice_max,
                "hit_dice_size": char.hit_dice_size,
                "death_save_successes": char.death_save_successes,
                "death_save_failures": char.death_save_failures,
                "is_dead": char.is_dead,
                "is_stable": char.is_stable,
                "location_id": char.location_id,  # Phase 2: location tracking
            }
            stats.update({field: getattr(char, field) for field in _ACTOR_FIELDS})
            self._conn.execute(
                """
                INSERT OR REPLACE INTO characters
                (id, campaign_id, character_type, name, stats, inventory, conditions,
                 spell_slots, personality, secrets, relationships, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    char.id,
                    char.campaign_id,
                    char.character_type,
                    char.name,
                    json.dumps(stats, sort_keys=True),
                    json.dumps(char.inventory, sort_keys=True),
                    json.dumps(char.conditions, sort_keys=True),
                    json.dumps({str(k): v for k, v in char.spell_slots.items()}, sort_keys=True),
                    json.dumps(char.personality, sort_keys=True) if char.personality else None,
                    json.dumps(char.secrets, sort_keys=True) if char.secrets else None,
                    json.dumps(char.relationships, sort_keys=True) if char.relationships else None,
                    char.created_at,
                    char.updated_at,
                ),
            )

        # Upsert locations
        for loc in campaign.locations.values():
            self._conn.execute(
                """
                INSERT OR REPLACE INTO locations
                (id, campaign_id, name, description, connections, npcs_present,
                 items_present, exploration_state, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    loc.id,
                    loc.campaign_id,
                    loc.name,
                    loc.description,
                    json.dumps(loc.neighbors, sort_keys=True),  # Python field "neighbors" -> DB column "connections"
                    json.dumps(loc.npcs_present, sort_keys=True),
                    json.dumps(loc.items_present, sort_keys=True),
                    loc.exploration_state,
                    json.dumps(loc.metadata, sort_keys=True) if loc.metadata else None,
                ),
            )

        # Upsert items
        for item in campaign.items.values():
            self._conn.execute(
                """
                INSERT OR REPLACE INTO items
                (id, campaign_id, name, item_type, mechanical_effects, value, weight, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.id,
                    item.campaign_id,
                    item.name,
                    item.item_type,
                    json.dumps(item.mechanical_effects, sort_keys=True) if item.mechanical_effects else None,
                    item.value,
                    item.weight,
                    json.dumps(item.metadata, sort_keys=True) if item.metadata else None,
                ),
            )

        # Upsert quests
        for quest in campaign.quests.values():
            self._conn.execute(
                """
                INSERT OR REPLACE INTO quests
                (id, campaign_id, name, status, objectives, rewards, trigger_conditions, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quest.id,
                    quest.campaign_id,
                    quest.name,
                    quest.status,
                    json.dumps(quest.objectives, sort_keys=True),
                    json.dumps(quest.rewards, sort_keys=True) if quest.rewards else None,
                    json.dumps(quest.trigger_conditions, sort_keys=True) if quest.trigger_conditions else None,
                    json.dumps(quest.metadata, sort_keys=True) if quest.metadata else None,
                ),
            )

        # Upsert world flags
        for key, value in campaign.world_flags.items():
            self._conn.execute(
                """
                INSERT OR REPLACE INTO world_flags (campaign_id, flag_key, flag_value)
                VALUES (?, ?, ?)
                """,
                (campaign.id, key, json.dumps(value, sort_keys=True)),
            )

        self._conn.commit()

    def get_character(self, campaign_id: str, character_id: str) -> CharacterState | None:
        """Get a character by ID."""
        row = self._conn.execute(
            "SELECT * FROM characters WHERE id = ? AND campaign_id = ?",
            (character_id, campaign_id),
        ).fetchone()

        if row is None:
            return None

        # Reconstruct CharacterState (simplified version of load_campaign logic)
        stats = json.loads(row["stats"])
        char = CharacterState(
            id=row["id"],
            campaign_id=row["campaign_id"],
            character_type=row["character_type"],
            name=row["name"],
            inventory=json.loads(row["inventory"]),
            conditions=_normalize_conditions(json.loads(row["conditions"])),
            spell_slots=_parse_spell_slots(json.loads(row["spell_slots"])),
            personality=json.loads(row["personality"]) if row["personality"] else {},
            secrets=json.loads(row["secrets"]) if row["secrets"] else {},
            relationships=json.loads(row["relationships"]) if row["relationships"] else {},
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        char.ability_scores = char.ability_scores.__class__.from_dict(stats.get("ability_scores", {}))
        char.proficiency_bonus = stats.get("proficiency_bonus", 2)
        char.hp_current = stats.get("hp_current", 10)
        char.hp_max = stats.get("hp_max", 10)
        char.temp_hp = stats.get("temp_hp", 0)
        char.ac = stats.get("ac", 10)
        char.speed = stats.get("speed", 30)
        char.hit_dice_current = stats.get("hit_dice_current", 1)
        char.hit_dice_max = stats.get("hit_dice_max", 1)
        char.hit_dice_size = stats.get("hit_dice_size", 8)
        char.death_save_successes = stats.get("death_save_successes", 0)
        char.death_save_failures = stats.get("death_save_failures", 0)
        char.is_dead = stats.get("is_dead", False)
        char.is_stable = stats.get("is_stable", False)
        char.location_id = stats.get("location_id")  # Phase 2: location tracking

        for field in _ACTOR_FIELDS:
            if field in stats:
                setattr(char, field, stats[field])
        return char

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()