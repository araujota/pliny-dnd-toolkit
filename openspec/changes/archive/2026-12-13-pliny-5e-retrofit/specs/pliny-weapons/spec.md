# Spec Delta: pliny-weapons

## Purpose

Defines the weapon and equipment system adapted to the Roman world: Roman/Greek weapon names and stats, exotic weapons from Pliny's accounts, and references to Pliny's resource catalog (metals, materials).

## ADDED Requirements

### Requirement: Standard weapons have Roman/Greek names

The system SHALL provide standard 5e weapons with Roman or Greek names (e.g., longsword → spatha, shortsword → xenon/xiphos, dagger → pugio).

#### Scenario: Player equips a longsword

- **WHEN** a player equips a "longsword" item
- **THEN** the weapon is presented as "spatha" (Celtic/Greek long sword) or equivalent
- **AND** mechanical stats (1d8 slashing, versatile 1d10) remain identical

#### Scenario: Player equips a dagger

- **WHEN** a player equips a "dagger" item
- **THEN** the weapon is presented as "pugio" (Roman dagger)
- **AND** mechanical stats (1d4 piercing, finesse, light, thrown 20/60) remain identical

### Requirement: Exotic weapons from Pliny's accounts exist

The system SHALL include at least 3 exotic weapons referenced in Pliny's *Naturalis Historia* or Roman military history (e.g., sica, falcata, war trident, plumbata).

#### Scenario: Player equips a sica

- **WHEN** a player equips a "sica" (curved Thracian dagger)
- **THEN** the weapon has stats: 1d4+1 slashing, finesse, light
- **AND** the weapon description references Thracian/gladiator use (Pliny Book 7 or Roman history)

#### Scenario: Player equips a falcata

- **WHEN** a player equips a "falcata" (Iberian curved sword)
- **THEN** the weapon has stats: 1d8 slashing, versatile 1d10, special (ignore shield AC bonus)
- **AND** the weapon description references Iberian warriors (Pliny Book 3)

### Requirement: Weapons reference Pliny's resource catalog

Weapon materials (iron, bronze, steel) SHALL reference Pliny's resource descriptions (sources, value, rarity).

#### Scenario: Player crafts an iron weapon

- **WHEN** a player crafts an iron gladius
- **THEN** the weapon's value reflects Pliny's iron economics (Book 34: iron sources, value)
- **AND** the weapon description references Spanish or Noric iron (known sources in Pliny's time)

#### Scenario: Player crafts a bronze weapon

- **WHEN** a player crafts a bronze xenon
- **THEN** the weapon's value reflects Pliny's bronze/copper economics (Book 34: copper sources, value)
- **AND** the weapon description references Cyprian or Spanish copper (known sources)