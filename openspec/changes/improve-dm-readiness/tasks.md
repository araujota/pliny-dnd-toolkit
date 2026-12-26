# Implementation queue

Use coverage.md for sequencing, not file order. Each checkbox is a verification slice. Subdivide larger work into at most two-hour increments by rule, fixture or region before starting it. Apply design.md rollback and replay checks to each write.

## 1. Baseline and navigation

- [ ] 1.1 Capture paired baseline traces using live-play.md and check the version manifest.
- [x] 1.2 Recheck PR #4 and map all existing paragraphs to procedures. Verify no lost player options or feedback safeguards.
- [x] 1.3 Write the preface and direct routes, check word count and run cold solo and guest trials.
- [x] 1.4 Synchronize reference trees, update AGENTS.md and CLAUDE.md pointers and prove missing-file detection in each isolated root.

## 2. P0 · Publish selectable schema and compact views

- [x] 2.1 A DM needs to record a witness and a temple — implement and verify [operation-discovery-1](specs/operation-discovery/spec.md#scenario-operation-discovery-1) through the bridge or documented offline interface.
- [x] 2.2 One fight previously returned 7,456 characters — implement and verify [operation-discovery-2](specs/operation-discovery/spec.md#scenario-operation-discovery-2) through the bridge or documented offline interface.
- [x] 2.3 A dry run requires randomness — implement and verify [operation-discovery-3](specs/operation-discovery/spec.md#scenario-operation-discovery-3) through the bridge or documented offline interface.

## 3. P1 · Resume pending decisions safely

- [x] 3.1 A process exits after commit before displaying a reply — implement and verify [decision-recovery-1](specs/decision-recovery/spec.md#scenario-decision-recovery-1) through the bridge or documented offline interface.
- [x] 3.2 A different writer advanced the revision and no receipt exists — implement and verify [decision-recovery-2](specs/decision-recovery/spec.md#scenario-decision-recovery-2) through the bridge or documented offline interface.

## 4. P0 · Confirm exact builds

- [x] 4.1 Egyptian and aegyptii are previewed — implement and verify [build-preview-1](specs/build-preview/spec.md#scenario-build-preview-1) through the bridge or documented offline interface.
- [x] 4.2 The player confirms chosen armor and pugio — implement and verify [build-preview-2](specs/build-preview/spec.md#scenario-build-preview-2) through the bridge or documented offline interface.
- [x] 4.3 An older PC lacks the bonus — implement and verify [build-preview-3](specs/build-preview/spec.md#scenario-build-preview-3) through the bridge or documented offline interface.

## 5. P0 · Enforce one spell policy

- [x] 5.1 A low-level Augeo submits not_a_real_spell, unavailable custos_lotus or inappropriate ictus_invisibilia — implement and verify [spell-legality-1](specs/spell-legality/spec.md#scenario-spell-legality-1) through the bridge or documented offline interface.
- [x] 5.2 A player asks to replace a mistaken selection — implement and verify [spell-legality-2](specs/spell-legality/spec.md#scenario-spell-legality-2) through the bridge or documented offline interface.
- [x] 5.3 An old save contains invalid or grandfathered selections — implement and verify [spell-legality-3](specs/spell-legality/spec.md#scenario-spell-legality-3) through the bridge or documented offline interface.

## 6. P0 · Bound adjudicated effects

- [x] 6.1 A priest takes an adjudicated hit and healing in active combat — implement and verify [actor-effects-1](specs/actor-effects/spec.md#scenario-actor-effects-1) through the bridge or documented offline interface.
- [x] 6.2 A caller requests an ordinary active HP overwrite, foreign actor, negative damage or impossible slot — implement and verify [actor-effects-2](specs/actor-effects/spec.md#scenario-actor-effects-2) through the bridge or documented offline interface.
- [x] 6.3 The last hostile falls in a dungeon — implement and verify [actor-effects-3](specs/actor-effects/spec.md#scenario-actor-effects-3) through the bridge or documented offline interface.

## 7. P0 · Persist transformation and reversion

- [x] 7.1 A confirmed level-two Moon Augeo selects an eligible known beast — implement and verify [wild-shape-1](specs/wild-shape/spec.md#scenario-wild-shape-1) through the bridge or documented offline interface.
- [x] 7.2 Damage exceeds remaining form HP by one — implement and verify [wild-shape-2](specs/wild-shape/spec.md#scenario-wild-shape-2) through the bridge or documented offline interface.
- [x] 7.3 A player chooses Amphisbaena because twin_bites exists — implement and verify [wild-shape-3](specs/wild-shape/spec.md#scenario-wild-shape-3) through the bridge or documented offline interface.
- [x] 7.4 A transformed character is exported or acts in multiplayer — implement and verify [wild-shape-4](specs/wild-shape/spec.md#scenario-wild-shape-4) through the bridge or documented offline interface.

## 8. P0 · Separate health from custody

- [x] 8.1 An unstable PC reaches its save step — implement and verify [survival-1](specs/survival/spec.md#scenario-survival-1) through the bridge or documented offline interface.
- [x] 8.2 A companion stabilizes and rescues a captive — implement and verify [survival-2](specs/survival/spec.md#scenario-survival-2) through the bridge or documented offline interface.
- [x] 8.3 A mixed party rests or levels — implement and verify [survival-3](specs/survival/spec.md#scenario-survival-3) through the bridge or documented offline interface.

## 9. P0 · Commit checks and consequences

- [x] 9.1 An agent investigates, persuades, intimidates, disguises, sneaks or navigates — implement and verify [committed-checks-1](specs/committed-checks/spec.md#scenario-committed-checks-1) through the bridge or documented offline interface.
- [x] 9.2 A group flees opposing guards — implement and verify [committed-checks-2](specs/committed-checks/spec.md#scenario-committed-checks-2) through the bridge or documented offline interface.

## 10. P1 · Link awards to outcomes

- [x] 10.1 An important DC15 success rolls 16+2 or a major discovery occurs — implement and verify [advancement-choices-1](specs/advancement-choices/spec.md#scenario-advancement-choices-1) through the bridge or documented offline interface.
- [x] 10.2 A level is available but a required choice is missing — implement and verify [advancement-choices-2](specs/advancement-choices/spec.md#scenario-advancement-choices-2) through the bridge or documented offline interface.

## 11. P1 · Conserve ownership

- [x] 11.1 A prisoner loses armor and weapon — implement and verify [item-custody-1](specs/item-custody/spec.md#scenario-item-custody-1) through the bridge or documented offline interface.
- [x] 11.2 A defeated named opponent outside a normal fight holds a key and purse — implement and verify [item-custody-2](specs/item-custody/spec.md#scenario-item-custody-2) through the bridge or documented offline interface.

## 12. P0 · Reconcile price and purse

- [x] 12.1 A 100 cp Egyptian balance buys a 16 cp pugio at 1.3 — implement and verify [coin-accounting-1](specs/coin-accounting/spec.md#scenario-coin-accounting-1) through the bridge or documented offline interface.
- [x] 12.2 A one-cp price meets only larger denominations — implement and verify [coin-accounting-2](specs/coin-accounting/spec.md#scenario-coin-accounting-2) through the bridge or documented offline interface.
- [x] 12.3 A party pays passage, makes a bribe or receives a grant — implement and verify [coin-accounting-3](specs/coin-accounting/spec.md#scenario-coin-accounting-3) through the bridge or documented offline interface.

## 13. P1 · Extend encounter decisions

- [x] 13.1 Guards arrive in waves and a combatant leaves — implement and verify [encounter-tactics-1](specs/encounter-tactics/spec.md#scenario-encounter-tactics-1) through the bridge or documented offline interface.
- [x] 13.2 A surprised guard pursues a fleeing PC — implement and verify [encounter-tactics-2](specs/encounter-tactics/spec.md#scenario-encounter-tactics-2) through the bridge or documented offline interface.
- [x] 13.3 A concentrating target takes recurring damage — implement and verify [encounter-tactics-3](specs/encounter-tactics/spec.md#scenario-encounter-tactics-3) through the bridge or documented offline interface.
- [x] 13.4 An opponent yields or takes a nonlethal final blow — implement and verify [encounter-tactics-4](specs/encounter-tactics/spec.md#scenario-encounter-tactics-4) through the bridge or documented offline interface.

## 14. P1 · Expose legal sourced forms

- [x] 14.1 A DM filters by region, CR and swimming at a given level — implement and verify [regional-fauna-1](specs/regional-fauna/spec.md#scenario-regional-fauna-1) through the bridge or documented offline interface.
- [x] 14.2 A region has only wolf — implement and verify [regional-fauna-2](specs/regional-fauna/spec.md#scenario-regional-fauna-2) through the bridge or documented offline interface.
- [x] 14.3 A Cerastes bite or Amphisbaena attack is reviewed — implement and verify [regional-fauna-3](specs/regional-fauna/spec.md#scenario-regional-fauna-3) through the bridge or documented offline interface.

## 15. P1 · Respect established NPC facts

- [x] 15.1 A linen-clad unarmed temple priest has no purse — implement and verify [named-actors-1](specs/named-actors/spec.md#scenario-named-actors-1) through the bridge or documented offline interface.
- [x] 15.2 A retry changes the loadout or constraints conflict — implement and verify [named-actors-2](specs/named-actors/spec.md#scenario-named-actors-2) through the bridge or documented offline interface.

## 16. P2 · Make local consequences retrievable

- [x] 16.1 A witness sees theft at the Alexandrian Serapeum — implement and verify [regional-society-1](specs/regional-society/spec.md#scenario-regional-society-1) through the bridge or documented offline interface.
- [x] 16.2 A speaker encounters a restricted inscription — implement and verify [regional-society-2](specs/regional-society/spec.md#scenario-regional-society-2) through the bridge or documented offline interface.
- [x] 16.3 A later agent resumes the investigation — implement and verify [regional-society-3](specs/regional-society/spec.md#scenario-regional-society-3) through the bridge or documented offline interface.

## 17. P2 · Make travel and threats persistent

- [x] 17.1 A party travels then rests across a deadline — implement and verify [routes-and-clocks-1](specs/routes-and-clocks/spec.md#scenario-routes-and-clocks-1) through the bridge or documented offline interface.
- [x] 17.2 A chase ends in escape or capture — implement and verify [routes-and-clocks-2](specs/routes-and-clocks/spec.md#scenario-routes-and-clocks-2) through the bridge or documented offline interface.

## 18. P2 · Move an inactive campaign safely

- [x] 18.1 An offline owner moves a campaign to a fresh machine — implement and verify [offline-migration-1](specs/offline-migration/spec.md#scenario-offline-migration-1) through the bridge or documented offline interface.
- [x] 18.2 The save is hosted, corrupt, newer than supported or collides — implement and verify [offline-migration-2](specs/offline-migration/spec.md#scenario-offline-migration-2) through the bridge or documented offline interface.

## 19. P2 · Keep reporting private

- [x] 19.1 A sanitized report crosses the byte cap — implement and verify [feedback-guidance-1](specs/feedback-guidance/spec.md#scenario-feedback-guidance-1) through the bridge or documented offline interface.
- [x] 19.2 Someone requests status — implement and verify [feedback-guidance-2](specs/feedback-guidance/spec.md#scenario-feedback-guidance-2) through the bridge or documented offline interface.

## 20. Lore and release

- [x] 20.1 Audit dossiers one region at a time. Verify counts, source locators, local perspectives and exception ledger against lore-review.
- [ ] 20.2 Verify each new record via eligible and excluded region/date queries plus a resumed live decision.
- [ ] 20.3 Run live-play gates 1–7 independently per feature and retain sanitized transcripts.
- [ ] 20.4 Run gate 8, stress and failure matrix per mode. Verify one authority and no secret leakage.
- [ ] 20.5 Run gate 9 and publish the paired timing and accuracy report with exclusions and regression counts for review.
- [x] 20.6 Compare Moon and Feral Master progression before and after every advertised unlock. Verify separate policy rows in wild-shape.

## 21. Campaign continuity
- [x] 21.1 Check durable party knowledge, attributed recall, corrected accounts and private boundaries under decision-recovery.
- [x] 21.2 Run the delayed-clue write and recall with independent DMs. Review the answer against the initial receipt.
