# Tasks

## Stage 1 — Data Model Updates

- [x] 1.1 Update CharacterState: add `location_id: str | None`, change `conditions` to `dict[str, dict]` with expiry fields, change `spell_slots` to `dict[int, tuple[int, int]]`. Update to_dict/from_dict for backward compatibility. Check: `uv run pytest tests/test_state_persist.py` passes (existing tests still work).
- [x] 1.2 Update LocationState: add `neighbors: list[str]` field, update to_dict/from_dict. Check: `uv run pytest tests/test_state_persist.py` passes.
- [x] 1.3 Update CampaignState: add `rules_version: str` field. Check: `uv run pytest tests/test_state_persist.py` passes.

## Stage 2 — Rules Data Layer

- [x] 2.1 Create `data/rules/` directory with `conditions.json`, `spells.json`, `items.json` (minimal SRD content for testing). Check: JSON files parse without error.
- [x] 2.2 Implement `src/dm_engine/rules_data.py`: load JSON files, validate schema, cache in memory. Check: `uv run pytest tests/test_rules_data.py` passes (valid files load, invalid files raise ValueError).
- [x] 2.3 Add campaign rules_version tracking: CampaignState stores version, CampaignStore validates compatibility on load. Check: `uv run pytest tests/test_rules_data.py::test_campaign_rules_version` passes.

## Stage 3 — Spell Casting Mechanics

- [x] 3.1 Implement `expend_spell_slot` mutation in mutations.py: decrement slot, validate availability, emit event. Check: `uv run pytest tests/test_spell_casting.py` passes (successful cast, no slots error).
- [x] 3.2 Update long rest logic: restore all spell slots to max. Check: `uv run pytest tests/test_spell_casting.py::test_long_rest_restores_slots` passes.
- [x] 3.3 Add Warlock short rest recovery: restore Pact Magic slots on short rest. Check: `uv run pytest tests/test_spell_casting.py::test_warlock_short_rest` passes.

## Stage 4 — Condition Duration Tracking

- [x] 4.1 Implement `apply_condition` mutation with duration support: store expiry time/round, emit event. Check: `uv run pytest tests/test_condition_duration.py` passes (timed condition added).
- [x] 4.2 Implement condition expiry processing: check expiry on rest, remove expired conditions. Check: `uv run pytest tests/test_condition_duration.py::test_condition_expiry` passes.
- [x] 4.3 Add condition interaction rules: damage removes invisible/hidden, unconscious ends on damage (not at 0 HP). Check: `uv run pytest tests/test_condition_duration.py::test_damage_condition_interaction` passes.

## Stage 5 — Location and Movement

- [x] 5.1 Implement `move_to_location` mutation: validate adjacency, update character location_id, update location NPC lists, emit event. Check: `uv run pytest tests/test_location_movement.py` passes (valid move, invalid adjacency error).
- [x] 5.2 Implement location exploration state updates: first visit marks partially_explored, all clear marks cleared. Check: `uv run pytest tests/test_location_movement.py::test_exploration_state` passes.
- [x] 5.3 Implement item pickup/drop mutations: transfer between character inventory and location items_present. Check: `uv run pytest tests/test_location_movement.py::test_item_pickup_drop` passes.

## Stage 6 — Inventory Management

- [x] 6.1 Add quantity validation to `remove_item`: prevent removing more than held. Check: `uv run pytest tests/test_inventory.py` passes (valid removal, over-removal error).
- [x] 6.2 Implement `transfer_item` mutation: validate same location, validate quantities on both sides, emit event. Check: `uv run pytest tests/test_inventory.py::test_item_transfer` passes.

## Stage 7 — Rules Engine Updates

- [x] 7.1 Add `resolve_spell` to rules.py: slot expenditure + effect application (minimal effects for testing). Check: `uv run pytest tests/test_rules_spells.py` passes (spell resolves with slot expenditure).
- [x] 7.2 Update `apply_damage` to trigger condition expiry: remove invisible/hidden on damage dealt/received. Check: `uv run pytest tests/test_rules_damage.py` passes (existing tests + new condition expiry tests).
- [x] 7.3 Update rest processing: process condition durations (hour-based conditions expire on long rest). Check: `uv run pytest tests/test_rules_rest.py` passes.

## Stage 8 — Integration and Validation

- [x] 8.1 End-to-end integration test: create campaign with locations → cast spell (expend slot) → apply condition with duration → move between locations → transfer item → long rest (restore slots, expire conditions). Check: `uv run pytest tests/test_integration_phase2.py` passes.
- [x] 8.2 Full suite green: `uv run pytest` passes with 0 failures; `openspec validate dm-engine-phase2-rules-completeness --strict` passes with no warnings.