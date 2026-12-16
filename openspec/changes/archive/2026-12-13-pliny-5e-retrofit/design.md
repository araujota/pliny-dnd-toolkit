# Design: pliny-5e-retrofit

## Context

The engine (SPEC.md v0.1.0-draft) splits truth: engine owns mechanics, LLM owns fiction. World-lore JSON (9 files in `data/world/`) already carries elemental affinities, winds, humors, planetary hours, sympathy/antipathy, and hybrid species — but nothing consumes them during play, and the playable kit (`data/rules/`) is generic 5e. The campaign layer (`campaign_mode_manager.py`) persists state to JSON but has no context assembler yet.

## Decisions

### D1 — Renames are presentation-layer, mechanics stay 5e

Class/spell/weapon renames map 1:1 onto existing 5e mechanics (same dice, same features, same slots). Rationale: the rules engine, tests, and SRD-derived data all assume 5e mechanics; retooling mechanics would break the deterministic-replay gate and every existing test. The Pliny adaptation is therefore **data + presentation**, with new mechanics only where a genuinely new class/spell is added (Alchemist, Augur, cosmology spells), which extend the existing resolver interfaces rather than replacing them.

Each renamed entry carries `base_id` (the 5e id it maps to) so the engine can resolve mechanics generically:

```json
{
  "id": "miles",
  "display_name": "Miles",
  "base_id": "fighter",
  "flavor": "Roman soldier; service in the legions or auxiliary cohorts",
  "hooks": {"region_combat_bonus": {"fire": "+1 damage", "earth": "+1 damage"}}
}
```

### D2 — New classes use existing class scaffolding

- **Alchemist** maps onto Artificer-style scaffolding (infusions → alchemical reagents, prepared spell list → alchemical formulas keyed to the four alchemy stages). Crafting checks use the existing alchemy DC ladder in `gameplay_integration.json` (nigredo 14 → rubedo 17).
- **Augur** maps onto Cleric/Druid-style scaffolding (domains → omen traditions: Egyptian decans, Greek Hellenistic, Chaldean). Divination features use the existing astrology checks (horoscope DC 12, decan DC 14, omen DC 16) and planetary-hours table already in the data.

No new resolver types are required: both classes resolve through ability checks, spell-like features, and skill checks the engine already implements.

### D3 — Patrons replace, not extend

Warlock patron options become exclusively Pliny cosmology entities (planetary intelligences, elemental/wind spirits, hybrid species). Standard 5e patrons (Fiend, Archfey, Great Old One) are removed from the Pliny ruleset version. Patron features reuse existing warlock feature slots (Pact Boon at 3, thin list at 6/14) with domain-flavored names and world-data hooks.

### D4 — Context injection lives in the campaign layer, not the rules engine

The rules engine stays pure (no I/O, per project constraints). The context assembler is a new module (`context_assembler.py`) consumed by `campaign_mode_manager.py`:

```
CampaignModeManager.get_turn_context() ->
    ContextSnapshot:
      region_block      ← regions.json entry for current location
      wind_block        ← cosmology.json winds mapped to region + season
      creature_block    ← natural_history.json + hybrid_species.json habitat-filtered
      humor_block       ← character's dominant humor from cosmology.json
      planetary_block   ← game-time → planetary hour → influences
      condition_block   ← active conditions from engine state
      flag_block        ← world flags relevant to scene
```

Assembly is deterministic given (campaign state, game time, region): same inputs → same context text. This keeps the deterministic-replay gate intact — context is a projection (SPEC.md P4), never a source of truth.

### D5 — Game clock drives planetary hours and winds

The campaign state gains a `game_time` field (in-game date/hour). Planetary hour is computed from the day-of-week + hour index using the Chaldean order already in `cosmology.json`. Wind selection uses region → prevailing wind mapping from `gameplay_integration.json` `wind_effects_on_travel`, with season as a modifier. Both computations are pure functions in the context assembler, unit-tested.

### D6 — Data files, validation, and versioning

New files under `data/rules/`: `classes.json`, `pliny_spells.json`, `pliny_items.json`, `patrons.json`. All follow the existing dict-wrapper convention (`{"metadata": ..., "<plural>": {...}}` keyed by id). A validation script (`scripts/validate_rules_data.py`) cross-checks:

- every `base_id` resolves to a real 5e entry in the SRD-derived data
- every `elemental_descriptor` ∈ {fire, air, water, earth, balanced}
- every region/creature/hybrid reference resolves to an id in `data/world/`
- every patron's spell list references spells that exist in `pliny_spells.json`

Rules version bumps to `2.0.0-pliny` for campaigns created after this change; existing campaigns keep `1.x` and load the old data (version tracking already exists per rules-data spec).

