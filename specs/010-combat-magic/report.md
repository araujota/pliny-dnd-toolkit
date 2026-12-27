# Combat verification

## What changed

The canonical spellbook grows from 145 to 275 entries. Each full caster owns 26 new rites. All five have exclusive choices at every rank. The partial caster pools cover every unlocked rank. The original 145 choices remain in place. The guide separates direct combat actions and defensive reactions from regional scenes and other adjudicated effects. The [supplement](../../docs/COMBAT_SPELLBOOK.md) is generated from the same data as the game.

All 224 charged workshop items can spend their original charge on offense or aid. Of 84 pre-workshop treasures, eleven have direct combat rules in the legacy projection. The [guide](../../docs/COMBAT_MAGIC.md) specifies the limits of automated effects. No live save or third-party agent account was used.

## Level sweep

Run `uv run python scripts/audit_combat_magic.py` from the checkout. Each full caster plays eight seeds at every level from 1 to 20. Seeds change with level and are shared across classes. Every fight opens with a highest available new attack, then removes remaining slots to stress the fallback. A damage cantrip and a ward follow. A wolf with 300 HP retaliates three times. Each caster starts at 100 of 200 HP with AC 9, casting ability 16 increasing to 18 and 20 at levels 4 and 8. These deliberately artificial HP totals prevent early exits. Results are means except for fight and condition counts.

| Class | Fights | Opening damage | Cantrip damage | Conditions landed | Ward absorbed | HP lost |
|---|---:|---:|---:|---:|---:|---:|
| rerum_investigator | 160 | 21.39 | 9.08 | 38 | 1.72 | 8.27 |
| pontifex | 160 | 20.27 | 8.76 | 26 | 1.81 | 8.13 |
| augeo | 160 | 19.71 | 7.79 | 52 | 1.68 | 8.16 |
| auctor_bardus | 160 | 19.86 | 9.22 | 42 | 1.86 | 8.03 |
| augur | 160 | 20.56 | 7.75 | 27 | 1.84 | 7.91 |

Conditions count the opening spell applying its printed condition. Opening damage excludes subsequent concentration ticks and damage to secondary targets. HP lost includes retaliation after the ward. The results show that every class retains a usable turn after depletion and can contribute direct damage. This benchmark cannot rank healing, party combinations, area efficiency or difficulty against mixed enemy rosters.

## Agent smoke test

Using the real shell bridge against a disposable campaign, a level-one Greek Auctor Bardus learned First Chord, Laurel Cadence, Dancing Stones and Chorus at the Altar. Compact presented three actions and one separate reaction. Two misses left both slots available. Dancing Stones left two wolves at 5 and 9 HP with one slot remaining. First Chord lowered one wolf from 5 to 2 without spending a slot. A hit activated Chorus and left the Bard at 9 HP with zero slots. Laurel Cadence then granted 3 temporary HP. Disengagement cleared them.

## Regression evidence

The focused suite exercises every new spell and Scutum Aegis in a synthetic encounter with save and replay, including both uses of every charged relic. It also covers all 25 control effects through expiration, denial paths, concentration break and replacement, real player creation and operation retries, long-rest treasure recharge, class selection and generated casters. The CLI test launches a new process for each step.

A second check generated one level-20 Miles boss in every region. All 32 successfully used their own relic's aid action, spent one charge, retained the original attack while charges remained and replayed without another discharge after reload. The seeded sample contained 18 Blades and 14 Aegis relics. The exhaustive player-side matrix covers all seven forms.

Comparison against the baseline confirmed all 145 previous spell IDs remain, with only Scutum Aegis changing its entry. All previous class and subclass pool memberships remain. Each of the five published starting examples passed strict selection with four executable choices. The supplement has 130 distinct flavor texts.

## Reproduce

- `uv run python -m pytest -q tests/test_combat_magic.py` exercises the focused matrix.
- `uv run python -m pytest -q` runs the repository regression suite.
- `uv run python scripts/validate_rules_data.py` validates the source data.
- `uv run python scripts/document_combat_magic.py` checks the generated spellbook.
- `uv run python scripts/document_operations.py` and `uv run python scripts/sync_agent_skills.py` check the agent contract and portable skill copies.
- `node_modules/.bin/openspec validate expand-combat-magic --strict` verifies the OpenSpec change.

The final regression run passed all 3,802 tests in 202.70 seconds, including 631 focused combat magic cases. Rules data, skill mirrors, generated references and strict OpenSpec validation passed.
