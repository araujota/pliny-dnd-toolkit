# World danger

A discovery has its own inhabitants. A road that was deadly to novices can become an easy crossing for veterans. An estimate belongs to the people looking at it. It never changes their opposition.

## What gets rolled

Use the usual `generate_dungeon`, `start_regional_encounter` and `start_named_boss_encounter` calls. Pass the actual participants. Omit `danger_tier` for the normal world roll. Set it to an integer from 1 through 7 only for a site or scene whose danger is already established. An explicit boss level or handpicked encounter still controls the actual actors. The older cache-only `tier` argument has a separate meaning.

| Tier | Base XP for selection | Named level ceiling in a dungeon and default road boss level | Highest potential cache grade |
|---|---:|---:|---|
| I Mundane | 180 | 2 | Uncommon |
| II Dangerous | 450 | 4 | Uncommon |
| III Formidable | 1,000 | 6 | Rare |
| IV Dreaded | 2,200 | 9 | Rare |
| V Heroic | 4,500 | 13 | Very rare |
| VI Mythic | 8,500 | 16 | Very rare |
| VII Divine | 16,000 | 20 | Legendary |

These are game design estimates. A divine danger can consist of several formidable opponents. No creature becomes a deity by rolling high. [The policy table](../src/dm_engine/world_danger.py) holds weights, ceilings and exceptional creatures. Houses favor I, forts favor III, temples and tombs favor IV. An exceptional creature in the regional template or road location adds ten units of weight at its minimum tier. The existing habitat, regional and hostility filters still apply. A protected guardian can make a place ominous without appearing as a random attacker.

The existing dungeon stream adds a danger draw keyed by region and site. Shape, size, loop, boss presence, rarity, architecture, enemy and treasure streams remain distinct. AUTO size still responds to average level. A legendary chamber raises local pressure one tier up to VII. Easy, standard and hard use the existing depth and difficulty multipliers. Ordinary raiders in a bandit hideout cap at level 3 and their captain at 4. In other places the usual inhabitants and native variants compete for the budget. Strongholds can contain much stronger named combatants.

A [tier VII apex draw](BESTIARY.md) can replace the usual group with one regional manifestation and its own XP budget. The road roll uses a named region and encounter stream. Normal selection, bodyguard selection, boss equipment, initiative and rewards use their usual paths. A budget shortfall is allowed. Do not replace a region's wildlife to fill a target. Treasure remains regional, sealed and claimable once. Preserve old saves, including sites without tier metadata.

## Before committing

For a roaming scene, use a private read with the intended key and start options.

```json
{"method":"assess_danger","args":["ford"],"kwargs":{"options":{"player_ids":["a","b"]}}}
```

For a named boss add `"boss":true` alongside options. This runs the actual encounter logic on an isolated copy. It returns the site's tier and the appraisal, saves nothing and spends no initiative in the campaign. Use the same key and options on commitment. A preview is reproducible given unchanged state. It does not reserve an uncommitted unique item. Keep established facts in continuity and never retry under a fresh key for an easier result.

Inside, use `dungeon_room`. Its `approaches` map rates adjacent opposition. A null entry means no standing opposition detected by the engine. It promises nothing about terrain or other hazards. The current room's appraisal updates with injuries, departures and cleared encounters. A stored encounter appraisal describes its opening.

The DM sees two measures. Opposition tier follows actual combined XP and exceptional floors. Relative risk compares effective opposition to the existing per-character XP budget adjusted for current HP. A wounded enemy retains half its weight even near defeat. More than twice as many opponents raises estimated pressure by a quarter. Ratio ceilings are 0.2 trivial, 0.65 favorable, 1.2 matched, 2 dangerous and 4 overwhelming. Higher ratios are catastrophic. Dangerous or worse warrants a warning. So does a typical successful opening attack sequence capable of dropping the weakest standing hero. This check uses the combat dice parser, weapon attack count and missile count. It assumes hits or failed saves and ignores defenses, positioning, limited uses and special tactics. It predicts neither a guaranteed knockout nor a win probability.

Give an observable sign before crossing, offer a route away and let players decide. A torn mule and a fresh trail can justify a warning without identifying the bear. Never reveal unseen actors, estimates or rewards. Use the estimate to offer a safer lead alongside a perilous one. Preserve the threat when the party returns. Respect genuine quick victories and surrender. No extra XP for the same event.

See [lore decisions and verification](../specs/020-world-danger/results.md).