### D7 — Yarn-spinner consumption contract

The context snapshot is rendered as structured markdown blocks with stable section headers. The DM session conventions reference (`references/dm-session-conventions.md` in the skill) is updated so the yarn-spinner is instructed to:

1. Read the region/wind/creature blocks before narrating any scene.
2. Apply the planetary-hour bonuses when resolving timed activities.
3. Surface humoral conditions and regional effects in narration when mechanically relevant.
4. Never invent environmental facts (wind, weather, creatures) that contradict the injected blocks — engine data wins.

### D8 — Language system design

**Roster:** Real historical languages attested in Pliny's world, drawn from the existing `peoples.json` language fields:

| Language | Script | Difficulty | Cultures |
|---|---|---|---|
| Latin | Latin alphabet | Common | Romani, Latini |
| Greek (Attic/Koine) | Greek alphabet | Common | Graeci, Romani (education) |
| Gaulish | Latin alphabet (limited) | Rare | Galli, Belgae |
| Germanic | Runes (limited) | Rare | Germani |
| British Celtic | Greek alphabet (limited) | Rare | Britannii |
| Egyptian | Hieroglyphic/Demotic/Coptic | Exotic | Aegyptii |
| Aramaic | Aramaic script | Rare | Parthi, Syri, trade routes |
| Parthian | Pahlavi script | Exotic | Parthi |
| Sanskrit | Devanagari ancestor | Exotic | Gymnosophistae, India trade |
| Oscan | Oscan alphabet | Rare | Samnites |
| Etruscan | Etruscan alphabet | Exotic | Etrusci (inscriptions only) |
| Punic | Punic alphabet | Rare | Carthaginians, Africa provinces |

**Mechanic:**

1. **Study:** Downtime action (1 week) → Int check (DC 10 common / 13 rare / 16 exotic) → success grants conversational tier.
2. **Immersion:** 2 months in region → automatic progress (check at -2 DC).
3. **Tiers:** Conversational (broken speech, -2 on formal checks), fluent (normal use), scholarly (literary/ritual register, required for magical/religious texts).
4. **Partial knowledge:** Encountering unknown language → Int + skill check (DC per difficulty) → narrative clues (names, numbers, key concepts) but not full comprehension.
5. **Code-switching:** Character declares which language they speak; engine tracks fluency vs. NPC language; yarn-spinner narrates in declared register.

**Data structure:** `data/rules/languages.json`:

```json
{
  "id": "latin",
  "display_name": "Latin",
  "script": "Latin alphabet",
  "difficulty": "common",
  "cultures": ["romani", "latini"],
  "regions": ["italia", "africa", "hispania"],
  "trade_routes": ["mediterranean-sealanes", "amber-road"],
  "starting_fluency": null
}
```

**Integration:**

- Character creation: starting languages drawn from culture/region (e.g., Roma → Latin; Athenaeus-born → Greek).
- Context assembler: when a character enters a region, the context block lists languages present (from `languages.json` region/trade-route fields) and the character's fluency in each.
- Yarn-spinner: narrates in declared language; engine enforces register (conversational = broken, scholarly = literary).

**Scripts:** Egyptian hieroglyphs (Unicode block), Greek (polytonic), Aramaic (Hebrew square script ancestor), Pahlavi (book Pahlavi), Devanagari — all renderable in plain text/Telegram. Dead scripts (Etruscan, Oscan) use Unicode where available or transliteration notes.

**Why this matters:** The 5e "Common" language is a fiction; in the Pliny setting, Latin *is* Common in the Mediterranean, but Greek, Aramaic, Gaulish, Egyptian, and Punic are real competing lingua francas. Making language concrete turns it from a checkbox into a gameplay mechanic: players decide whether to invest downtime in Greek for eastern campaigns, Gaulish for Gallic allies, or Egyptian for temple access.

## Risks / tradeoffs

- **Renamed spells may confuse players who know 5e.** Mitigation: every display name carries the base spell in a subtitle ("Ignis Orbis — fireball equivalent").
- **Context blocks may bloat the prompt.** Mitigation: D4's projection is region-scoped and filtered; budget management per SPEC.md §4.3 (hard cap 80%, sliding window drops first).
- **Two rules versions coexist.** Mitigation: version tracking already implemented; validation script runs per-version.
- **Non-Latin scripts may not render on all clients.** Mitigation: Telegram renders Unicode reliably; fallback to transliteration with script name noted (e.g., "hieroglyphs: 𓂾𓈖𓆑 — transliterated: nfr").

## Migration

No data migration needed: new files are additive; existing `spells.json`/`items.json`/`conditions.json` stay for 1.x campaigns. Campaign templates gain optional `rules_version: "2.0.0-pliny"` and `game_time` fields.