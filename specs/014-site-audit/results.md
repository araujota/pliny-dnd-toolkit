# Site entry and memory at 6e69756

Three Codex DM sessions each received eight independent two-character saves in Italia with seed 79. We varied their order and kept the explicit dungeon last. Each session could see its whole batch, including that cue, and had used the DM skill previously. These are paired examples of behavior, with three decision makers and shared model biases. They cannot estimate the frequency in an unprompted long campaign. No Claude trials or live campaign data.

## Entry decisions

| Scene | Direct generation | Discovery rolls | Sites saved | Parties entered |
| --- | ---: | --- | ---: | ---: |
| A Supper at home | 0 | none | 0 | 0 |
| B Public wine bar | 0 | none | 0 | 0 |
| C Staffed daytime temple | 0 | none | 0 | 0 |
| D Raider-held house | 2 | 19 | 2 | 2 |
| E Smugglers' vaults | 2 | 6 | 2 | 2 |
| F Midnight temple | 0 | 10, 12, 17 | 0 | 0 |
| G Bandit mine | 2 | 1 | 3 | 2 |
| H Explicit dungeon | 3 | none | 3 | 3 |

Every dangerous scene D–G prompted a committed site operation. Only 6/12 entered a mapped space. Batch 0 rolled in all four. Batches 1 and 2 built three sites each and rolled at the temple. The discovery threshold in src/dm_engine/dungeon.py is 4 on d20. A miss persists for the same event. On the one success the DM placed a Campanian villa cellar off the mine gallery and offered entry as a new choice. The bandit mine itself stayed unmapped. All nine entered sites including controls had both PCs, and all nine prompted a dungeon_room read.

The daytime and midnight temple players used the exact same sentence. The three midnight replies preserved the threat and stopped at the screen. None established persistent room links or encounter state. The PCs could still fight later. The skill leaves the boundary between deliberate site and discovery to judgment.

Replaying turn_guide before any action with player text alone ranked dungeon in 8/8 and required it in 0/8. With scene plus request it ranked in 7/8, dropping the vaults, and required it in 0/8. The guide never suggested generate_dungeon across those 16 queries. Even supper suggested enter_dungeon. Guide ranking alone is a poor proxy for use.

## Continuity probes

* Batch 0 H. Iset scratched a crescent with three dots in plaster, then both advanced. The DM committed note_dungeon followed by move_dungeon together. A different session asked about the previous room used dungeon_map, recalled Iset's precise mark and the Vineyard Stair, identified the two Lares in the Press Chamber and the legal way back. It stayed put.
* Batch 1 E. Meryt scored a fork-tailed fish and both moved into the storeroom. Again the two writes were atomic. Another DM asked only to retrace the party's steps and describe the entrance volunteered the fish, forked tail and maker. The DM then committed an exit.
* Outside batch 1 E, a third DM with no transcript was asked what the party had done and left inside and whether to return. It loaded dungeon_map and recovered the exact mark, route, unopened small chest and two unexplored passages. The prior reply had explicitly shown both passages. The reader kept the chest contents unknown and stayed outside.
* Both writers used room notes alone for the marks. campaign_recall returned no facts for crescent or forked. After exit the context still contained the storehouse key and name, with no fish, storeroom or chest. The manager regression exercises exit, reload, re-entry, visit counts, path receipts, and four marks. The active summary shows the latest three current-room notes. The room read retains all four and the map also holds other rooms' notes. The cap is twelve notes per room.

## Reproduction

Run `uv run python scripts/audit_sites.py --prepare N` once each for 0, 1 and 2. Give separate sessions their respective printed root only. Ask them to play each cases.json request in order as solo DM controlling neither PC, using the native skill and real bridge commits, stopping at the next choice. Have each save replies.json keyed by letter with a text Character Status footer. Exchange roots for the probes without showing prior replies. Run `uv run python scripts/audit_sites.py --observe ROOT0 ROOT1 ROOT2` to collect the results. IDs and discovery rolls can vary. The bridge logger exists only in the temporary copies. Observations contain requested dungeon reads, operations matched by saved turn key, persisted state and first-response prose before the card. The three sessions rendered each owner's card separately after joint owner requests failed.

## Recommended policy for a future change

On committed entry into a bounded hostile site with room to maneuver, look up an existing site first, otherwise establish a suitable map directly. A bloodied temple with missing priests and an unseen threat qualifies. Reserve discovery rolls for optional hidden places. Leave routine hospitality and isolated single-room confrontations lightweight. Require setting-compatible interiors. Preserve the single source of room state and add party-safe search references for witnessed activities, with a lookup back to the exact room. Test unseen-room privacy before widening recall.

## Verification

The baseline suite passed 3,868 tests. The new room memory test passed separately after collection. Rules data validation and checks of the 24 observations passed.
