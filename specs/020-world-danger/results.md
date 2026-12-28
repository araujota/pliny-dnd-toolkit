# World danger research and verification

## Decisions

[The original encounter director](https://github.com/araujota/pliny-dnd-toolkit/blob/056f4e6/src/dm_engine/encounter_director.py) used PC budgets for selecting local opponents and funding escorts. The [prior review](../019-danger-review/results.md) reproduced the resulting level changes in the same cellar. In this implementation the party budget only measures danger. The existing director still selects regional ranks, constructs named characters, issues equipment, rolls initiative, persists combat and resolves loot. A preview uses that same path on a copy.

The [operating guide](../../docs/WORLD_DANGER.md) describes the seven tiers, probabilities, override rules and limitations. The game assigns all numeric values. Sources inform identity, role and relative exceptional status. None claim a historical XP value or establish that an encounter occurred. Existing authored variants govern combat statistics for the full roster. Explicit scene floors apply to selected exceptional classes. The other classes use their authored XP and habitat rules.

| Basis | Consequence |
|---|---|
| [Pliny, Natural History VIII](https://en.wikisource.org/wiki/Natural_History_%28Rackham%2C_Jones%2C_%26_Eichholz%29/Book_8), §§32, 75, 77–79 | Elephant-fighting dragon IV, manticore V, catoblepas IV and basilisk III. Size alone would badly underrate the gaze and poison traditions. Existing saves and finite actions bound these hazards. |
| Pliny VII.10 and XXXVI.17 | The gold-guarding griffin starts at III. Giza's monumental sphinx inspires a V guardian in fiction. The monument is historical. Its animation is invented. |
| [Bharhut railing](https://www.metmuseum.org/art/collection/search/38364) and [early South Asian yaksha imagery](https://www.metmuseum.org/es/exhibitions/tree-and-serpent/visiting-guide) | Lotus-rail Yaksha V, a protected presence at a sacred boundary. The petal seal is invented. Even its lesser profile has 1,800 XP and 81 HP. An ordinary raider captain caps at level four and 400 estimated XP. This compares individuals, never an entire company against one guardian. |
| [Assyrian gate guardian](https://www.metmuseum.org/art/collection/search/322608) and the regional dossier for Enūma Eliš | The older protective tradition supports a lamassu echo IV. A mythic chaos serpent VI represents a different scale. Their presence in a Roman-era encounter is fictional. |
| [Early dragon pendant](https://www.metmuseum.org/art/collection/search/45174) and [Eastern Han bronze mirror](https://www.clevelandart.org/print/art/1989.102) | The pendant predates the Han. The mirror supplies a period parallel for dragon imagery. The cloud manifestation IV and its attacks are game inventions. |
| [Iliad VI](https://classics.mit.edu/Homer/iliad.6.vi.html), Ovid Metamorphoses IV.782–785 and Strabo VI.2.3 | The Lycian chimera VI is a hero's extraordinary quarry. The Gorgon V and strait maw VI use the existing adaptations of petrification and dangerous currents. |

The dungeon's regional template and location's authored creature lists supply additional weight. Human-only building types retain their inhabitants. Legacy saved maps keep their actors. Selecting the same fixed site in alternative campaigns is distinct from changing the roster of an already frozen expedition.

## Blind DM trials

Two disposable campaigns used the normal skill, bridge and two level-one heroes each. No external Claude trial or live save was used.

* At the temple the DM checked the adjacent approach, warned of a potentially disabling blow, offered the exit and waited. Both characters left with full HP. The sound of a blow was improvised atmosphere. The engine established danger, not a specific audible event.
* At a ford the DM read assess_danger, used the torn mule as evidence, offered observation and withdrawal, and waited. The players chose to charge. The same key and party produced the same risk at initiative against a bear. Both trials returned both cards after each response. Neither exposed risk labels or undiscovered opponents in advance.

## Reproduction

Run each command with `uv run python` from the project root. All campaigns are synthetic.

* `scripts/stress_world_danger.py` pairs 20 levels across 32 regions, 22 shared templates and each region's exclusive template in all three sizes. Party size cycles from one to five. The comparison holds campaign identity, seed and key stable, checks full cells, equipment, inventory and sealed containers, and compares roaming actors excluding timestamps for each tier. All 44,160 sites and 4,480 road encounters passed 46,208 comparisons against the level-one baselines.
* `scripts/stress_danger_combat.py` uses legal moves to the nearest occupied room in each of 54 templates at every level. All 1,080 approaches agreed with the room and opening encounter. Of 784 trivial fights every one was won. Of 23 catastrophic fights 21 were lost. There were 13 losses in 36 dangerous fights, 12 in 19 overwhelming, two in 64 matched and one in 154 favorable.
* `scripts/stress_legendary_rooms.py` checks real battles and guarded claims in 32 regions per level. Victories numbered 4, 24, 30 and 32 at levels 1, 6, 12 and 20. The test deliberately selects a legendary room near the entrance.
* `scripts/stress_legendary_rooms.py --tier 7 --level 20` repeats the endgame cases with maximum site danger. The party won 30 of 32. Powerful parties still have the advantage.
* `scripts/stress_procedural_dungeons.py --world-danger` rotates levels 1–20 through small, medium and large expeditions in each region. Of 96 runs, 76 cleared and 20 ended in defeat. The parties visited 901 rooms, made 2,304 moves, fought 389 battles and opened 263 caches, testing duplicate claims, reentry and JSON reload after successfully explored rooms.
* `scripts/stress_regional_encounters.py --seeds 1 --all-levels --boss-only` played 640 named solo bosses. Three-character parties lost 27 fights, all at levels 1–8. Solo opponents suffer a substantial action disadvantage. Explicit escorts and hard sites remain useful when the fiction calls for them.
* `scripts/stress_regional_encounters.py --seeds 1 --all-levels` completed 1,280 roaming battles. Easy pressure produced 46 party losses out of 640 and hard produced 117. At level one even easy pressure cost 17 of 32 parties the fight. The setting describes a multiplier on world pressure. It is never a promise of safety.

These are deterministic regression samples with simple tactics at short range. The template sweep samples first contact rather than every boss and escort combination. A single paired seed per region is useful for detecting scaling regressions, but these frequencies cannot estimate a player's survival odds. The independent floor on danger means serious early losses and many routine late victories are expected. The DM must signal danger and support avoiding a fight.

The full regression suite passed all 3,950 tests. Rules validation, operation documentation, skill mirrors and strict OpenSpec validation also passed.
