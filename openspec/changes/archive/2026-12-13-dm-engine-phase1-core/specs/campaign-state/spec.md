# Delta Spec: campaign-state

## ADDED Requirements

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