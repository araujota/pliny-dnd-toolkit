# world-lore Specification

## Purpose

Provides worldbuilding data derived from Pliny the Elder's *Naturalis Historia* (c. 77 CE) for historical-fiction campaigns set in the Roman world. Covers geography, peoples, natural phenomena, creatures, resources, and historical context that the LLM references when narrating.

## Requirements

### Requirement: Geographic regions and locations

The world-lore data SHALL provide a geographic model of the known world (oikoumene) as described by Pliny, including Roman provinces, trade routes, cities, natural features (rivers, mountains, deserts), and regions beyond imperial borders.

#### Scenario: Campaign starts in a named province
- **WHEN** a campaign is initialized with a starting location
- **THEN** the location is a real place from Pliny's geographic descriptions (e.g., "Gallia Narbonensis", "Aegyptus", "Britannia")
- **AND** the location includes period-accurate neighbors, terrain, and trade connections

#### Scenario: Character travels between regions
- **WHEN** a character moves from one location to an adjacent location
- **THEN** both locations are historically plausible as connected in Pliny's geography
- **AND** travel time and hazards match the terrain and distance Pliny describes

### Requirement: Peoples and cultures

The world-lore data SHALL include ethnographic descriptions of peoples Pliny catalogs: Gauls, Germans, Britons, Spaniards, Egyptians, Ethiopians, Parthians, and others. Each culture includes physical appearance, customs, social structure, famous cities, and relationships with Rome.

#### Scenario: Character encounters a foreign culture
- **WHEN** a character interacts with an NPC from a specific culture
- **THEN** the NPC's appearance, customs, and speech patterns match Pliny's descriptions of that people
- **AND** the culture has distinct mechanical traits (skills, languages, resource access)

#### Scenario: Campaign explores cultural conflicts
- **WHEN** a campaign involves tensions between cultures (e.g., Rome vs. Germania)
- **THEN** the lore data provides historical context for the conflict
- **AND** cultural attitudes toward Rome, trade, and war are consistent with Pliny's accounts

### Requirement: Natural phenomena and creatures

The world-lore data SHALL catalog natural phenomena and creatures Pliny describes: monsters, exotic animals, unusual weather, geological events, and botanical knowledge. These are presented as Pliny understood them in the 1st century CE, blending observation and legend.

#### Scenario: Character encounters a legendary creature
- **WHEN** a campaign features a creature from Pliny's bestiary (e.g., monoceros, manticore, dragon)
- **THEN** the creature's description, habitat, and behavior match Pliny's Natural History Book 8 or 10
- **AND** the creature has mechanically consistent stats derived from its lore

#### Scenario: Campaign experiences natural hazards
- **WHEN** a campaign encounters earthquakes, volcanic eruptions, floods, or unusual weather
- **THEN** the event is consistent with Pliny's descriptions of natural forces (e.g., Vesuvius before 79 CE)
- **AND** the hazard's mechanics (damage, conditions, aftermath) match its severity in Pliny's account

### Requirement: Resources and trade goods

The world-lore data SHALL include resources Pliny catalogs: metals, gems, textiles, spices, agricultural products, and luxury goods. Each resource includes known sources (mines, regions, trade routes), market value, and rarity.

#### Scenario: Character seeks a valuable resource
- **WHEN** a campaign involves a quest for gems, spices, or exotic materials
- **THEN** the resource is historically plausible for the region (e.g., "Sarmatian pearls", "Indian pepper", "Spanish gold")
- **AND** the resource's value and availability match Pliny's economic descriptions

#### Scenario: Campaign involves trade routes
- **WHEN** a campaign follows a trade route (Silk Road, incense route, Amber Road)
- **THEN** goods available along the route match Pliny's descriptions of what flows through that region
- **AND** prices, tariffs, and hazards reflect historical trade conditions

### Requirement: Historical timeline and world events

The world-lore data SHALL provide a historical timeline of events Pliny references: Roman emperors, wars, founding dates, plagues, and natural disasters. Campaigns can be set at any point in this timeline.

#### Scenario: Campaign set during a specific reign
- **WHEN** a campaign is set during the reign of an emperor Pliny mentions (e.g., Nero, Vespasian, Titus)
- **THEN** the political landscape matches Pliny's historical context (senate power, provincial governance, military campaigns)
- **AND** named historical figures (generals, governors, scholars) can appear as NPCs

#### Scenario: Campaign references historical events
- **WHEN** a campaign mentions a war, disaster, or cultural event from Pliny's time
- **THEN** the event is historically accurate to Pliny's accounts (e.g., Jewish Revolt, eruption of Vesuvius, Parthian campaigns)
- **AND** the event's impact on the campaign region is consistent with historical outcomes

### Requirement: Naming conventions

The world-lore data SHALL provide naming conventions for places, characters, and factions that match Pliny's linguistic context: Latin place names, Greek influences, local names transliterated into Latin, and culturally appropriate personal names.

#### Scenario: Campaign generates random NPC names
- **WHEN** a campaign needs a name for an NPC from a specific culture
- **THEN** the name follows Pliny's onomastic conventions (Roman citizens vs. peregrini, Greek vs. barbarian naming)
- **AND** the name is culturally appropriate for the NPC's region and social status

#### Scenario: Campaign names a new location
- **WHEN** a campaign needs a name for a settlement, landmark, or natural feature
- **THEN** the name follows Latin or local naming conventions Pliny describes
- **AND** the name is consistent with Roman colonial practice (e.g., "Colonia Augusta", "Marsala", "Monte Vesuvius")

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
