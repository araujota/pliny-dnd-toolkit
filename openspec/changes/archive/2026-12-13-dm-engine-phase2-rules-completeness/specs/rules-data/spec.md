# Rules Data Spec Delta

## Purpose

Versioned JSON data layer for conditions, spell effects, and item definitions. Rules parameters are data, not code (design decision D7 from SPEC.md §8.1).

## ADDED Requirements

### Requirement: Condition definitions from data

The system SHALL load condition definitions (duration, effects, removal conditions) from versioned JSON data, not hardcoded values.

#### Scenario: Load poisoned condition

- **WHEN** the rules data layer is initialized with conditions.json containing a "poisoned" entry
- **THEN** the condition definition includes duration, effect description, and removal methods

#### Scenario: Invalid condition data

- **WHEN** conditions.json contains a condition with missing required fields (e.g., no duration)
- **THEN** the engine raises a ValueError during data validation

### Requirement: Spell effect definitions from data

The system SHALL load spell effect definitions (damage, healing, duration, saving throws) from versioned JSON data.

#### Scenario: Load fireball spell

- **WHEN** the rules data layer is initialized with spells.json containing a "fireball" entry
- **THEN** the spell definition includes level, damage dice, damage type, saving throw, and area of effect

#### Scenario: Spell with invalid damage type

- **WHEN** spells.json contains a spell with damage_type "coldfire" (not a valid 5e damage type)
- **THEN** the engine raises a ValueError during data validation

### Requirement: Item definitions from data

The system SHALL load item definitions (type, mechanical effects, value, weight) from versioned JSON data.

#### Scenario: Load longsword item

- **WHEN** the rules data layer is initialized with items.json containing a "longsword" entry
- **THEN** the item definition includes damage dice, damage type, properties (finesse, heavy), and value

#### Scenario: Item with invalid type

- **WHEN** items.json contains an item with item_type "potion_of_gravity" (not a valid category)
- **THEN** the engine raises a ValueError during data validation

### Requirement: Rules version tracking

The system SHALL record the rules data version in each campaign and SHALL validate compatibility when loading a campaign.

#### Scenario: Campaign created with rules version 1.0

- **WHEN** a campaign is created with rules_version "1.0"
- **THEN** the campaign's rules_version field is set to "1.0" and the corresponding data files are loaded

#### Scenario: Loading campaign with incompatible rules version

- **WHEN** a campaign with rules_version "0.9" is loaded but only version "1.0" data is available
- **THEN** the engine raises a compatibility error with a message indicating the version mismatch