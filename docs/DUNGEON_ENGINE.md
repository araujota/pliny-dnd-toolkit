# Procedural dungeon engine (Pliny 79 CE)

The dungeon is an authoritative saved, named **cell graph**, not a sequence of rooms invented by the narrator. It uses the same campaign JSON transaction, real player and named-NPC sheets, encounter director, creature variants and regional loot catalogs as the rest of Pliny. No default campaign contains a pre-generated dungeon.

## Choosing a site

Ordinary hospitality, public worship and a single street brawl do not need a map. When the party enters an enemy-held or credibly dangerous complex, check saved sites and resume the existing key first. If new, establish the map directly. Missing priests, fresh blood and a sound behind a screen are enough. Hearing a rumour outside is not entry.

```
/dungeontypes
/dungeon villa-by-the-road {"place_type":"villa","size":"medium"}
/dungeonenter villa-by-the-road
```

On the agent bridge commit both operations in one turn, then read dungeon_room. Substitute real party IDs.

```json
[
  {"method":"generate_dungeon","args":["north-mine"],"kwargs":{"place_type":"mine","player_ids":["pc1","pc2"]}},
  {"method":"enter_dungeon","args":["north-mine"]}
]
```

The retired discovery command and agent operation no longer accept new rolls. A historical miss stays in the save and cannot block a new site. Existing maps retain their original names, links, opposition, treasure and receipts. Reuse a saved key to enter without generating again.

## Architecture

Choose the function of the place, independently of who occupies it. Use house for an occupied house, cellar for the guarded vaults under a wine bar, and mine for underground workings. The DM supplies the place explicitly. No classifier guesses it from dialogue.

| Family | Accepted place_type |
| --- | --- |
| Domestic and civic | house, villa, tavern, bath, palace, archive |
| Production and trade | cellar, warehouse, workshop, mine, quarry, harbor, caravan, cistern |
| Fortified | fort, tower, redoubt, hideout |
| Sacred and natural | temple, tomb, grove, cave |

The current region supplies inhabitants, local references, a clue in a quiet interior, and a specialized plan for one characteristic building in each region. Examples include the vestibule and tablinum of an Italian house and the sluice gate and washing floor of a Tarraconensian mine. Each plan has two entrance cues, a title pool and three special room variants. Where several branching plans fit, courts use the shallowest, galleries favor the longest side path, stairs use maximum depth and axial sites sample all feasible plans.

For an exact catalog selection use type_id instead of place_type. The 32 local templates and 22 shared templates are in `data/world/dungeon_types.json`. Omitting both retains the legacy random mix for genuinely unspecified sites, with weight eight for the local type and one each for the four original shared templates. location_id is a validated nearby anchor. All generated sites are fictional.

