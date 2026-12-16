"""Append-only event store with SQLite persistence.

Design decision D2 (design.md): payload stored as JSON TEXT with
canonical serialization (sort_keys=True) for byte-identical replay.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GameEvent:
    """Immutable event record."""

    event_id: int
    campaign_id: str
    game_time: str
    event_type: str
    actor_id: str | None
    payload: dict[str, Any]
    rng_stream: str | None
    rng_seed_snapshot: int | None
    caused_by: int | None


class EventStore:
    """Append-only event log backed by SQLite."""

    def __init__(self, db_path: str | Path):
        self._db_path = Path(db_path)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        """Create tables if they don't exist."""
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                game_time TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor_id TEXT,
                payload TEXT NOT NULL,
                rng_stream TEXT,
                rng_seed_snapshot INTEGER,
                caused_by INTEGER
            );

            CREATE TABLE IF NOT EXISTS snapshots (
                snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id TEXT NOT NULL,
                event_id INTEGER NOT NULL,
                state_blob TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_events_campaign
                ON events(campaign_id, event_id);
            CREATE INDEX IF NOT EXISTS idx_snapshots_campaign
                ON snapshots(campaign_id, event_id);
            """
        )
        self._conn.commit()

    def append(
        self,
        campaign_id: str,
        game_time: str,
        event_type: str,
        payload: dict[str, Any],
        actor_id: str | None = None,
        rng_stream: str | None = None,
        rng_seed_snapshot: int | None = None,
        caused_by: int | None = None,
    ) -> GameEvent:
        """Append a new event to the log. Returns the stored GameEvent."""
        # Canonical JSON serialization (D2)
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))

        cursor = self._conn.execute(
            """
            INSERT INTO events (campaign_id, game_time, event_type, actor_id,
                               payload, rng_stream, rng_seed_snapshot, caused_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                campaign_id,
                game_time,
                event_type,
                actor_id,
                payload_json,
                rng_stream,
                rng_seed_snapshot,
                caused_by,
            ),
        )
        self._conn.commit()

        last_rowid = cursor.lastrowid
        assert last_rowid is not None, "INSERT did not produce a rowid"

        return GameEvent(
            event_id=last_rowid,
            campaign_id=campaign_id,
            game_time=game_time,
            event_type=event_type,
            actor_id=actor_id,
            payload=payload,
            rng_stream=rng_stream,
            rng_seed_snapshot=rng_seed_snapshot,
            caused_by=caused_by,
        )

    def get_events(
        self,
        campaign_id: str,
        after_event_id: int = 0,
        limit: int | None = None,
    ) -> list[GameEvent]:
        """Retrieve events for a campaign, optionally after a given event_id."""
        query = """
            SELECT event_id, campaign_id, game_time, event_type, actor_id,
                   payload, rng_stream, rng_seed_snapshot, caused_by
            FROM events
            WHERE campaign_id = ? AND event_id > ?
            ORDER BY event_id ASC
        """
        params: list[Any] = [campaign_id, after_event_id]

        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)

        rows = self._conn.execute(query, params).fetchall()

        return [
            GameEvent(
                event_id=row["event_id"],
                campaign_id=row["campaign_id"],
                game_time=row["game_time"],
                event_type=row["event_type"],
                actor_id=row["actor_id"],
                payload=json.loads(row["payload"]),
                rng_stream=row["rng_stream"],
                rng_seed_snapshot=row["rng_seed_snapshot"],
                caused_by=row["caused_by"],
            )
            for row in rows
        ]

    def get_latest_event_id(self, campaign_id: str) -> int:
        """Get the highest event_id for a campaign, or 0 if no events."""
        row = self._conn.execute(
            "SELECT MAX(event_id) as max_id FROM events WHERE campaign_id = ?",
            (campaign_id,),
        ).fetchone()
        return row["max_id"] or 0

    def save_snapshot(
        self,
        campaign_id: str,
        event_id: int,
        state_blob: dict[str, Any],
        created_at: str,
    ) -> int:
        """Save a state snapshot anchored to an event_id."""
        state_json = json.dumps(state_blob, sort_keys=True, separators=(",", ":"))

        cursor = self._conn.execute(
            """
            INSERT INTO snapshots (campaign_id, event_id, state_blob, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (campaign_id, event_id, state_json, created_at),
        )
        self._conn.commit()
        last_rowid = cursor.lastrowid
        assert last_rowid is not None, "INSERT did not produce a rowid"
        return last_rowid

    def load_latest_snapshot(self, campaign_id: str) -> tuple[int, dict[str, Any]] | None:
        """Load the most recent snapshot for a campaign.

        Returns (event_id, state_blob) or None if no snapshot exists.
        """
        row = self._conn.execute(
            """
            SELECT event_id, state_blob
            FROM snapshots
            WHERE campaign_id = ?
            ORDER BY event_id DESC
            LIMIT 1
            """,
            (campaign_id,),
        ).fetchone()

        if row is None:
            return None

        return (row["event_id"], json.loads(row["state_blob"]))

    def close(self) -> None:
        """Close the database connection."""
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()