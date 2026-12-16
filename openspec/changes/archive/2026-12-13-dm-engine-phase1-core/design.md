# Design: dm-engine-phase1-core

## Context

Greenfield implementation of SPEC.md sections 4–10. The spec is detailed; this design records the *implementation decisions* the spec leaves open, so future sessions don't re-derive them.

## Decisions

### D1 — RNG: stdlib `random.Random`, not PCG64

SPEC.md §4.5 suggests PCG64. Decision: use stdlib `random.Random` seeded with a 64-bit integer derived from `master_seed XOR blake2b(stream_name)`. Rationale: zero dependencies, reproducible across Python versions (Mersenne Twister is stable), and the spec's reproducibility guarantee is about *same seed → same sequence*, which stdlib satisfies. The `random` module is deterministic for a given seed and Python version; we pin the Python version in pyproject.toml. If cross-version stability ever matters, swap the implementation behind the same `RNGService` interface.

- Stream derivation: `seed = (master_seed ^ int.from_bytes(blake2b(stream_name.encode(), digest_size=8), 'big')) % (2**32)`
- Each stream is a lazily-created `random.Random` instance, cached in a dict.

### D2 — Event payload: JSON TEXT column

SQLite has no native JSON type. Decision: `payload TEXT` holding JSON, serialized with `json.dumps(sort_keys=True)` for canonical form. Canonical serialization matters for the byte-identical replay gate (§14 scenario "Replay reproduces state").

### D3 — Rules engine purity boundary

Resolvers are pure functions over *dataclass inputs*, returning dataclass results. They never touch the database or RNG service directly — the caller (state layer) injects rolls. This keeps the rules engine testable without fixtures and matches SPEC.md §4.1 ("No I/O. No LLM calls.").

```
resolve_ability_check(rolls: list[int], modifier: int, dc: int, proficient: bool, prof_bonus: int) -> ResolutionResult
```

The *state layer* composes: ask RNG for rolls → call pure resolver → apply returned StateDelta → emit event.

### D4 — State representation: dataclasses + JSON serialization

In-memory state is a hierarchy of dataclasses (`CampaignState`, `CharacterState`, etc.). Persistence serializes to JSON per table. Replay deserializes and re-applies events. Events are the source of truth; snapshots are an optimization.

### D5 — Combat turn model

Flat initiative list (no group batching in MVP). `current_round` + `current_turn_index` track position. NPC actions are *not* auto-resolved in MVP (open question §14.2) — the engine advances turns and reports whose turn it is; the LLM (or a future NPC AI) supplies the action. This keeps the MVP deterministic and testable.

### D6 — Error types

Typed exceptions, all subclassing `DMEError`:
- `EntityNotFoundError` — mutation references missing ID
- `RuleViolationError` — action violates a rule invariant (e.g., casting without slots)
- `ReplayMismatchError` — replayed state diverges from expected

### D7 — Testing strategy

- Unit tests per resolver (pure functions, no fixtures needed beyond roll lists).
- Integration tests per stage using `tmp_path` SQLite databases.
- Replay gate test: run a scripted scenario (create campaign → combat → damage → rest), snapshot mid-way, replay from snapshot, assert byte-identical final state.
- All tests run via `uv run pytest`. No network, no LLM.

## Risks / Tradeoffs

- **Stdlib RNG vs PCG64:** acceptable per D1. If numpy dependency is ever added, the interface isolates it.
- **No NPC AI in MVP:** combat is playable but NPC turns require LLM or manual input. Documented as a phase-2 item.
- **JSON payload flexibility:** untyped payloads mean schema errors surface at replay time, not write time. Mitigation: event-type registry with per-type validation in tests.