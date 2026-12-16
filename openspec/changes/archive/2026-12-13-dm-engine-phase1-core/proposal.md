# Proposal

## Why

The DM Engine spec (SPEC.md) defines a deterministic game-state authority for LLM-driven D&D-style text adventures, but nothing is implemented. Without the deterministic core — RNG, event store, rules resolvers, campaign state, combat — the LLM would have to fabricate dice rolls and track HP in its context window, which the research shows produces inconsistent, unplayable results. This change builds the foundation everything else depends on.

## What Changes

- New Python package `dm_engine` under `src/` with six modules: `rng`, `events`, `rules`, `state`, `combat`, `replay`.
- Seeded RNG service with named PCG64-derived streams (stdlib `random.Random` per stream, derived from master seed + stream name hash) for reproducible dice.
- Append-only event store in SQLite (stdlib `sqlite3`): campaigns, events, snapshots tables with AUTOINCREMENT monotonic IDs.
- Rules resolvers as pure functions (no I/O): ability checks, saving throws, attack rolls, damage application, death saves, initiative, short/long rest. D&D 5e SRD mechanics, parameters as versioned data.
- Campaign state store: characters (PC/NPC), locations, items, quests, world flags — typed mutations that emit events.
- Combat engine: encounter lifecycle (start → rounds → end), initiative order, turn advancement.
- Deterministic replay gate: replaying the event log from a snapshot reproduces identical state (verified by test).
- Session save/load: snapshot + event replay.

## Capabilities

### New Capabilities

- `rng-service`: Seeded, named-stream deterministic randomness for all game outcomes.
- `event-store`: Append-only SQLite event log with snapshot-based state reconstruction.
- `rules-engine`: Pure-function D&D 5e mechanical resolvers (checks, saves, attacks, damage, death saves, rest, initiative).
- `campaign-state`: Persistent campaign entities (characters, locations, items, quests, flags) with event-emitting mutations.
- `combat-engine`: Encounter lifecycle and turn management over campaign state.
- `deterministic-replay`: Replay-from-snapshot guarantee and session persistence.

### Modified Capabilities

(none — greenfield project)

## Impact

- New code: `src/dm_engine/` package, `tests/` suite.
- Dependencies: pytest (dev only). Runtime is pure stdlib (sqlite3, random, json, dataclasses, pathlib).
- No external services, no network, no LLM calls in this change.
- SPEC.md sections 4–10 are the source of truth; this change implements sections 4.4, 4.5, 8, 5, 6 (combat), 10.