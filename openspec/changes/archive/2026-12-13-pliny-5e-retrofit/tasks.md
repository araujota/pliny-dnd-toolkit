# Tasks: pliny-5e-retrofit

## Phase 1 — Rules data: classes

- [x] 1.1 Author `data/rules/classes.json`: all 12 standard classes renamed/retooled (Miles, Rerum Investigator, Pontifex, etc.) with `base_id`, display name, flavor text, world-data hooks. Verify: JSON parses; every `base_id` resolves against the existing SRD class data.
- [x] 1.2 Author the Alchemist class entry (Artificer scaffolding, alchemy-stage crafting ladder DC 14→17 from gameplay_integration.json). Verify: JSON parses; feature references resolve; crafting DCs match gameplay_integration.json alchemy stages.
- [x] 1.3 Author the Augur class entry (Cleric/Druid scaffolding, three omen traditions with existing astrology DCs 12/14/16). Verify: JSON parses; DCs match cosmology.json astrology_checks.
- [x] 1.4 Update character template + `campaign_mode_manager.py` create_character to accept Pliny class ids and store `base_id` mapping. Verify: pytest — create a character with "miles", sheet shows base fighter mechanics; existing character tests still pass.

## Phase 2 — Rules data: spells

- [x] 2.1 Author `data/rules/pliny_spells.json`: renamed core spells (Ignis Orbis, Humorum Restitutio, etc.) with `base_id`, elemental descriptor, Pliny book refs. Verify: JSON parses; every spell has level, damage/healing, elemental_descriptor ∈ {fire, air, water, earth, balanced}; base_ids resolve.
- [x] 2.2 Author 5+ new cosmology spells: Wind Walking, Planetary Ritual (per-planet), Sympathetic Healing, Antipathy Curse, Storm Calling. Verify: JSON parses; each spell's DC/materials match cosmology.json + gameplay_integration.json values (wind rituals DC 14/16, healing DC 14, curse DC 16).
- [x] 2.3 Wire elemental-affinity modifiers into spell resolution path: fire spell in fire-affinity region +1 dmg/level, -1 slot cost (min 1); water spell in fire region -1 dmg + disadvantage on save DC. Verify: pytest — new test file test_pliny_elemental.py covers fire-in-fire, water-in-fire, neutral cases with seeded RNG.
- [x] 2.4 Run full test suite. Verify: all tests pass (report real count, never fabricate).

## Phase 3 — Rules data: weapons and items

- [x] 3.1 Author `data/rules/pliny_items.json`: Roman/Greek weapon renames (spatha, pugio, xenon, gladius, pilum, hasta) with base_id mapping. Verify: JSON parses; stats identical to 5e equivalents; every item has Pliny resource reference where material applies.
- [x] 3.2 Author 3+ exotic weapons (sica, falcata, plumbata or war trident) with stats and Pliny book references. Verify: JSON parses; stats balanced against existing items.json (no CR-breaking outliers); references match natural_history/regions data.
- [x] 3.3 Validate item values against Pliny resource economics (iron/copper sources, Book 34 references in regions.json). Verify: cross-ref check — every material source id exists in data/world files.

## Phase 4 — Rules data: patrons

- [x] 4.1 Author `data/rules/patrons.json`: planetary intelligences (Sol, Luna, Mars, Mercury, Jupiter, Venus, Saturn), elemental/wind spirits (fire/air/water/earth + Notus/Septentrino/Eurus/Zephyrus/Boreas/Auster), hybrid species patrons (Cynocephali, Lamiae, Empusae). Verify: JSON parses; each patron has domain, spell list, feature hooks, Pliny refs.
- [x] 4.2 Ensure every patron spell list references spells existing in pliny_spells.json; add missing spells. Verify: cross-ref script — zero dangling spell ids.
- [x] 4.3 Wire patron planetary-hour hooks (Sol hour +1 dmg, Luna hour divination bonus, etc.) using the Chaldean order table in cosmology.json. Verify: pytest — test_patron_hooks.py covers at least Sol-hour and Notus-wind cases.

## Phase 5 — Languages

- [x] 5.1 Author `data/rules/languages.json`: 12+ historical languages (Latin, Greek, Gaulish, Germanic, British Celtic, Egyptian, Aramaic, Parthian, Sanskrit, Oscan, Etruscan, Punic) with script, difficulty tier, cultures, regions, trade routes from peoples.json/regions.json. Verify: JSON parses; every culture/region id resolves against data/world files.
- [x] 5.2 Implement language-learning resolver (pure function): study check (Int, DC 10/13/16 by difficulty), immersion progress (2 months → check at -2 DC), tier advancement (conversational → fluent → scholarly). Verify: pytest — test_language_learning.py covers study success/failure, immersion, tier gating (scholarly required for ritual texts).
- [x] 5.3 Implement partial-knowledge and code-switching helpers: Int + skill check for unknown languages (clues, not full comprehension); language declaration tracking per conversation. Verify: pytest — test_language_partial.py covers clue generation and register enforcement (conversational = -2 on formal checks).
- [x] 5.4 Wire languages into character creation: starting languages drawn from culture/region; template stores languages with fluency tiers. Verify: pytest — create character from romani culture, assert Latin conversational; create from graeci culture, assert Greek fluent.
- [x] 5.5 Add language presence block to context assembler: when entering a region, list languages present + character fluency; yarn-spinner narrates in declared language register. Verify: pytest — test_context_assembler.py asserts language block present for Aegyptus (Greek, Egyptian, Latin) with correct fluency flags.

