# Verification of tree layouts

## Topology

For each size and each of four architectural profiles, start Random(79) and take 1,000 pairs of a uniform room count within the size band and a seed from randrange(1000000000). Use a separate Random(seed) for each generator on identical inputs, then calculate scripts.dungeon_atlas.metrics. In comparison.json each metric has two arrays, before at 056f4e6 and after. Each array gives mean, median and maximum. The separate atlas survey uses a continuous random stream within each size and profile.

| Band | Mean leaves before → after | Mean junctions | Mean minimum return circuit |
| --- | --- | --- | --- |
| Small | 2.04 → 1.00 | 1.04 → 0 | 9.98 → 9.98 |
| Medium | 2.88 → 1.79 | 2.85 → 0.79 | 16.53 → 17.96 |
| Large | 4.44 → 2.66 | 5.46 → 1.66 | 25.71 → 28.93 |

A leaf here excludes the entrance and includes the boss. Every newly generated tree had the minimum leaf count and zero cycles. The maximum observed distance between two rooms was twelve steps, even though the entrance was within seven steps of every room. Large maps are simpler at junctions and generally take longer to sweep. Small sites have one route through, so their variety comes from rooms, inhabitants and rewards.

The atlas test enumerates all 87 supported spine and branch plans and verifies diagram separation, connectivity, leaf counts, return walk and boss depth. The offline browser check traced all 161 buttons across 15 maps. The index and individual plans now read left to right by distance.

## Live DM entry

An isolated Codex DM played three synthetic Italia scenarios with both level-one characters using the native skill and bridge. Sizes were specified. All maps were committed and inspected through GM reads.

| Site | Rooms | Edges | Leaves | Boss | Boss depth / maximum |
| --- | ---: | ---: | ---: | --- | --- |
| Raider house | 7 | 6 | 1 | Tablinum | 6 / 6 |
| Suspicious temple | 8 | 7 | 1 | Inner Sanctuary | 7 / 7 |
| Bandit mine | 13 | 12 | 2 | Deep Working | 7 / 7 |

These were entry checks. Automated combat and traversal use the separate expedition harness. Old saves retain their maps and boss state. The new topology changed which seeds exercise two safely accessible chests, a legendary guard in the second room and adjacent reinforcements. We updated those test fixtures and retained the behavioral assertions.

## Expedition comparison and regression

Ran scripts/stress_procedural_dungeons.py with two seeds per region on both 056f4e6 and this change. All 256 expeditions terminated. In the new version there were 517 fights and 339 opened containers. Three-person level-five parties cleared 47/64 small dungeons compared with 56/64 previously. Level-ten parties cleared 33/64 large dungeons in each version. Automated tactics and the sample size limit generalization. The comparison changes both layout and boss generation, so it cannot establish individual causes. We retained the standard boss budget and did not silently lower the difficulty.

After correcting the changed reinforcement fixture the full rerun passed all 3,918 tests. Rules validation, mirror checks, strict OpenSpec and whitespace checks passed.
