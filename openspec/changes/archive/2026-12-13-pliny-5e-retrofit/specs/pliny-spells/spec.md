# Spec Delta: pliny-spells

## Purpose

Defines the spell system adapted to Pliny's natural philosophy: renamed/retooled spells with period-appropriate names, new spells derived from Pliny's cosmology (elemental magic, sympathy/antipathy, astrology), and mechanical hooks tied to regional elemental affinities.

## ADDED Requirements

### Requirement: Spell names reflect Pliny's natural-magic framing

The system SHALL provide a spell list where fantasy-standard spells are renamed or retooled to match Pliny's understanding of natural magic (elemental manipulation, sympathy/antipathy, astrology, wind/weather).

#### Scenario: Player casts fireball

- **WHEN** a player casts the "fireball" spell
- **THEN** the spell is presented as "Ignis Orbis" (sphere of fire) or equivalent Latin/Greek name
- **AND** the spell description references Pliny's elemental theory (fire element, hot+dry qualities)

#### Scenario: Player casts cure wounds

- **WHEN** a player casts the "cure wounds" spell
- **THEN** the spell is presented as "Humorum Restitutio" (restoration of humors) or equivalent
- **AND** the spell description references humoral balance (blood, yellow bile, phlegm, black bile)

### Requirement: New spells derived from Pliny cosmology

The system SHALL include at least 5 new spells that do not exist in standard 5e, derived from Pliny's cosmology (wind-walking, planetary rituals, humoral treatment, natural sympathies).

#### Scenario: Player casts Wind Walking

- **WHEN** a player casts "Wind Walking" (Zephyrus ritual)
- **THEN** the spell grants flight 30 ft for 10 minutes
- **AND** the spell requires Zephyrus (west wind) or gentle air wind
- **AND** failure results in falling if the wind stops

#### Scenario: Player casts Planetary Ritual

- **WHEN** a player performs a planetary ritual (e.g., Mars hour for battle)
- **THEN** the ritual grants +1 bonus to appropriate checks (attacks in Mars hour, Persuasion in Jupiter hour)
- **AND** the ritual requires correct timing (planetary hour) and materials (metal, color, plant, animal sympathetic to the planet)

### Requirement: Spells have elemental descriptors

Every spell SHALL have an elemental descriptor (fire, air, water, earth, or balanced) that interacts with regional elemental affinities.

#### Scenario: Fire spell cast in fire-affinity region

- **WHEN** a fire-descriptor spell is cast in Aegyptus (fire affinity)
- **THEN** the spell deals +1 damage per spell level
- **AND** the spell's slot cost is reduced by 1 (min 1)

#### Scenario: Water spell cast in fire-affinity region

- **WHEN** a water-descriptor spell is cast in Aegyptus (fire affinity)
- **THEN** the spell deals -1 damage per spell level
- **AND** the caster has disadvantage on the spell's saving throw DC

### Requirement: Spells reference Pliny's natural sympathies

At least 3 spells SHALL use Pliny's sympathy/antipathy system as a mechanical hook (e.g., "use eagle heart for heart trouble", "garlic repels leeches").

#### Scenario: Player casts sympathetic healing ritual

- **WHEN** a player performs a healing ritual using sympathetic substances (e.g., eagle heart for heart injury)
- **THEN** the ritual heals 1d8 + Wisdom modifier HP
- **AND** the ritual requires DC 14 Medicine or Nature check
- **AND** failure wastes materials

#### Scenario: Player casts antipathy curse

- **WHEN** a player performs a curse ritual using antipathetic substances (e.g., lynx urine on diamond to shatter)
- **THEN** the curse imposes disadvantage on attacks, saves, or ability checks
- **AND** the ritual requires DC 16 Arcana or Religion check
- **AND** critical failure summons a vengeful spirit (CR 6+)