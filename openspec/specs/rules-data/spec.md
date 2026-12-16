# rules-data Specification

## Purpose

Versioned JSON data layer for conditions, spell effects, and item definitions. Rules parameters are data, not code (design decision D7 from SPEC.md §8.1).

## Requirements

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

### Requirement: Class definitions from data

The system SHALL load adapted class definitions (Pliny-rostered classes: names, features, mechanical hooks) from versioned JSON data, not hardcoded values.

#### Scenario: Load Miles class definition

- **WHEN** the rules data layer is initialized with classes.json containing a "miles" entry
- **THEN** the class definition includes display name, 5e base class mapping, feature references, and world-data hooks (region, wind, humor interactions)

#### Scenario: Class data with unknown base mapping

- **WHEN** classes.json contains a class whose `base_class` field is not a valid 5e class
- **THEN** the engine raises a ValueError during data validation

### Requirement: Pliny spell definitions from data

The system SHALL load Pliny-adapted spell definitions (renamed spells, new cosmology spells, elemental descriptors) from versioned JSON data, with every spell carrying an elemental descriptor and Pliny source references.

#### Scenario: Load Ignis Orbis spell

- **WHEN** the rules data layer is initialized with pliny_spells.json containing an "ignis_orbis" entry
- **THEN** the spell definition includes level, damage dice, damage type, elemental descriptor (fire), and Pliny book references

#### Scenario: Spell missing elemental descriptor

- **WHEN** pliny_spells.json contains a spell without an `elemental_descriptor` field
- **THEN** the engine raises a ValueError during data validation

### Requirement: Pliny patron definitions from data

The system SHALL load warlock patron definitions (planetary intelligences, elemental spirits, natural forces, hybrid species) from versioned JSON data, with each patron's domain spells and feature hooks.

#### Scenario: Load Sol patron

- **WHEN** the rules data layer is initialized with patrons.json containing a "sol" entry
- **THEN** the patron definition includes domain (authority, health, sun), spell list, feature hooks (planetary hour bonuses), and Pliny references

### Requirement: Pliny item definitions from data

The system SHALL load Pliny-adapted item definitions (Roman/Greek weapon names, exotic weapons, resource-based materials) from versioned JSON data, with each item referencing Pliny's resource catalog where applicable.

#### Scenario: Load pugio item

- **WHEN** the rules data layer is initialized with pliny_items.json containing a "pugio" entry
- **THEN** the item definition includes damage dice, properties, value, and (where applicable) material source referencing Pliny's resource descriptions
