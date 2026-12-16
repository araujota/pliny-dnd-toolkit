# Design

## Context

Phase 1 delivered the core skeleton: RNG, events, resolvers, state, combat, replay. Phase 2 fills in rules completeness per SPEC.md §12: spell slots, condition durations, location/movement, inventory bounds.

Current state:
- `CharacterState` has `spell_slots: dict[int, int]` (no current/max structure)
- Conditions are `list[str]` (no duration tracking)
- `LocationState` exists but no character location tracking or movement mutations
- Items exist as `dict[str, int]` (name → quantity) but no validation

Constraints from SPEC.md:
- **D7**: Rules data (conditions, spells, items) loaded from versioned JSON, not hardcoded
- Resolvers remain pure functions; state mutations emit events
- Deterministic replay must continue to work with new event types

## Goals / Non-Goals

**Goals:**
- Spell slot expenditure/recovery mechanics (not specific spell effects like fireball)
- Condition duration tracking with automatic expiry
- Location graph traversal with adjacency validation
- Inventory quantity bounds and transfer between characters
- Versioned JSON data layer for rules content (conditions.json, spells.json, items.json)

**Non-Goals:**
- Implementing specific spell effects (Phase 3)
- Complex condition interactions (e.g., paralyzed + unconscious stacking rules)
- Grid/tactical movement (Phase 2 covers abstract location graph)
- Equipment wear/removal mechanics

## Decisions

### D1: Condition duration representation

**Decision:** Use `dict[str, dict]` for character conditions, where each value is a dict with optional `expiry_time` (game time string) or `expiry_round` (int for combat conditions).

**Rationale:**
- Flexible: supports both hour-based (out-of-combat) and round-based (combat) durations
- Extensible: allows future fields like `source` or `concentration`
- Backward compatible: Phase 1 tests can continue using plain strings by defaulting to `{}`

**Alternatives considered:**
- `dict[str, int]` with round counts only — fails for out-of-combat conditions
- Separate `condition_durations` dict — splits state, harder to reason about

### D2: Spell slot structure

**Decision:** Change `spell_slots: dict[int, int]` to `spell_slots: dict[int, tuple[int, int]]` where tuple is `(current, max)`.

**Rationale:**
- Tracks both current and max slots, enabling recovery on long rest
- Tuple is immutable, preventing accidental mutation
- Clear semantics: `{1: (2, 3)}` = 2 of 3 first-level slots available

**Alternatives considered:**
- Two separate dicts (`current_slots`, `max_slots`) — harder to keep in sync
- Dataclass per spell level — overkill for simple pairs

### D3: Location graph representation

**Decision:** `LocationState` gets a `neighbors: list[str]` field (list of adjacent location IDs). Adjacency is symmetric: if A lists B as a neighbor, B must list A as a neighbor (validated on load).

**Rationale:**
- Simple graph traversal for MVP
- Adjacency validation prevents unreachable locations
- Extensible to weighted edges later if needed

**Alternatives considered:**
- Distance matrix — overkill for text adventure
- Implicit adjacency (all locations reachable) — breaks narrative logic

### D4: Rules data loading strategy

**Decision:** Load JSON files at engine initialization, validate schema, cache in memory. Campaign records `rules_version` and validates compatibility on load.

**Rationale:**
- Fast access during gameplay (no file I/O in hot paths)
- Version check prevents silent incompatibilities
- Validation catches data errors early

**Alternatives considered:**
- Lazy loading per lookup — slower gameplay
- Embedding data in Python — violates D7 (rules as data)

### D5: Inventory validation scope

**Decision:** Validate quantity bounds on removal (can't remove more than held), but trust ItemState definitions exist (campaign author's responsibility).

**Rationale:**
- Prevents most common errors (negative quantities)
- Avoids tight coupling between mutations and items collection
- ItemState existence checks can be added later if needed

**Alternatives considered:**
- Full validation against items collection — too restrictive for Phase 2

## Risks / Trade-offs

**[Risk]** Condition expiry timing depends on game clock advancement, which may not be deterministic across replays.

→ **Mitigation:** Game time is part of campaign state and replayed from events. As long as time advances deterministically, condition expiry is reproducible.

**[Risk]** JSON schema validation errors at runtime could crash the engine mid-campaign.

→ **Mitigation:** Load and validate all data at startup, before any campaign operations. Fail fast on invalid data.

**[Trade-off]** Adjacency validation is symmetric, but some games may want one-way passages (e.g., secret doors).

→ **Mitigation:** Accept one-way adjacency as a known limitation. Phase 3 can add directed edges if needed.

**[Trade-off]** Item type validation is deferred (D5), so invalid item IDs could silently succeed.

→ **Mitigation:** Document as known limitation. Add validation in Phase 3 if needed.

## Migration Plan

1. **Update state dataclasses** — add new fields with defaults to preserve backward compatibility
2. **Add mutation methods** — new methods for spell casting, movement, inventory transfer
3. **Create rules data module** — load/validate JSON files, cache in memory
4. **Update resolvers** — add spell resolution, condition duration processing
5. **Write tests** — unit tests for each new capability, integration test for full flow

**Rollback strategy:** New fields have defaults, so old campaigns load without error. Rollback = revert code, data files remain (unused).