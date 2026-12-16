# Spec Delta: world-lore

## ADDED Requirements

### Requirement: World-lore data exposes mechanical hooks for the adapted 5e kit

The world-lore data SHALL expose mechanical hooks that the adapted classes, spells, weapons, and patrons consume: region elemental affinities, wind effects, humoral effects, planetary hours, and location-specific creature tables — each keyed by stable IDs that the rules data files reference.

#### Scenario: A class feature looks up its region's elemental affinity

- **WHEN** a class feature or spell effect needs the elemental affinity of the party's current region
- **THEN** the region ID from `regions.json` resolves to an entry in `gameplay_integration.json` regional effects
- **AND** the lookup returns the affinity (fire/water/air/earth/balanced) and its mechanical effects

#### Scenario: A creature encounter looks up its regional table

- **WHEN** an encounter is generated for a region
- **THEN** the creature table is drawn from `natural_history.json` and `hybrid_species.json` entries whose habitat references that region ID
- **AND** every creature entry includes a Pliny book reference for narration grounding