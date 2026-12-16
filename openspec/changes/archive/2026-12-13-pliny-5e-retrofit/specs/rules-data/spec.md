# Spec Delta: rules-data

## ADDED Requirements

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