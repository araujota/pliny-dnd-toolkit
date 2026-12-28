# Verification of alternate routes

## Populated maps

Used sample_campaign at level six with three PCs, seed 79, for each of 32 regions at each size. Generated all 22 place types with keys formed from region, place type and size joined by hyphens. Checked repeat calls returned identical maps. Counted named bosses and verified maximum distance after any shortcut. Results are in sites.json.

| Size | With boss | Observed | Target | With loop |
| --- | ---: | ---: | ---: | ---: |
| Small | 354/704 | 50.3% | 50% | 517/704 |
| Medium | 571/704 | 81.1% | 80% | 524/704 |
| Large | 704/704 | 100% | 100% | 532/704 |

The percentile test covers all 100 values for each decision, so sampling variance does not determine correctness. The topology check exhausts 104 starting plans and 3,480 possible single shortcuts. The entry remains a leaf, each graph has at least one junction, all cells are reachable within seven moves and a terminal cell remains at maximum distance.

## Layout simulation

For each size and layout profile sample 1,000 keys of the form size-profile-index in Italia at seed 79. Consume the size roll before drawing the count and layout. Survey results in survey.json use the same independent shape and boss-presence streams as explicit site generation. There were 9,026 single loops out of 12,000 maps. No map had two loops. The full return circuit averaged 8.66, 15.41 and 25.21 moves respectively for small, medium and large.

## Player experience

A live Codex DM using synthetic two-PC saves entered a seven-room occupied house, an eight-room temple and a thirteen-room mine. Each had a loop, with two, two and three junctions respectively. All three happened to have a boss at the maximum depth of four, five and seven. The populated map matrix above covers both boss outcomes.

The atlas intentionally illustrates both loop outcomes and some sites without bosses. It is not a frequency sample. Browser checks exercised all 161 room buttons and verified highlighted routes. The second-cell legendary combat and two-chest retry fixtures use replacement seeds that preserve the original scenarios on the new topology.

## Regression and expeditions

All 3,920 tests passed. Rules, skill mirrors and strict OpenSpec validation passed. The two-seed expedition harness completed 128 runs without timeouts, resolving 520 fights and opening 324 containers. Three-character parties cleared 53/64 small sites at level five and 30/64 large sites at level ten. These are simulated outcomes with simplified tactics. The run does not establish a universal difficulty rating.
