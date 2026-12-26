# Level 20 audit

**Advancement passes. Feature completeness fails. Balance remains unverified.** The earlier class expansion established playable routes for each path. That narrower criterion cannot establish full progression.

## Scope

Run `.venv/bin/python scripts/audit_level_progression.py > levels.csv` from the repository root. The [recorded matrix](levels.csv) follows a synthetic Roman character in Italia along each path, granting XP through level 20 and applying one level at a time. It chooses the subclass at first eligibility, starts Pontifices with a domain, raises the lowest score at each mandatory increase and leaves optional spell selections empty. It examines the available spell pool separately. All 798 transitions succeeded and further advancement stopped at 20. The focused class, progression and build suites passed 117 tests.

The matrix compares actions, techniques, attacks, critical thresholds, pools, refresh, slots, spell choices, regional forms and recipes. It excludes ordinary HP growth and ability changes as standalone features. Some fields scale automatically with proficiency. A change does not prove the named feature works. An empty comparison warrants review because effects may also run inside a resolver.

## Findings

1. The base feature schedules in data/rules/progression.json cover only Miles and Monachus through level 5. Other modules supply some later mechanics. All 326 subclass title entries across 163 milestones reached the sheet. Of those milestones, 33 produced no change in any field compared. The last new technique ID appeared at 10. None of these figures is a count of missing powers.
2. src/dm_engine/campaign_progression.py accepts subclass, ability and spell decisions. It has no dedicated Fighting Style selection. The general Pontifex selection rule says 2 while the domain definitions and factory permit 1. Creation permits omission. Resolve this explicitly before relying on prompts.
3. Quivering Palm, Perfect Killer and War God occur as titles without corresponding dedicated resolution. Moon's Elemental Wild Shape and Wild Shape Perfection are explicitly false in data/rules/wild_shape.json. By contrast, Champion critical range, extra attacks and Ki progression do change.
4. At 20 the three Sagittarius paths have tier 5 slots with eligible spells through 3, the three Artifex paths have 5 versus 4 and Arcane Trickster has 3 versus 2. Ordinary and regional casting spend the spell's listed tier. Verify whether to add appropriate spells or allow higher-tier casting. These are gaps in native spell selection, not proof that every other use of those slots is impossible.
5. From 19 to 20 the measured changes were spell slots and choices on 20 paths, those plus shape on four, pool size on three and actions plus attacks on three. Twelve paths across Custos, Auctor, Mercator and Colonus had no measured change. A capstone is a design choice. Document what each path should gain before treating this as complete.

## Balance evidence

With seed 79, the synthetic level 20 Champion in tests/test_class_systems.py used four unarmed attacks against the bear, spent two of six discipline points on Action Surge and made four further attacks that turn. The bear went from 59 HP to 13. Three surges are affordable per short-rest pool on separate turns. That is a burst benchmark, not evidence of unfairness by itself. Flurry instead augments one hit by 2d4 at both levels 1 and 20 while Ki capacity grows. Evaluate both burst and sustained performance.

Before certification, specify each feature's choice, trigger, cost and effect, test below and at unlock, then compare equal-level builds across short and long adventuring days, multiple regions and seeds. Measure survival, damage, control, healing, resource use, exploration and economic rewards by intended role. No live sessions or campaign edits were made.
