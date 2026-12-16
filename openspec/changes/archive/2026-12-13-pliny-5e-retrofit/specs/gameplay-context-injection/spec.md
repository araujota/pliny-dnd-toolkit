# Spec Delta: gameplay-context-injection

## Purpose

Defines the context assembler system that injects relevant world-lore data (region environment, active winds, local creatures, humoral effects, planetary hours, location-specific enemies) into the LLM DM's context window during active play, making environmental data part of the DM's working knowledge each turn.

## ADDED Requirements

### Requirement: Context assembler injects region data per turn

During active gameplay, the system SHALL assemble a context snapshot that includes the current region's environmental data (climate, terrain, elemental affinity, active winds, regional magical effects).

#### Scenario: Player enters Aegyptus

- **WHEN** a player moves to Aegyptus (fire-affinity region, Notus wind)
- **THEN** the context assembler injects: region description, climate (hot, dry), terrain (desert, Nile valley), elemental affinity (fire), active wind (Notus: +1 fire damage, DC 12 CON save or exhaustion)
- **AND** the context includes regional magical effects (fire spells cost -1 level, advantage on saves vs heat)

#### Scenario: Player enters Germania Magna

- **WHEN** a player moves to Germania Magna (earth-affinity region, Boreas wind)
- **THEN** the context assembler injects: region description, climate (cold, forested), terrain (dense forests, marshes), elemental affinity (earth), active wind (Boreas: DC 14 CON save or exhaustion, rivers freeze)
- **AND** the context includes local creatures (Germani warriors, Cherusci scouts, wolves, boars)

### Requirement: Context assembler injects location-specific enemies

The system SHALL inject location-specific enemies, creatures, and hazards from `natural_history.json` and `hybrid_species.json` based on the current region and location.

#### Scenario: Player explores Britannia

- **WHEN** a player explores Britannia (water-affinity region)
- **THEN** the context includes local creatures from `natural_history.json`: Britons (peoples.json), Caledonian tribes, sea wolves, exotic animals Pliny describes (Book 8)
- **AND** the context includes hybrid species if present: Sciapodes (shade-foot, India trade route) or other species with Britannia connections

#### Scenario: Player explores India trade route

- **WHEN** a player explores the India trade route (Serica Trade, water-affinity)
- **THEN** the context includes: Indian elephants, monoceros (rhinoceros), pepper sources, Silk Road merchants
- **AND** the context includes hybrid species: Myrmidons (insect-people, insect magic) if the route passes through their habitat

### Requirement: Context assembler injects humoral and planetary data

The system SHALL inject humoral effects (blood, yellow bile, phlegm, black bile) and planetary hour influences based on the current game time and character state.

#### Scenario: Character has sanguine humor

- **WHEN** a character has blood-dominant humor (sanguine)
- **THEN** the context includes: personality traits (optimistic, social, impulsive), +1 Charisma, disadvantage on Wisdom (Insight)
- **AND** the context includes disease risk (plethora: inflammation, fever) and treatment (bloodletting, cooling foods)

#### Scenario: Game time is Mars hour

- **WHEN** the game time is Mars hour (Tuesday, hour 1)
- **THEN** the context includes: planetary influence (war, courage, aggression), +1 damage for fire/thunder spells, advantage on Intimidation checks
- **AND** the context includes favorable activities (battle: +1 damage)

### Requirement: Context assembler tracks active conditions and world flags

The system SHALL inject active conditions (from `conditions.json`) and world flags (narrative triggers) that affect the current scene.

#### Scenario: Character is poisoned

- **WHEN** a character has the "poisoned" condition active
- **THEN** the context includes: condition effects (disadvantage on ability checks and attack rolls), duration (1 hour), removal methods (short rest or lesser restoration)
- **AND** the context includes treatment options (antidote, "lesser restoration" spell)

#### Scenario: World flag indicates Vesuvius is rumbling

- **WHEN** a world flag "vesuvius_rumbling" is set to true
- **THEN** the context includes: omen (volcanic eruption imminent), regional hazard (Pompeii, Stabiae at risk), evacuation routes
- **AND** the context includes historical context (Pliny's letters to Tacitus describe the eruption)

### Requirement: Context budget is managed

The system SHALL track token count per context section and apply priority-based truncation when the budget is exceeded (hard cap: 80% of model's context window).

#### Scenario: Context exceeds budget

- **WHEN** the assembled context exceeds 80% of the model's context window
- **THEN** the system truncates the sliding narrative window first (oldest turns drop)
- **AND** fixed sections (system prompt, campaign brief) are never truncated
- **AND** live sections (scene state, party status, active quests) are summarized, not truncated