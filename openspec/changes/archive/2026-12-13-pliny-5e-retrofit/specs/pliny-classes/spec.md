# Spec Delta: pliny-classes

## Purpose

Defines the Roman-world-adapted class system for the Pliny Historical Campaign Setting, including renamed/retooled standard classes and new native classes, all with mechanical hooks tied to world-lore data.

## ADDED Requirements

### Requirement: Class roster reflects Roman-world roles

The system SHALL provide a class roster adapted from D&D 5e to the Roman world of Pliny's *Naturalis Historia*, with each class renamed or retooled to reflect historical Roman/Greek social roles (soldier, philosopher, priest, etc.).

#### Scenario: Player creates a Fighter character

- **WHEN** a player selects the Fighter class during character creation
- **THEN** the class is presented as "Miles" (Roman soldier) with flavor text referencing Roman military service
- **AND** mechanical features remain identical to 5e Fighter (Action Surge, Extra Attack, etc.)

#### Scenario: Player creates a Wizard character

- **WHEN** a player selects the Wizard class during character creation
- **THEN** the class is presented as "Rerum Investigator" (natural philosopher/investigator of nature)
- **AND** spellcasting uses the Pliny natural-magic framing (elemental magic, sympathy/antipathy, astrology)

### Requirement: New native classes exist

The system SHALL include at least 2 new classes native to the Pliny setting that do not exist in standard 5e.

#### Scenario: Player creates an Alchemist character

- **WHEN** a player selects the Alchemist class
- **THEN** the class provides alchemical crafting mechanics (transmute base metals, create elixirs, manipulate elements)
- **AND** the class references Pliny's alchemy system (nigredo, albedo, citrinitas, rubedo stages)

#### Scenario: Player creates an Augur character

- **WHEN** a player selects the Augur class
- **THEN** the class provides divination mechanics (read omens, planetary hours, wind patterns, bird flight)
- **AND** the class references Pliny's astrological traditions (Egyptian decans, Greek Hellenistic, Chaldean omens)

### Requirement: Class features reference world data

Every class feature that interacts with the environment (region, wind, humor, planetary hour) SHALL include a mechanical hook referencing the appropriate world-lore data.

#### Scenario: Miles (Fighter) fights in a fire-affinity region

- **WHEN** a Miles character fights in Aegyptus (fire affinity)
- **THEN** the class's combat features (Action Surge, Superior Technique) gain +1 damage bonus (fire element)
- **AND** the character sheet or gameplay context notes the regional bonus

#### Scenario: Rerum Investigator casts in a water-affinity region

- **WHEN** a Rerum Investigator casts water-domain spells in Britannia (water affinity)
- **THEN** the spell's DC or damage increases by +1
- **AND** the spell description references the regional elemental resonance