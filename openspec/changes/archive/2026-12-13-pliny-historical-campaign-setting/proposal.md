# Proposal

## Why

The DM Engine currently has mechanical systems (combat, spells, conditions, inventory) but no worldbuilding context. A campaign needs a setting: geography, cultures, history, races, and natural world that ground the fiction. This change establishes a historical-fiction world modeled on Pliny the Elder's *Naturalis Historia* (c. 77 CE)—the Roman encyclopedia of the natural world, peoples, and phenomena. Pliny's work provides period-accurate names, place descriptions, ethnographic claims, and natural philosophy for a Greco-Roman historical setting.

## What Changes

This is a **content-only change**: new data files and documentation, no code modifications. The engine's mechanical systems (HP, dice, combat, conditions) remain unchanged; this adds the worldbuilding layer the LLM will draw from when narrating.

New data files:
- Geographic regions and locations (Roman Empire provinces, known world per Pliny)
- Peoples and cultures Pliny describes (Gauls, Germans, Britons, Egyptians, Ethiopians, etc.)
- Natural phenomena, creatures, and resources he catalogs
- Historical timeline and world events he references
- Naming conventions for places, characters, and factions

## Capabilities

### New Capabilities

- `world-lore`: Geographic, cultural, historical, and natural world data derived from Pliny's *Naturalis Historia*. Covers regions, peoples, creatures, resources, and historical context for historical-fiction campaigns.

### Modified Capabilities

None. This change adds content data without modifying existing mechanical capabilities.

## Impact

- New data directory: `data/world/` with lore files
- No code changes to `src/dm_engine/`
- No changes to existing specs (campaign-state, combat-engine, etc.)
- LLM will reference world-lore data when generating fiction, NPC dialogue, and campaign context