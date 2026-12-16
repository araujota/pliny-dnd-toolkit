# Proposal

## Why

The world-lore data (regions, peoples, creatures, cosmology, hybrid species) is complete, but the playable kit is still generic D&D 5e: classes, spells, weapons, and patrons are fantasy-standard with no connection to Pliny's *Naturalis Historia*. Players in a Pliny campaign fight goblins in medieval armor instead of Gallic chieftains with Roman gladii, cast fireball without reference to the region's elemental affinity, and the yarn-spinner (LLM DM) has no structured way to pull environmental data (winds, humors, planetary hours, regional effects, location-specific creatures) into active play. This change adapts the full 5e kit to the Pliny setting and wires world data into live gameplay context.

## What Changes

- **Classes**: Rename/retool 5e classes to fit Roman-world roles (e.g., Fighter → Miles, Wizard → Rerum Investigator/Natural Philosopher, Cleric → Pontifex, Warlock → Patron-bound agent of a celestial or natural force). Add 1-2 new classes native to the setting (e.g., Alchemist, Augur).
- **Spells**: Rename spells to fit Pliny's natural-magic framing (elemental magic, sympathy/antipathy, astrology). Replace fantasy spell names with period-appropriate alternatives. Add new spells derived from Pliny's cosmology (wind-walking, planetary rituals, humoral treatment).
- **Weapons/Equipment**: Rename standard weapons to Roman/Greek equivalents (gladius, pilum, hasta, xenon/xiphos). Add exotic weapons from Pliny's accounts (sica, falcata, war tridents).
- **Patrons/Higher entities**: Replace standard warlock patrons (Fiend, Great Old One, etc.) with Pliny cosmology entities: planetary intelligences (Sol, Luna, Mars), elemental spirits, natural forces (winds, sympathies), hybrid species patrons.
- **Languages**: Real historical languages with renderable scripts (Latin, Greek, Gaulish, Egyptian hieroglyphs, Aramaic, Parthian Pahlavi, Sanskrit...) replacing generic "Common". Concrete language-learning mechanic: study/immersion with measurable progress, proficiency tiers (conversational/fluent/scholarly), partial knowledge and code-switching. Languages tie to world data so regions auto-suggest which languages are present.
- **World integration**: Extend `gameplay_integration.json` to cover all new classes/spells/items/languages. Ensure every mechanical hook references the appropriate world data (region elemental affinity, wind effects, humoral balance, planetary hours, language presence).
- **Context injection**: Build a context assembler that, during active play, injects relevant world data (current region's environment, active winds, local creatures, humoral effects, planetary hour) into the LLM's context window each turn. This makes environmental/terrain/location-specific enemies part of the DM's working knowledge, not just a reference file.

**Out of scope**:
- Grid/tactical combat layer (already out of scope per SPEC.md §13).
- Full NPC stat blocks for every Pliny creature (only creatures with gameplay hooks get stats).
- Rules engine changes (this is content + context assembler, not resolver logic).

## Capabilities

### New Capabilities

- `pliny-classes`: Renamed/retooled classes with Roman-world roles, new native classes, mechanical hooks tied to world data.
- `pliny-spells`: Renamed/new spells with Pliny framing, elemental/sympathetic/astrological hooks.
- `pliny-weapons`: Roman/Greek weapon names and stats, exotic weapons from Pliny's accounts.
- `pliny-patrons`: Warlock patrons from Pliny cosmology (planetary intelligences, elemental spirits, natural forces).
- `pliny-languages`: Real historical languages with renderable scripts; concrete learning mechanic (study/immersion, proficiency tiers, partial knowledge, code-switching); language presence tied to world data.
- `gameplay-context-injection`: Context assembler that injects region/environment/creature/humor/planetary data into LLM context during active play.

### Modified Capabilities

- `world-lore`: Extend to cover new mechanical hooks (classes reference region data, spells reference cosmology, weapons reference resources).
- `rules-data`: New data files for pliny-classes, pliny-spells, pliny-weapons, pliny-patrons (versioned JSON, not hardcoded).

## Impact

- **Data files**: New files in `data/rules/` (classes.json, pliny_spells.json, pliny_items.json, patrons.json). Extend `data/world/gameplay_integration.json` to cover new mechanical hooks.
- **Context assembler**: New module or extension to campaign_mode_manager that assembles environment/creature/wind/humor/planetary context per turn.
- **Campaign templates**: Update character template to reference new class names.
- **Tests**: Unit tests for context injection (verify correct data injected per region/turn). Smoke-test new classes/spells/items as GM and player.
- **No engine code changes**: Rules resolvers stay pure; this is content + context assembly, not resolver logic.