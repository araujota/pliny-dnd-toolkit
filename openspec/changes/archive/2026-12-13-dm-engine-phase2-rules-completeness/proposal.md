# Proposal

## Why

Phase 1 delivered the core engine skeleton (RNG, events, resolvers, state, combat, replay). But per SPEC.md §12 Phase 2, several rules-completeness gaps remain that block real campaigns: spell slots exist as a dict but no expenditure/recovery logic, conditions have no duration tracking or expiry, locations and movement are dataclasses without mutation API, and inventory exists but lacks quantity validation. These are mechanically consequential — the LLM must be able to cast spells, track condition durations, and move between locations without fabricating state.

## What Changes

- **Spell slot tracking**: `expend_spell_slot` mutation, validation (cannot expend if 0 remaining), recovery on long rest, event emission
- **Condition duration tracking**: conditions carry expiry timestamps or round counts, automatic expiry on rest/turn advancement, `remove_condition` validates existence
- **Location and movement**: `move_to_location` mutation (validates adjacency), location state updates (exploration_state), NPC/item presence tracking
- **Inventory validation**: quantity bounds checking (cannot remove more than held), item type validation against ItemState definitions
- **Rules data layer**: load conditions, spell effects, and item definitions from versioned JSON (SRD data), not hardcoded

## Capabilities

### New Capabilities

- `spell-casting`: Spell slot expenditure, recovery, and validation. Covers casting a spell (expend slot, apply effects), recovering slots (long rest, Warlock short rest), and preventing invalid casts (no slots remaining).

- `condition-duration`: Conditions with duration tracking (hours or rounds), automatic expiry, and interaction rules (e.g., unconscious ends when damage taken).

- `location-movement`: Location graph traversal, adjacency validation, exploration state tracking, and NPC/item presence updates when characters move.

- `inventory-management`: Item quantity bounds, item type validation, and transfer between characters and world locations.

- `rules-data`: Versioned JSON data layer for conditions, spell effects, and item definitions. Rules parameters are data, not code (design decision D7 from SPEC.md §8.1).

### Modified Capabilities

- `rules-engine`: Add spell resolution (slot expenditure + effect application), condition application with duration, and damage triggering condition expiry.

- `campaign-state`: Add location movement mutation, inventory transfer operations, and condition duration fields to CharacterState.

## Impact

**Code:**
- `src/dm_engine/state.py`: Add `condition_durations` dict to CharacterState, `location_id` field for character position
- `src/dm_engine/mutations.py`: Add `expend_spell_slot`, `move_to_location`, `transfer_item` mutations
- `src/dm_engine/rules.py`: Add `resolve_spell`, `apply_condition` (with duration), update `apply_damage` to trigger condition expiry
- `src/dm_engine/rules_data.py`: New module for loading/validating JSON rule definitions
- `data/rules/`: New directory for versioned JSON (conditions.json, spells.json, items.json)

**Tests:**
- New test files: `test_spell_casting.py`, `test_condition_duration.py`, `test_location_movement.py`, `test_inventory.py`, `test_rules_data.py`
- Update existing: `test_state_mutations.py` (new mutations), `test_rules_damage.py` (condition expiry)

**Dependencies:** None — pure stdlib, JSON parsing via `json` module.

**Out of scope:**
- Spell effect implementations (fireball damage, cure wounds healing) — Phase 2 covers slot mechanics only
- Complex condition interactions (e.g., paralyzed + unconscious stacking) — Phase 2 covers duration tracking only
- Grid/tactical movement — Phase 2 covers abstract location graph only
- Equipment wear/removal mechanics — Phase 2 covers inventory bounds only