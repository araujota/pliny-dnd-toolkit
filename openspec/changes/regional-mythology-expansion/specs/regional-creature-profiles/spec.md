# Regional Creature Profiles

## Purpose

D&D 5e stat blocks with action profiles for mythological creatures across 7 regions (Gallia, Britannia, Aegyptus, Graecia, Hispania, Asia Minor, Syria), grounded in Pliny the Elder's Naturalis Historia and regional mythologies contemporary to ~79 CE.

## ADDED Requirements

### Requirement: Regional creature data structure

Each creature SHALL carry a complete 5e stat block with an identity, regional provenance and playable combat fields.

#### Scenario: Creature identity and provenance
- **WHEN** a regional creature is loaded
- **THEN** the following fields identify it and its source
- `id`: unique identifier (kebab-case)
- `name`: display name (Latin or regional language)
- `name_en`: English name
- `type`: creature type (beast, monstrosity, humanoid, undead, fey, elemental)
- `category`: land_animal, aquatic, aerial, monstrous
- `habitat`: description of where the creature is found
- `region_ids`: array of region ids where this creature appears (must match `data/world/regions.json`)
- `pliny_description`: quote or summary from Pliny HN or regional source

#### Scenario: Creature combat fields are available
- **WHEN** a regional stat block is inspected
- **THEN** the following fields are present
- `mechanical_stats`: object with challenge_rating, armor_class, hit_points, speed, ability scores, skills, senses, languages, cr
- `abilities`: object with named special abilities (each a string describing the effect)
- `combat_tactics`: string describing how the creature fights
- `encounter_hooks`: array of strings describing when/how to use this creature
- `action_profile`: object with legendary_actions, lair_actions, regional_effects, recharge_abilities

#### Scenario: Creature data validates against region ids
- **WHEN** creature data is loaded and `region_ids` is checked
- **THEN** every region id exists in `data/world/regions.json` under `regions`

#### Scenario: Creature CR is valid
- **WHEN** creature `mechanical_stats.cr` is parsed
- **THEN** it is a string from "0" to "30" or a valid integer

### Requirement: Action profile structure

Each creature SHALL have an `action_profile` object with:
- `legendary_actions`: array of 1-4 legendary action options (each a string with cost and effect)
- `lair_actions`: array of 3-4 lair action options (strings describing what happens on initiative count 20)
- `regional_effects`: string describing passive environmental effects within 1-6 miles of lair (optional, for lair creatures)
- `recharge_abilities`: object mapping ability names to recharge conditions (e.g., `{"dragon_fear": "5-6"}`)

#### Scenario: Legendary actions are valid
- **WHEN** creature has `legendary_actions`
- **THEN** each entry is a string starting with a cost indicator (e.g., "Costs 2 actions", "Costs 1 action", or no cost = 1 action)

#### Scenario: Lair actions are valid
- **WHEN** creature has `lair_actions`
- **THEN** there are 3-4 entries, each describing what happens on initiative count 20

### Requirement: Creature is grounded in Pliny or regional source

Each creature SHALL have a `pliny_description` field citing:
- Pliny HN Book/Chapter (e.g., "Book 8, Ch. 34") OR
- Regional mythology source contemporary to ~79 CE (e.g., "Gaulish druidic tradition, recorded by Lucan and Mela")

#### Scenario: Pliny citation is present
- **WHEN** creature data is loaded
- **THEN** `pliny_description` contains "Pliny" or "Book" or a regional source reference

### Requirement: Regional coverage

The creature roster SHALL include creatures from all 7 target regions:
- Gallia (gallia_lugdunensis, gallia_aquitania, gallia_belgica, gallia_narbonensis)
- Britannia (britannia)
- Aegyptus (aegyptus)
- Graecia (achaea, insularum_graeciae, magna_graecia)
- Hispania (hispania_tarraconensis, hispania_lusitania)
- Asia Minor (asia_minor, bithynia, cappadocia, galatia)
- Syria (syria)

#### Scenario: All regions have at least one creature
- **WHEN** creature data is grouped by `region_ids`
- **THEN** each target region id appears in at least one creature's `region_ids`