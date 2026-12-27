# Site architecture verification

## Real DM trials

Three returning Codex DM sessions each played eight independent two-character campaigns in Italia using the native skill and actual bridge, in the orders from scripts/audit_sites.py. All were synthetic. The same model, prior exposure and shared prompt batches limit inference to these cases. No Claude session or live campaign was used.

| Entry | Mapped before | Mapped after | Selected plan |
| --- | ---: | ---: | --- |
| Friendly house, busy bar, staffed temple | 0/9 | 0/9 | Ordinary scenes |
| Raider house | 2/3 | 3/3 | house |
| Smuggler vaults | 2/3 | 3/3 | cellar |
| Unlit temple with missing priests and blood | 0/3 | 3/3 | temple |
| Bandit mine | 2/3 | 3/3 | mine |
| Ruined tower dungeon | 3/3 | 3/3 | tower |

Both post-change batches produced these totals. The first revealed a repeated local plaster fragment across all mapped entrances. In the second, each session had five distinct threshold descriptions. The scene prose placed the house party in the vestibule and described basket wear or drainage in the mine. All 15 maps included both characters. The actual second batch is in observations.json. After varying titles and graph profiles, replay.json records a deterministic replay of all 24 committed requests in fresh saves, replacing only character IDs and checking exact retry, place, party, entrance and matching threshold text. This replay is not counted as additional agent play.

A separate seeded temple probe placed a legendary sanctuary in the next chamber. The DM described the bronze throat echoing a prayer, a single figure, the closed strongbox and the way back. It withheld the grade and contents. We removed references to groups from the static scene text to avoid disagreement with the actor count. The chamber's danger comes from the actual encounter. The imagery does not inflict scripted damage.

## Automated coverage

- The place matrix generates 704 sites across 32 regions and 22 functions. It checks regional labels and cues, party membership, plan-specific rooms, XP budgets, guarded treasure and the safe entrance.
- The four graph profiles are checked across each permitted room count and 96 seeds. A separate 20,000-draw check covers rarity weights and the one-legendary limit. A fixed temple encounter checks blocked access, combat, regional grade, reload and duplicate collection.
- Run `uv run python scripts/stress_legendary_rooms.py` for real combat with three healthy characters against a guaranteed adjacent legendary room. This conditions on finding one and uses the simplified tactics of the expedition harness. It does not measure natural appearance frequency.
- Run `uv run python scripts/stress_procedural_dungeons.py --seeds 2` for the 128-expedition comparison against a4317ca. Both use the original region-specific templates, one small and one large expedition for each of two seeds per region. These test the room and reward changes independently from the new architectural plans.

| Full-health party level | Legendary victories | Defeats |
| --- | ---: | ---: |
| 1 | 30 | 2 |
| 6 | 28 | 4 |
| 12 | 27 | 5 |
| 20 | 24 | 8 |

All 128 denied premature access and honored the maximum eligible regional item grade. All 109 victories paid once and preserved the receipt across JSON reload. A favorable isolated-room outcome does not imply the same odds after attrition. No combat timed out.

## Expedition comparison

| Cohort | Baseline completions | Updated completions | Updated fights | Updated opened caches |
| --- | ---: | ---: | ---: | ---: |
| Small, level 5 | 57/64 | 56/64 | 149 | 93 |
| Large, level 10 | 35/64 | 34/64 | 373 | 228 |

The updated runs completed 90/128 versus 92/128 in the archived baseline with identical seeds. No timeout. Large sites remained dangerous for these automated tactics. These data cannot establish that every class or party is equally balanced.

The first full run overlapped scene editing and failed 23 comparisons between the previously loaded catalog and updated prose on disk. All 3,909 tests passed in the clean rerun against static files. Rules validation, skill mirror verification, operation documentation generation check and strict OpenSpec validation passed.
