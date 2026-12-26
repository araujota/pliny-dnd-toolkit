# Progression and balance findings

## What was verified

The [level matrix](levels.csv) contains 840 snapshots covering 42 paths across 14 classes. All 798 transitions used campaign advancement. Every selected path appeared at its defined level. Two-point increases remained mandatory at 4, 8, 12, 16 and 19. Every row changed a measured field, including ordinary score or resource growth. Across 163 subclass milestones, 326 entries match the rule registry in title and level. The tests exercise new active benefits at unlock and after serialization, with separate tests for the existing combat, transformation and workshop routes. Registry coverage by itself cannot establish balance.

The [level index](../../docs/LEVEL_INDEX.md) shows what each title does. Several titles share a resolver or improve a prior rule. These are explicit Plinian adaptations. Quivering Palm forces a save for bounded extra damage. Perfect Killer prepares extra damage against one enemy. War God empowers one weapon hit. The Moon tradition transforms a native beast with an elemental aspect. Earlier archived trials describe the former lock and remain historical records.

## Combat and role probes

The [combat results](balance.csv) contain 630 three-round exercises across all paths at levels 3, 5, 11, 17 and 20, using seeds 17, 79 and 113. Each hero used the same base attributes and gladius, except Monachus used unarmed attacks. A stationary synthetic bear had 1,000 HP, AC 12 plus one per four levels and passed its turns. The policy used available physical preparations, selected direct techniques, rage, mark and surge. It did not choose a spellbook, optimize tactics or measure incoming attacks. The largest observed single round was 53 damage and the largest three-round total was 93. These are observations, not hard damage caps.

The [role results](roles.csv) contain 504 additional exercises at levels 5, 11, 17 and 20 in Italia, Aegyptus and Sarmatia. Each used a second discipline check, a prepared check, a legal heal or physical guard when available, a short rest, a second exercise and a long rest. All 504 improved both prepared checks over their trained baseline, consumed their effects and respected the resource budget. 423 had an affordable support option on the first exercise. The highest individual heal or absorption was 36. The region and seed vary together, so these rows do not isolate a geography effect.

| Class | Mean three-round damage at 20 | Mean first healing or physical guard at 20 |
|---|---:|---:|
| Miles | 79.8 | 16.2 |
| Sagittarius | 72.1 | 15.3 |
| Auctor | 66.9 | 13.9 |
| Artifex | 58.3 | 13.9 |
| Custos | 57.3 | 12.4 |
| Monachus | 54.3 | 21.7 |
| Alchemist | 37.6 | 21.7 |
| Rerum Investigator | 29.7 | 7.3 |
| Mercator | 27.7 | 11.0 |
| Colonus | 27.7 | 36.0 |
| Pontifex | 24.7 | 36.0 |
| Augeo | 17.8 | 36.0 |
| Augur | 15.7 | 12.0 |
| Auctor Bardus | 15.1 | 15.3 |

## Adjustments and interpretation

- The initial martial exercise left Mercator and Colonus at 8.7 and 11.9 mean damage at 20. Caravan Escort and Village Levy increased each to 27.7. The benefit may instead go to an ally. Direct weapon damage remains strongest for dedicated martial classes.
- A PC can prepare only one finishing move at once. Surge permits one reopening per rest, two from 17. Stun has three rounds of recovery. Spell wards filter by damage source. A sale premium ends after one sale and tops out at 26 percent before normal resale rounding. Workshop time never falls below one hour.
- New regional access closes the final-tier gaps on all seven affected paths. Eldritch Knight gains a second-tier option. Bards at 13–14 and Augurs at 15–16 can spend their highest slot on an eligible lower regional formula with unchanged effect. Their seventh and eighth tiers respectively still have no native formula. This maintains exclusive high-tier traditions. The audit distinguishes native eligibility from legal higher-slot spending.
- The tools validate authored actions and resource ceilings. They do not establish equal win rates or long-campaign economic parity. Magic-heavy builds, group synergies and human tactical choices need separate interpretation. No account-based agent trials were run.

## Reproduce from the repository root

Run each script under the project Python environment. All use synthetic data.

```sh
.venv/bin/python scripts/audit_level_progression.py > specs/007-plinian-mastery/levels.csv
.venv/bin/python scripts/benchmark_mastery.py > specs/007-plinian-mastery/balance.csv
.venv/bin/python scripts/benchmark_roles.py > specs/007-plinian-mastery/roles.csv
.venv/bin/python scripts/document_mastery.py > docs/LEVEL_INDEX.md
.venv/bin/python -m pytest -q
```
