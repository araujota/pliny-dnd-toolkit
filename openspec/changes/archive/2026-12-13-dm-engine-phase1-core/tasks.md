# Tasks: dm-engine-phase1-core

## Stage 1 — RNG Service + Event Store

- [x] 1.1 Implement `dm_engine.rng`: RNGService with named streams, die expression parser ("2d6+3"), deterministic seeding. Check: `uv run pytest tests/test_rng.py` passes (same-seed reproduction, stream independence, expression parsing). — 12/12 passed
- [x] 1.2 Implement `dm_engine.events`: SQLite event store (append, monotonic IDs, query by campaign). Check: `uv run pytest tests/test_events.py` passes (append-only, monotonic IDs, isolation between campaigns). — 10/10 passed
- [x] 1.3 Implement `dm_engine.events`: snapshot save/load (state blob + event_id anchor). Check: `uv run pytest tests/test_events.py::test_snapshot_roundtrip` passes. — passed within 10/10

## Stage 2 — Rules Engine (pure resolvers)

- [x] 2.1 Implement `dm_engine.rules`: dataclasses (DieRoll, ResolutionResult, StateDelta) + ability check / saving throw resolvers with advantage/disadvantage. Check: `uv run pytest tests/test_rules_checks.py` passes. — 12/12 passed
- [x] 2.2 Implement attack resolver (hit/miss vs AC, natural 20 critical, natural 1 handling). Check: `uv run pytest tests/test_rules_attack.py` passes. — 6/6 passed
- [x] 2.3 Implement damage application (resistance/vulnerability/immunity, temp HP absorption, death at 0 HP). Check: `uv run pytest tests/test_rules_damage.py` passes. — 9/9 passed
- [x] 2.4 Implement death saves (crit success/failure, stable/dead thresholds) and rest mechanics (short rest hit dice, long rest full recovery + half hit dice). Check: `uv run pytest tests/test_rules_rest.py` passes. — 17/17 passed

## Stage 3 — Campaign State + Mutations

- [x] 3.1 Implement `dm_engine.state`: dataclasses (CampaignState, CharacterState, LocationState, ItemState, QuestState) + SQLite persistence layer. Check: `uv run pytest tests/test_state_persist.py` passes (create, retrieve, update roundtrip). — 5/5 passed
- [x] 3.2 Implement mutation API (update_hp, add_condition, add_item, set_world_flag, etc.) emitting events; typed errors for invalid references. Check: `uv run pytest tests/test_state_mutations.py` passes (events emitted, EntityNotFoundError raised, no event on failure). — 15/15 passed

## Stage 4 — Combat Engine

- [x] 4.1 Implement `dm_engine.combat`: start_combat (initiative via RNG stream), advance_turn (round wrap), end_combat (defeat detection + event). Check: `uv run pytest tests/test_combat.py` passes (deterministic initiative, turn advancement, encounter end). — 13/13 passed

## Stage 5 — Deterministic Replay + Session Persistence

- [x] 5.1 Implement `dm_engine.replay`: replay_from_snapshot (event log → state), byte-identical serialization check. Check: `uv run pytest tests/test_replay.py` passes (replay reproduces state; different seed diverges). — 6/6 passed
- [x] 5.2 Implement session save/load (snapshot + restart + reconstruct). Check: `uv run pytest tests/test_session.py` passes (state survives process restart simulation). — 3/3 passed

## Stage 6 — Integration + Validation

- [x] 6.1 End-to-end smoke test: create campaign → character → combat encounter → damage → rest → replay verification, all in one test. Check: `uv run pytest tests/test_integration.py` passes. — passed
- [x] 6.2 Full suite green: `uv run pytest` passes with 0 failures; `openspec validate dm-engine-phase1-core --strict` passes with no warnings. — 109/109 passed, validation clean