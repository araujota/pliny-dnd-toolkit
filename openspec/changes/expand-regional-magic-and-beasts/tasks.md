## 1. Design package
- [x] 1.1 Inspect regional sources, catalog IDs, spells and actual class slot tables. See regional-sheets.md and caster-access.
- [x] 1.2 Map 32 regional pairs and triplets. Check the regional design test for counts, sources and level ceilings.

## Implementation evidence

- [x] Populate two creatures and three spells per regional sheet. Run `python scripts/audit_regional_expansion.py` to check every name, level, owner, alias, placement and source link against the design. Each entry must reject three invalid anchors. Only the 79 CE filter is valid.
- [x] Project 192 additional creature variants. Check 36 low, 16 middle, eight high and four boss profiles. Test each signature, action cost and receipt, including nonviolent prevention after restart.
- [x] Cover selection for 14 classes and unlocked subclasses through level 20. Cast each new spell in an isolated synthetic campaign, reload, replay and compare slots and durations. Check atomic rollback through the command bridge.
- [x] Deliver the eight named signature procedures, including bounded outputs for DM-established observations and environmental rulings. See [DM reference](../../../.agents/skills/pliny-dm/references/magic.md).

The broader acceptance cases below stay open where only some paths have automated coverage. The catalog checks verify source links and scope. They do not constitute a second human translation review. The field resolver returns situational results for the DM to apply. It does not simulate arbitrary objects, hidden information, environmental geometry or creature agency.

## 2. Shared infrastructure
- [x] 2.1 Add source and placement validation to rules data. Reject orphan, later-only and foreign positive claims in negative fixtures.
- [ ] 2.2 Add data-driven ability dispatch for movement and reactions. Test duplicated reactions, immunities and movement boundaries.
- [ ] 2.3 Add area, concentration and source-owned duration handling. Test removal across rest, form change and restart.
- [x] 2.4 Add typed out-of-combat casting and rituals. Test interruption, deadline crossing, costs and redelivery.
- [ ] 2.5 Add bounded read scopes and temporary helpers. Test private markers, summoned loot denial and expiry.
- [ ] 2.6 Extend policy and discovery adapters. Compare preview, confirmation, actor, combat and correction results at every level for each class and subclass.

## 3. Regional implementation

Repeat each checkbox below separately per entry. Budget at most two hours per check per ID. Split out a dedicated resolver change whenever a new mechanic exceeds that budget. Track the five named entries under each region in regional-sheets.md. A pitch on hold cannot count toward the release total.

- [ ] 3.1 Verify the exact passage or object and place/date link. Record reviewer, conflicts and playable limits in the register. Replace unsupported leads from the same region.
- [ ] 3.2 Compare the nearest existing ID and variants. Require a unique party decision, tell and counter before authoring the profile.
- [ ] 3.3 Implement one profile, sizes, variant data, encounter policy, movement and shape eligibility. Check seeded generation, balance, retreat and re-entry.
- [ ] 3.4 Implement one spell and access data. Test legal cast, refusal, save, range, resource exhaustion, immunity, interruption and reload.
- [ ] 3.5 Compare one local discovery with outsider, wrong-date and false-source controls. Check aliases through the bridge.
- [ ] 3.6 Exercise one combined nonviolent and one hostile resolution in an isolated game. Compare HP, clock, costs, rewards and persisted actor IDs across retry.

## 4. Release
- [x] 4.1 Regenerate agent references. Run rules validation, strict OpenSpec and pytest. Verify 156 unique creatures and 145 Plinian spells independently of variants.
- [ ] 4.2 When authorized to resume live testing, give fresh DMs only a scene cue. Repeat each ability after restart with an unavailable target, wrong owner or exhausted resource. Record elapsed time, wrong calls, receipt agreement, privacy and source fidelity. Never count scripted checks as live play.
- [ ] 4.3 Publish a per-region table of released, held and replaced entries with evidence and test links. Do not close a row until all five entries pass.


## Automated verification on 26 December 2026

The full suite passed 2,924 tests. The focused run passed 105 expansion tests and 21 journey tests, including additional checks for interrupted rites, deadline crossing, reaction reuse and broken concentration. The expansion audit matched 64 creatures and 96 spells. Rules validation, the 79 CE ledger, operation docs, skill mirrors and all 23 strict OpenSpec items passed. Independent live play remains paused.
