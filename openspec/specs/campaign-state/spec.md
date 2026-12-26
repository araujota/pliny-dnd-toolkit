# campaign-state Specification

## Purpose

Keep character, location, inventory, quest and world state recoverable across sessions and trace each committed change to its event.

## Requirements

### Requirement: campaign-state

The campaign state store SHALL persist characters, locations, items, quests, and world flags, and SHALL emit an event for every mutation.

#### Scenario: Character creation emits event

- **WHEN** a new character is created
- **THEN** a "character_created" event is appended to the event store and the character is retrievable by ID

#### Scenario: HP mutation emits event

- **WHEN** HP is changed via update_hp
- **THEN** an "hp_changed" event is appended with the delta, source, and resulting HP value

#### Scenario: Invalid mutation is rejected

- **WHEN** a mutation references a nonexistent character ID
- **THEN** the engine raises a typed error and no event is appended

### Requirement: Condition duration fields

The campaign state store SHALL persist condition durations (expiry timestamps or round counts) alongside condition names for each character.

#### Scenario: Character with timed condition

- **WHEN** a character has a "poisoned" condition with expiry at game time "18:30"
- **THEN** the character's state includes conditions: {"poisoned": {"expiry": "18:30"}}

#### Scenario: Loading campaign preserves condition durations

- **WHEN** a campaign with timed conditions is saved and reloaded
- **THEN** all condition durations are preserved exactly

### Requirement: Character location tracking

The campaign state store SHALL persist the current location_id for each character and update location presence lists when characters move.

#### Scenario: Character location persisted

- **WHEN** a character moves from location "tavern" to "town_square"
- **THEN** the character's location_id is updated to "town_square" and the location's npc_ids list is updated

#### Scenario: Character without location

- **WHEN** a character is created without specifying a location
- **THEN** the character's location_id is None (floating, not in a specific location)

### Requirement: Spell slot persistence

The campaign state store SHALL persist spell slots per level (dictionary of {level: (current, max)}) for each character.

#### Scenario: Character with spell slots

- **WHEN** a character has 2 of 3 first-level slots and 1 of 2 second-level slots
- **THEN** the character's state includes spell_slots: {1: (2, 3), 2: (1, 2)}

#### Scenario: Spell slot recovery after rest

- **WHEN** a long rest is processed
- **THEN** all spell slots are restored to maximum values
