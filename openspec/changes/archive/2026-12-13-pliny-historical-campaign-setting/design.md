# Design

## Context

See proposal.md for motivation. The DM Engine has mechanical systems (combat, spells, conditions, inventory) but no worldbuilding layer. This change adds content data derived from Pliny the Elder's *Naturalis Historia*—a comprehensive 1st-century CE encyclopedia covering geography, natural history, ethnography, and Roman history.

Current state:
- Data directory: `data/rules/` contains conditions.json, spells.json, items.json
- No world-lore data exists yet
- LLM narrates fiction without historical/geographic grounding

Constraints:
- Content-only change: no code modifications
- Data must be structured for LLM consumption (JSON, queryable)
- Must be faithful to Pliny's accounts, not modern historical reconstructions
- Must be compatible with existing engine systems (campaign-state, location-movement)

## Goals / Non-Goals

**Goals:**
- Provide a complete geographic model of the Roman world (oikoumene) per Pliny
- Catalog peoples, cultures, and their relationships with Rome
- Include natural phenomena, creatures, and resources Pliny describes
- Establish historical timeline and naming conventions
- Structure data as JSON files that the LLM can reference during narration

**Non-Goals:**
- Implement world-lore querying APIs (LLM reads data directly)
- Modify existing engine mechanics (combat, spells, conditions unchanged)
- Create a campaign generator or adventure framework (out of scope)
- Add modern archaeological corrections to Pliny's claims (stay period-accurate)
- Implement map rendering or spatial queries (data is relational, not visual)

## Decisions

### D1: Data Structure — JSON files in `data/world/`

**Decision**: Store world-lore data as JSON files parallel to `data/rules/`, under `data/world/`.

**Rationale**:
- Consistent with existing rules-data pattern (versioned JSON, no code changes)
- LLM can read JSON directly without API layer
- Easy to extend and validate

**Alternatives considered**:
- SQLite database: overkill for static content, harder to version-control
- YAML: less standard for data files, JSON is project convention
- Markdown documents: harder to parse, less structured

### D2: File Organization — One file per lore category

**Decision**: Split world-lore into separate files:
- `regions.json` — geographic regions, provinces, cities
- `peoples.json` — cultures, ethnic groups, their customs
- `natural_history.json` — creatures, phenomena, resources
- `historical_timeline.json` — events, reigns, wars
- `naming_conventions.json` — onomastic rules for places and characters

**Rationale**:
- Each file is cohesive and independently useful
- Easier to maintain and extend
- LLM can load specific files as needed

**Alternatives considered**:
- Single monolithic file: too large, harder to navigate
- One file per region: too fragmented, hard to cross-reference

### D3: Schema — Relational links via IDs

**Decision**: Use ID-based references between files:
- Regions have `neighbor_ids` for adjacency
- Peoples have `region_ids` for homelands
- Events have `region_ids` for where they occurred
- Resources have `source_region_ids` for provenance

**Rationale**:
- Enables graph traversal (e.g., "what regions border Germania?")
- Avoids duplication (a region is defined once, referenced many times)
- Matches existing location-state pattern (LocationState.neighbors)

**Alternatives considered**:
- Denormalized (embed region data in each people): duplication, hard to update
- No links (flat data): LLM must infer connections, error-prone

### D4: Historical Accuracy — Pliny's perspective, not modern

**Decision**: Present data as Pliny understood it in c. 77 CE, including his errors and legends.

**Rationale**:
- Campaign is historical fiction, not a history textbook
- Pliny's worldview (monoceros exist, Nile is source of the Nile, etc.) is part of the setting's flavor
- Consistent with the engine's philosophy: LLM narrates, engine adjudicates rules

**Alternatives considered**:
- Modern corrections (e.g., "monoceros = rhinoceros"): breaks historical fiction premise
- Ambiguous claims (mark legends as "possibly false"): adds complexity without value

### D5: Data Scope — Core Pliny books, not exhaustive

**Decision**: Focus on Pliny's most campaign-relevant books:
- Books 3-6: Geography (regions, peoples, cities)
- Book 8: Natural history of land animals
- Book 10: Human history, tribes, milestones
- Book 12-19: Agriculture, resources, materials
- Books 33-37: Metals, gems, precious materials

Skip: Books 1-2 (cosmology), 7 (anthropology/teratology), 9 (marine animals), 11 (entomology), 13-17 (detailed agriculture), 20-32 (botany), 38-39 (mineralogy details)

**Rationale**:
- Covers 90% of campaign-useful content
- Avoids overwhelming scope (Pliny's 37 books = ~800 pages)
- Focuses on what LLM needs for narration: places, peoples, creatures, resources, events

**Alternatives considered**:
- All 37 books: too much content, diminishing returns
- Only geography (Books 3-6): misses creatures, resources, historical context

## Risks / Trade-offs

**Risk**: Pliny's geography is inaccurate by modern standards (e.g., India extends too far east, Nile sources wrong)  
**Mitigation**: Accept as intentional—the campaign is historical fiction set in Pliny's worldview, not modern geography

**Risk**: Data scope too narrow—campaigns need lore not in selected books  
**Mitigation**: Extend data files incrementally; JSON structure makes adding books easy

**Risk**: LLM hallucinates world-lore instead of reading data files  
**Mitigation**: Document in engine usage guide that LLM MUST reference `data/world/` for names, places, creatures; provide examples

**Risk**: Data is static—campaigns diverge from canon over time  
**Mitigation**: Accept as intended—LLM narrates within the framework, engine tracks state changes (campaign history diverges from Pliny)

**Trade-off**: Period-accurate vs. fun  
**Resolution**: Prioritize historical flavor, but allow mechanical flexibility (e.g., if Pliny says a creature is harmless but it's a campaign boss, engine can stat it as dangerous)

## Migration Plan

1. Create `data/world/` directory structure
2. Author JSON files in dependency order:
   - `regions.json` first (foundation)
   - `peoples.json` (references regions)
   - `historical_timeline.json` (references regions)
   - `natural_history.json` (standalone + region refs)
   - `naming_conventions.json` (standalone)
3. Validate JSON schemas and cross-references
4. Document usage in `data/world/README.md`

No rollback needed—additive change, no existing code modified.