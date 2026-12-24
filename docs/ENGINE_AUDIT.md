# World-engine integration audit (first pass)

Baseline: main commit `566b983`. This pass prioritizes actually consuming the
existing authored content, data integrity, and the agent-facing campaign entry
point rather than adding a large amount of untested lore.

## Findings and changes

| Area | Finding in baseline | First-pass result |
| --- | --- | --- |
| Installation | Launcher, CLI and campaign manager assume a home-directory checkout; 21 test setup errors in a normal fresh clone | Checkout-relative paths; all pre-existing tests run |
| Rules | Mechanical RulesData sees six legacy spells and ten legacy items; none of the 13 Pliny spells or 13 Pliny equipment/weapon entries | Explicit Pliny overlay; 19 spells and 35 equipment/trade-item definitions with stable IDs, legacy loading preserved; 40 magic objects remain separate authored entries |
| Narrative | Current turn receives region description and climate but not major cities, regional resources, campaign hooks, people, or era; saved spells and equipment also absent | Additional budget-prioritized lore, character sheet and dated setting blocks; explicit catalog queries |
| Travel | Context defaults permanently to starting region; four clearly mistyped neighbor references | Persisted current region; four corrected references; unresolved destinations remain visible in data |
| Natural history | Candidates are just names and CR strings; universal wolf excluded by exact region filter | Stable IDs, numeric fractional CR, reproducible region/CR-filtered selection; catalog NPC state and CombatEngine specs from authored stats |
| Regional modifiers | 16 of 32 region IDs omitted from mechanical affinity table; geography and gameplay tables sometimes disagree | One canonical mechanical lookup, existing integration-table precedence, geography fallback for omitted regions |
| Loot | Eight of nine magic-theme strings match no items; fallback silently ignores those themes. 14 of 27 distinct mundane IDs lack an item definition | Curated explicit IDs for eight regions; Germania explicitly global until regional magic loot authored. Preserve rarity, with global fallback if no item of that rarity. 12 mundane definitions added; two nonfunctional magical placeholders replaced with existing gear. All 25 resulting mundane IDs resolve. |
| Containers | Unthemed regions emit no mundane goods even when item count rolled | Generic base loot fallback |
| Campaign rewards | Loot integration helpers are not called by manager/CLI; no persistent claim identity | Explicit accessible-container action awards existing generator results to the active character, writes claim and character together and returns same receipt on retry |
| Persistence | Character IDs collide within one second; active character not restored upon reload; save timestamp written after file write | Unique IDs, restore/clear character when changing campaigns, timestamp saved, atomic replacement of complete JSON file |
| Combat and economy | Defeated units can still take turns; repeat end emits duplicate events; negative inventory transfers/conversion can corrupt balances | Skip defeated turns, reject duplicate combatant IDs/invalid quantity and self-transfer, idempotent encounter completion, currency conversion validation |

The expanded catalog is read-only. `creature_combatant` uses listed average
HP, first (baseline) AC, ability scores and first speed; it does not parse
prose powers or alternative AC modes. The narrator selects which entities
actually participate in combat and persists the returned state as appropriate.
The loot claim action assumes the narrator has established lawful in-game
access; it is not a lockpicking or visibility check. JSON campaigns remain
single-writer; do not run parallel writers against the same save.

The updated loot tables intentionally change newly generated results from the
old algorithm. Existing claimed-loot receipts are saved; this is not a claim
of byte-identical replay across revisions.

## Unresolved, prioritized next work

1. **One authoritative campaign runtime.** The JSON CampaignModeManager used
   by the launcher and the separate SQLite CampaignStore/CombatEngine/event
   log still represent different state models. Combat in-memory encounter state
   is not durably resumed through the launcher. Establish a single owner of
   HP, slots, inventory, currency, location, XP and encounter state; migrate
   legacy saves explicitly and test one end-to-end session through that owner.
2. **Typed effects instead of executable-sounding prose.** SpellMutator
   expends slots but does not resolve spell definitions, targets or damage.
   Creature abilities, the seven new rituals, magic-object effects, class
   hooks, ley lines and the patron benefit descriptions are primarily prose.
   Keep unsupported effects narrator-adjudicated and explicitly labelled.
   Add structured effects/action definitions with validation and implement
   a small supported set (healing, attack, save, status, time, resource cost)
   before expanding spell lists. No parsing arbitrary effect text into state changes.
3. **Full progression and economy integration.** The progression file has
   42 subclasses across 14 class groups, but only two complete class-feature
   group entries and four racial-trait keys; some cultures use different
   identifiers. Equipment and inventory are separate fields in old JSON
   saves; avoid treating them as two sources of item truth. Add stable item
   and spell IDs to character creation and leveling, and calculate derived
   AC, HP, proficiencies and spell slots from actual rules.
4. **A connected world graph.** After resolving the obvious aliases, 26
   neighbor references still point to 21 distinct uncatalogued destinations.
   Some are intended unmapped regions/open terrain, others are missing regions.
   Distinguish map nodes, routes and narrative leads before enforcing travel.
   Use explicit adjacency, travel clocks and event-based changes. Canonicalize
   resource IDs, region loot themes and gem values; Germania needs actual
   regional magic-item definitions rather than fabricated tags.
5. **Replay and validation.** Snapshot replay currently applies all events
   again rather than using a snapshot watermark and covers only some mutation
   types. State persistence and event append are separate operations; atomic
   JSON replacement does not make SQLite events transactional. Add a real
   save/reload/replay equality test including spell slots, transfers, loot,
   conditions, world time and encounters. Some existing probabilistic loot
   tests assert only list types; strengthen them with explicit invariants
   rather than relying on a growing count of smoke tests.
6. **Agent protocol / packaging.** The console-script entry point in the
   installed Python package is a placeholder. The supported launch path is
   currently `python campaign_launcher.py` in a source checkout. Package rule
   data and an explicit JSON tool/API contract with a single engine state
   owner before treating the toolkit as a standalone agent tool service.

## Verification

Run:
```sh
uv sync
uv run python -m pytest -q
uv run python scripts/validate_rules_data.py
```

The new regression suite checks real authored IDs, spell/equipment lookup,
region and character context across save/reload, deterministic candidates,
combatant stat conversion, loot table integrity, region affinity consistency,
repeat claims, and inventory/currency invariants. See
`tests/test_world_engine_audit.py`. No live Hermes campaign, external model,
or existing user saves were touched.
