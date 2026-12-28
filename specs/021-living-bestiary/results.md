# Living bestiary audit

## What changed

The [per-creature ledger](catalog.md) covers the whole original roster and the additions. The [operator guide](../../docs/BESTIARY.md) explains activation and authoring. The old [action profile implementation](https://github.com/araujota/pliny-dnd-toolkit/blob/056f4e69b5343594306c30cc705fb4899243b46a/src/dm_engine/action_profiles.py) already provided initiative windows, recharge and spending. The existing regional counter prevented a single signature. This change extends those systems. The [SRD 5.2.1](https://media.dndbeyond.com/compendium-images/srd/5.2/SRD_CC_v5.2.1.pdf) and [monster guidance](https://www.dndbeyond.com/sources/dnd/br-2024/how-to-use-a-monster) informed distinctions between repeated attacks, limited actions, saves and off-turn options. CR and XP here are authored estimates. Ratings above 30 are local extensions.

| Deterministic measure | 21ee732 | Revised |
|---|---:|---:|
| Creatures | 156 | 168 |
| Variants | 468 | 504 |
| Typed actions | 263 | 365 |
| Single-action creatures | 57 | 0 |
| Distinct HP, AC, speed and six-score combinations at each rank | 97 | 168 |
| Distinct full typical variant records including movement and rewards | 109 | 168 |
| Distinct action sets ignoring IDs, names and notes | 101 | 168 |
| Creatures in an exact action collision | 81 | 0 |
| Coarse active behavior sets ignoring damage type and numeric tuning | 31 | 132 |
| Tier VII creatures at typical rank | 5 | 17 |

The older mechanical descriptions contained additional free-text powers, so the historical fingerprints compare typed behavior only. Sixty current entries share a coarse action pattern with another creature. Each has a different combined tactical profile. Minimum nearest-peer distance is 0.25. Distinct signatures establish structural variation, not distinct player experiences in every situation.

## Regional evidence

Every creature has a source entry and a separate explanation of its game adaptation. The [regional ledger](../../openspec/changes/improve-dm-readiness/region-ledger.md) covers 282 default regional placements across 32 regions. Of these, 267 link to scoped reports and 15 to fauna evidence alone. Speculative content outside those placements retains the original exclusions. The specific attacks, detachable parts, statistics and solutions are invented. The historical claim is limited to what a report, text or object supports.

| New encounter | Basis and design decision |
|---|---|
| Bull of the Last Turning | Strabo X.4.8 on portrayals of the Labyrinth and Minotaur. The charge rewards running space and the counter uses a false turning. |
| Scylla of the Six Necks | [Odyssey XII](https://www.theoi.com/Text/HomerOdyssey12.html) supplies the cliff and multiple mouths. Pulls and repeated attacks make the cliff dangerous. |
| Giant of the Broken Frieze | [Pergamon altar](https://search.smb.museum/object/obj-829881). A figure steps out of a carved battle and hurls a falling pediment. |
| Cattle Thief of the Smoking Vault | [Aeneid VIII](https://www.poetryintranslation.com/PITBR/Latin/VirgilAeneidVIII.php) on Cacus, the stolen cattle and smoke. The vent provides a visible opening. |
| Thief of the Salting Vats | [Pliny IX.48](https://plinys.org/book-9/chapter-48/) on the Carteia octopus. The reported theft inspires a brine cloud and a baitable feeding arm. |
| Storm of the Western Tokens | [Harper on the Queen Mother movement](https://sinologymethods.com/wp-content/uploads/2022/02/Li-Ling-festschrift-Donald-Harper-article.pdf#page=23). A circulating command becomes a relay that can be reversed. |
| Devourer Beside the Balance | [Nauny papyrus](https://www.metmuseum.org/art/collection/search/548344). The heart weighing inspires a pivot that can be braced and a wounded-target attack. |
| Lion of the Two Gates | [Naqa archaeological record](https://whc.unesco.org/document/168997#page=8). The lion sanctuary informs an invented territorial defender. |
| Canopy of the River King | Bharhut relief of Erāpata, dossier india_trade-naga-pool-guardian-basis. The protective hood inspires a closing canopy. |
| Host of Qingu | [ORACC Tiamat dossier](https://oracc.museum.upenn.edu/amgg/Listofdeities/Tiamat/index.html). The army acts as one encounter actor. Its standard can be severed. |
| Thunderer of the Stele | [Baal with a thunderbolt](https://collections.louvre.fr/en/ark:/53355/cl010140542). The raised bolt becomes a grounded lightning counter. |
| Wrestler of the Western Garden | [Pliny V](https://www.attalus.org/translate/pliny_hn5a.html#3) places the wrestling tale in the west. The tie to the earth becomes a breakable tether. |

The original five were rebuilt individually. [Hesiod](https://www.theoi.com/Text/HesiodTheogony.html) supplies the fifty-headed variant. Disabling the chorus still leaves the mouths. The Strait Maw moves victims and creates a hazardous current. The Coil draws victims through a river bend. The Column Pair splits incoming damage with a destructible support. The Serpent of Tiamat uses a directional volley. Older descriptive lair alternatives remain available for explicit adjudication. The combined Column Pair still occupies one initiative slot.

## Verification

- `uv run python scripts/audit_bestiary.py --json` reports all entries, collisions, incidence, evidence and nearest peers. To reproduce the historical counts, export the old natural_history.json with git show at 21ee732 and pass the resulting path to --input. The prior data intentionally fails the new quality gate.
- The audit runs in rules validation and the repository workflow. Negative tests alter names, numbers, damage types, sources, effects and interrupt coverage. All 365 actions are exercised at three ranks with persisted replay checks. Targeted tests cover phases, counters, legal positions, resource expenditure, old actors and turn boundaries.
- `uv run python scripts/stress_danger_combat.py` reached and resolved 1,080 first occupied rooms over 54 templates and levels 1–20. Of 25 catastrophic encounters 23 ended in defeat. The 781 trivial encounters all ended in victories.
- `uv run python scripts/stress_bestiary.py` pairs four synthetic heroes with every apex at three ranks and three party levels, with and without opening access to a counter. The first design shut down nearly every power after a break. In the initial run level-20 parties won 42 of 51 when given access. The revised rules preserve anatomy-specific capabilities.

| Party level | Wins without opening counter | Wins with counter available |
|---|---:|---:|
| 12 | 0 / 51 | 5 / 51 |
| 16 | 2 / 51 | 12 / 51 |
| 20 | 9 / 51 | 21 / 51 |

These samples intentionally include opponents beyond level 20. One seed, fixed short range, simple tactics, and ready access to the weakness make these regression trials. They cannot establish fair win rates for a particular party. A player at the table must first establish access. The DM should offer scouting and withdrawal.

Two independent agent sessions used disposable campaigns and the live bridge. The first closed a smoke vent and verified the lost signature and spent action after reload. An unrelated temple opening remained in that fixture's narrative history. The second used a fresh flooded cave. The Strait Maw applied separate failed saves, 44 and 64 damage, a 15-foot pull for each target, prone, difficult ground and two pending ticks apiece. Both sessions rendered two owner cards. The second exposed scalar terrain being split into characters, now covered for all regions.

## Regression verification

The full run passed 3,989 tests. The final focused run passed all 67 living bestiary tests, including 40 added after full-suite collection. The final tree collects 4,029 tests. Strict OpenSpec validation and the deterministic audit passed locally.