The source dossiers inform regional materials and motifs. [Pliny NH 33](https://www.attalus.org/translate/pliny_hn33a.html) informs mine workings and [NH 36](https://www.attalus.org/translate/pliny_hn36a.html) monumental stonework. [Vitruvius V.10](https://lexundria.com/vitr/5.10/go.htm) and [VI](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Vitruvius/6%2A.html) inform bath functions, houses and climate. Special chambers and their marvels are fictional inventions. A regional variant does not attest that all building types existed in every province.

## Room rarity

Rarity is a separate seeded draw from the room's mechanical role. The entrance is always common. Percentages apply per eligible cell in graph order.

| Size and cell | Common | Uncommon | Rare | Legendary |
| --- | ---: | ---: | ---: | ---: |
| Small quiet | 70 | 24 | 6 | 0 |
| Small guard or boss | 70 | 18 | 10 | 2 |
| Medium quiet | 63 | 28 | 9 | 0 |
| Medium guard or boss | 63 | 21 | 13 | 3 |
| Large quiet | 56 | 32 | 12 | 0 |
| Large guard or boss | 56 | 24 | 16 | 4 |

After the first legendary chamber in a site, later legendary draws become rare. A large dungeon with eight occupied rooms has a 27.86% chance of a legendary chamber, given by 1 − 0.96⁸. Roll once per eligible room at generation. No reroll occurs on entry.

Uncommon and rare variants add a named feature. A legendary chamber carries the full encounter budget and a guaranteed sealed cache, two richness bands above baseline up to four, at the best grade eligible for both party level and region. The party must overcome the actual occupants to claim it. At six caches the exceptional cache replaces another while protecting the unguarded cache and boss reward. Item contents roll only on first claim. Never disclose the grade. Describe visible warnings, use actual combatants and consult cleared status on return. A cracked mine prop is scenery, never automatic damage.

A generated dungeon stores one region and 1–6 party members with their levels at generation; later level changes or losses do not resize the graph or respawn enemies. Party composition is fixed during exploration. The active character may switch among the party. The default is the active character; agents running multiple characters should pass `player_ids` explicitly.

## Bounded layout

Automatic size uses the unrounded arithmetic mean of the participating party levels. Explicit size overrides the d20. All maps keep their size on reload.

| Mean level | Small | Medium | Large |
| --- | --- | --- | --- |
| 1 to below 5 | 1–11 (55%) | 12–17 (30%) | 18–20 (15%) |
| 5 to below 11 | 1–9 (45%) | 10–16 (35%) | 17–20 (20%) |
| 11 to below 17 | 1–7 (35%) | 8–14 (35%) | 15–20 (30%) |
| 17 to 20 | 1–5 (25%) | 6–12 (35%) | 13–20 (40%) |

| Size | Cells | One loop | Boss chance |
|---|---:|---:|---:|
| Small | 5–7 | 75% | 50% |
| Medium | 8–12 | 75% | 80% |
| Large | 13–18 | 75% | 100% |

[Open the interactive GM atlas](atlas/index.html) or [read the PDF](atlas/atlas.pdf). Run `uv run python scripts/dungeon_atlas.py docs/atlas/index.html` to regenerate the standalone HTML. The gallery uses selected synthetic seeds for contrast. The survey separately samples 1,000 graphs per profile and size. No rendering dependencies are needed for play.

Every new site has at least one fork, including five-room sites. First build one side path for 5–14 rooms or two for 15–18 rooms. On a separate 75% layout roll add one passage, preferring cycles of four or more rooms when possible. No map has more than one independent loop. The entrance remains a safe leaf. Every room has at most three exits and lies within seven steps of the entrance. At most three dead ends remain beyond the entrance. A full return walk requires at most 34 moves before combat and optional detours.

The final size determines an independent boss roll. When a boss appears, the engine reserves a regular encounter slot for it and chooses a terminal room at maximum shortest-path distance after adding the shortcut. The highest numbered eligible room wins ties. Boss-free sites still have ordinary encounters and can contain legendary chambers. Previously saved sites retain all passages, opponents and rewards. Always consult the saved map before describing a leader or an alternate route.

Guards block forward movement until resolved. Backtracking is permitted. Each site has up to eight encounter cells, six enemies per cell and six containers in total, including at least one quiet cache. Large boss rooms always have a container. Other bosses retain the existing cache roll.

Room labels are local; the underlying cell roles (entrance, passage, guard, cache, quiet feature, boss) specify how they operate. The graph is topological, not a tactical tile or geometric map. No unimplemented trap, locked door, secret passage or terrain damage may be asserted to be a mechanical effect. The narrator may describe furniture, architecture or mysteries, then record consequences through the actual state APIs.

## Navigation and persistence

```
/dungeonenter villa-by-the-road
/dungeonlook
/dungeonmap villa-by-the-road
/context
/dungeonmove step-01 2
/dungeonnote room-2-clue A broken seal establishes the keeper's missing delivery.
/dungeonfight villa-by-the-road 2
/combat dungeon-v2:villa-by-the-road:room:2
```

Read `/dungeonlook` before narrating entering a cell. It reports current ID, label, status, legal connections, retreat route, exact enemy identity/HP/AC, registered containers, opened state and exploration progress. `/dungeonmap` returns the full GM-only ground truth including unexplored rooms, links, initial actor summaries, current cursor and receipts. `/context` always includes a compact fixed dungeon block containing the current cell and authoritative graph, even under a tight context budget (a minimum context-size floor). Outside it contains the latest known local dungeons and entry guidance. Never narrate unseen rooms, pre-reveal planned loot rarity, invent a new monster, award loot from an unregistered box, or make a passage to a nonadjacent room.

Movement keys are durable, idempotent per dungeon. An unresolved enemy room permits only retreat through the entry connection; it cannot be traversed forward without clearing it. Combat starts only in the current cell and uses its already-frozen actors. Starting the room again after completion returns that encounter; no monsters return. `/disengage <encounter-key>` suspends a procedural fight, after which move back through the actual preceding connection. Re-enter and start the same room again to resume with surviving actor HP, slots, ammunition, initiative and action receipts (temporary encounter conditions are cleared on disengagement). A fully defeated party cannot continue exploring. The director allows surviving party members to start subsequent encounters while downed members remain defeated and unable to act.

Use `/dungeonexit` only at entrance. The party can return to the same dungeon later; its visits, notes, defeats, loot, and layout persist. Switching region or spawning generic regional/boss encounters is blocked while inside. Only the current room's registered enemy loot and container may be claimed; generic `/loot` is blocked inside. Historical sites are anchors, not dungeon containers or movable artifacts.

### Recovery for sustained expeditions

A quiet or cleared cell permits a DM-adjudicated safe short rest:

```
/dungeonrest villa-by-the-road rest-01
/dungeonrest villa-by-the-road rest-02 {"hit_dice":{"<player-id>":2}}
```

Short rests spend finite, seeded hit dice with Constitution modifier (default allocation approximates missing HP). A long rest must follow a real explored expedition, outside the dungeon, after returning to the entrance and exiting. It restores living actors' HP/spell slots and up to half maximum hit dice; it does not resurrect a defeated actor or replenish ammunition automatically.

```
/dungeonexit
/dungeonrest villa-by-the-road camp-01 {"kind":"long"}
/dungeonenter villa-by-the-road
```

The narrator must establish safe elapsed time when issuing either command. The engine records 1 or 8 rest hours, advances known weekday/hour, and retains idempotent rest receipts. A long rest is allowed once per explored exit. This is a bounded expedition rule, not a full 24-hour calendar, travel, ration, or wandering-monster simulation. Large dungeons are designed for multiple sorties if necessary.

## Encounter strength and loot

A dungeon's difficulty (`easy`, `standard`, `hard`, default campaign setting) scales the sum of the party's per-level XP budgets by 0.75/1/1.3. Normal rooms use approximately 25–50% of that base by depth; boss chambers use 100%, minimum 55 XP for a viable named level-1 foe. Count responds to party size and budget (up to 6), with a stronger named leader receiving a larger share in boss rooms. Local beast ranks are real authored creature profiles (not invented CRs or multiplied stats), and every NPC has a full generated character state. Budget warnings flag when appropriate local opposition materially undershoots the estimate. XP is an approximation, not a proof of tactical balance.

A dungeon has a sealed container plan, not awarded contents at generation. At creation each selected cache is assigned 1–4 richness and a stored grade: mundane, common, uncommon, rare, very rare, or legendary. Rarity is limited by party level, type of cache and strictly available regional item families. No global substitute or upward rarity is permitted. When the party opens the actual chest with `/dungeonloot <key> <container-id>`, specific goods, coins, gems and the exact magic item (if any) roll through the existing LootGenerator, then are applied to the recipient exactly once. Opening requires current cell, actual access, and quiet/cleared status; the receipt and inventory commit atomically. Loot tables can be expanded but the engine will not silently alter a saved cache's grade if its catalog definition is removed. Named opponents drop their actual surviving gear and purse under the original combat rules, not generic chest loot.

## Python API and old saves

`CampaignModeManager.generate_dungeon(key, place_type=None, type_id=None, size=None, player_ids=None, location_id=None, difficulty=None)`;
`enter_dungeon(key)`; `get_dungeon_room()`; `get_dungeon_map(key)`;
`get_dungeon_types()`; `move_dungeon(move_key, cell_id)`;
`start_dungeon_encounter(key, room)`; `finish_mechanical_encounter(encounter_key)`;
`note_dungeon(note_key, text)`; `claim_dungeon_loot(key, container_id, accessible=True, recipient_id=...)`;
`rest_dungeon(key, rest_key, kind="short", hit_dice=None)`; `leave_dungeon()`.

`create_regional_dungeon(key, location_id)` now defaults to the procedural system. The explicit legacy signature with `tier` and/or `rooms` (and four-argument CLI form) remains readable/usable for existing simple-cache saves; it is deprecated for new campaigns. No migration silently invents a connected graph or enemies for an old save. Existing campaign and config files are not modified by installing a patch; back them up first. Use the manager as the single writer. This does not consolidate the older separate SQLite/narrative mutation paths or provide full replay across both.

## Reproduce the checks

```
uv run python scripts/validate_rules_data.py
uv run python -m pytest
uv run python scripts/stress_procedural_dungeons.py --seeds 2
uv run python scripts/example_dungeons.py --markdown dungeon-examples.md --json dungeon-examples.json
```

Examples are created in memory, not loaded into any existing or future world. The stress harness uses actual actor actions, HP, finite ammo/slots, short and long rests, legal graph movement, opening receipts and save/reload after every visited room. Its policy is intentionally simple (5-foot assumed range); winning or losing is not a test of play quality. No geometry, tactical cover, automatic enemy AI, pathfinding by individual combatants, complete reaction/concentration rules, respawning or dynamic faction simulation is implied.

## Validation results

- 32 local types and 22 common types validate against every regional creature/class definition. 1,792 seeded graphs cover every possible size and connectivity bound, each generated twice for equality. 128 regional dungeon cases cover four level/party-size combinations including solo level 1 and six level-20 players; another 128 common-type examples span all regions. 180 independently keyed generated maps exercise rolled sizes, size-dependent bosses and unique names. Dedicated split-save and rollback tests check that chest order, an unrelated roll, reload, and failed disk replacement never duplicate or change rewards.
- Actual isolated launcher smoke covers local types, creating/entering a dungeon, /context, invalid nonadjacent move, noting a cell event, leaving, session reload and full map retrieval. Existing saves/config remain outside test roots.
- Historical two-seed full exploration stress across all 32 regions: 128 generated dungeons, **534 actual fights, 3,438 valid moves, 330 containers opened**, no simulation timeout. Of 64 small level-5 delves, 60 completed and 4 ended in defeat; of 64 large level-10 delves, 42 completed and 22 ended in defeat, with 231 large-dungeon expeditions (including returns to camp). Median visited fraction was 100% in both size groups. The test uses a three-person party, simplified combat strategy, 5-foot assumed range, finite hit-die recovery, and real exit/camp/re-entry. This demonstrates traversability and durable attrition, not statistically calibrated win probabilities. Large maps can be dangerous; retreat early and return, or choose easy difficulty for a less severe campaign.
- Generation and stress outputs are in-memory synthetic campaigns. The accompanying examples export contains 32 actual region-specific maps, 261 cells total, plus all planned enemies and loot grades. None of those maps is loaded by the runtime as a prebuilt dungeon.