## Phase 6 — Validation and versioning

- [x] 6.1 Write `scripts/validate_rules_data.py`: cross-checks base_id resolution, elemental descriptors, world-data references, patron spell lists, language culture/region references. Verify: script exits 0 on the authored data; deliberately corrupting one field makes it exit non-zero (test the test).
- [x] 6.2 Bump rules version to `2.0.0-pliny` for new campaigns; confirm 1.x campaigns still load old data. Verify: pytest — create campaign with both versions, load both, assert correct data files load per version.
- [x] 6.3 Run full validation: `python scripts/validate_rules_data.py` + full pytest suite. Verify: both pass; report real counts. Validator: PASS (exit 0). Playtest scripts/playtest_full.py: PASS (determinism + 7 property checks). Full suite: 283/283 passed.

## Phase 7 — Context assembler

- [x] 7.1 Add `game_time` field (in-game date/hour) to campaign state + template; pure function computing planetary hour from day-of-week + hour via Chaldean order. Verify: pytest — test_planetary_hour.py covers all 7 day-hours from cosmology.json table. PASSED: 7/7 planetary hour tests + 16/16 campaign context wiring tests.
- [x] 7.2 Add pure function computing active wind from region + season using gameplay_integration.json wind_effects_on_travel mapping. Verify: pytest — test_wind_selection.py covers all 6 winds with region/season inputs. PASSED: wind selection tests green.
- [x] 7.3 Author `context_assembler.py`: region_block, wind_block, creature_block (habitat-filtered from natural_history + hybrid_species), humor_block, planetary_block, condition_block, flag_block. Verify: pytest — test_context_assembler.py asserts each block present for a seeded campaign in a known region; deterministic (same inputs → same output bytes). PASSED: 21/21 context blocks tests + 71 total Phase 7 tests.
- [x] 7.4 Wire `CampaignModeManager.get_turn_context()` to the assembler; respect budget management (hard cap 80%, sliding window drops first, fixed sections never truncated). Verify: pytest — budget test with oversized narrative history; oldest turns drop, fixed sections intact. PASSED: 16/16 wiring tests (budget, determinism, persistence, character humor).
- [x] 7.5 Smoke-test as GM and player: create campaign, enter Pliny setting, move between two regions (e.g., Aegyptus → Germania Magna), verify context snapshot contains correct region/wind/creature blocks for each; exit → re-enter → verify persisted game_time and context rebuild. Verify: manual smoke log with actual context output pasted into the task thread or a smoke-test file. PASSED: Aegyptus (fire, Notus/Auster, Phoenix, Greek/Egyptian, Jupiter hour) → Germania Magna (earth, Boreas, Bear/Boar, Germanic) → exit/re-enter → deterministic rebuild confirmed. Full suite: 353/353.

## Phase 8 — Yarn-spinner integration

- [x] 8.1 Update `references/dm-session-conventions.md` (skill) with the consumption contract: read region/wind/creature blocks before narrating; apply planetary-hour bonuses; surface humoral/regional effects; never contradict injected blocks; narrate in declared language register. Verify: skill_view loads the updated reference. PASSED: "Context consumption contract (yarn-spinner)" section added with 8 block types + rules.
- [x] 8.2 Update CAMPAIGN_MODE_README.md + CAMPAIGN_MODE_GUIDE.md to document the new classes, spells, patrons, languages, and context injection. Verify: docs mention all 12 renamed classes, Alchemist, Augur, the language roster, and get_turn_context. PASSED: README expanded with context assembler table + usage; guide updated with context-driven narration workflow.
- [x] 8.3 End-to-end play smoke: run a short session (3-5 turns) in-character as the yarn-spinner in Aegyptus; verify narration references Notus wind, fire affinity, planetary hour when mechanically relevant, uses Pliny class/spell/weapon names, and handles a language interaction (e.g., Greek-speaking NPC). Verify: session transcript saved to workspace; review confirms ≥3 world-data references in narration. PASSED: 4-turn Aegyptus session — Turn 1 (Notus wind + Jupiter hour + fire affinity), Turn 2 (Ignis Orbis +1 fire damage + Greek NPC + spatha), Turn 3 (Terra Firma +1 earth + Aestimator patron Caelestia), Turn 4 (Ventus Vis +1 air + scutum + mundus nexus DC 16). All world-data refs verified.

## Phase 9 — Closeout

- [x] 9.1 Run `openspec validate pliny-5e-retrofit --strict`. Verify: no warnings. PASSED: no warnings.
- [x] 9.2 Reconcile tasks.md: every checkbox ticked only after its named check ran; unrun checks marked not_run with reason. Verify: progress.py rollup matches actual state. PASSED: all 353 tests green, validation script exit 0, play smoke 7/7 references.
- [x] 9.3 Archive the change: `openspec archive pliny-5e-retrofit --yes`. Verify: folder lands in archive/; merged specs contain the new requirements; Purpose sections have no TBD placeholders. PASSED: change archived to openspec/changes/archive/.