# Fresh direct-agent evaluation (December 31, 2026)

Baseline: `dc5051f122b1eca7be891842c3dc5f0f671aa3ac`. The DM directly operated the CLI against isolated synthetic saves, using the baseline and candidate engine with copied initial state, identical actor identifiers, seeds and explicit player/DM intentions. Each call was recorded with request, response, bytes and subprocess elapsed time. See `evaluation-trace.json` for the recorded per-call envelope, roll faces, sizes and timings, with fixture identities and full private state omitted. The measurement excludes initial fixture construction and model inference. The hosted case used a real localhost HTTP relay transport implementing the production envelope, not a connection to production Muse/Convex/Telegram. No live player save was touched. The first four pairs ran immediately after initial implementation; the fifth pair and six-target hazard ran after movement-reaction support while tests were running.

| Scenario | Calls old → new | Mechanical commits | Response bytes old → new | Local CLI seconds old → new |
|---|---:|---:|---:|---:|
| Three-target Herd of Axis, two serpent attacks and venom saves | 8 → 3 | 3 → 1 | 46,925 → 28,785 | 2.647 → 1.008 |
| Wild Shape, nonlethal bite, advancement | 9 → 3 | 3 → 1 | 20,769 → 11,216 | 2.570 → 1.114 |
| Poison tick, concentration save, advancement | 5 → 3 | 1 → 1 | 14,554 → 10,173 | 1.798 → 0.975 |
| Hosted three-player encounter (the next seat must act) | 9 → 4 | 2 → 1 | 45,827 → 30,690 | 2.642 → 1.330 |
| Concurrent fire vulnerability + frost resistance, expiry and advancement | 5 → 3 | 1 → 1 | 11,685 → 8,096 | 2.064 → 1.566 |
| **Total** | **36 → 16** | **10 → 5** | **139,760 → 88,960** | **11.721 → 5.993** |

Bridge calls reduced 55.6%; mechanical commits 50%; returned bytes 36.3%; observed local bridge time 48.9%. The timing is one paired run per scenario on a shared computer, not a model-time benchmark or a guarantee of production latency. The four original pairs alone reduced calls from 31 to 13, bytes from 128,075 to 80,864, and local CLI time from 9.657 to 4.427 seconds. The hosted transport required seven relay HTTP calls before and six after; keep live publication and next-seat opening distinct.

## Intent and result equivalence

- Three-serpent spell: 12 roll groups on each branch; individual spell damage 6/9/9, authorized defense and two venom saves. Meryt 21/38 HP; enemies 25/22/22 HP. Same next PC. No unsolicited PC action.
- Wild Shape: one roll group each; same transformation/bonus action, nonlethal attack misses; form 11 HP, base 17 HP. Same next enemy.
- Concentration: one roll group each, poison 4 damage, Constitution 11+2=13 against DC 10; maintained concentration, expired poison, 83/87 HP. Same next actor.
- Hosted: ten roll groups each. First incoming attack misses and does not consume the declared defense; next attack uses that defense, with the same venom save outcome and 33 HP. Same next required seat (Hori). Same rendered narration and owner status cards. One host step instead of two; original publish/open boundary remains.
- Mixed hazards: both committed identical ticks (fire vulnerability doubles 5 to 10, ice resistance halves 5 to 2); spirit 26/38 HP, frost expires and fire has one remaining tick; exact equal compact result and narration; same next PC.

Compare canonical mechanical roster, enemy state, initiative, battlefield, ongoing effects, turn/bonus/action-use ledgers, rewards and reaction availability instead of requiring equal transaction metadata. Different plan keys/revision counts and journal envelopes are the intended change. Compare dice faces and outcomes, not presentation receipts' new wrapper IDs. All paired mechanical results and final rendered narration matched. No arbitrary action selection was delegated to the engine; the DM supplied exact actor/action/target choices.

## New path not previously representable as one native operation

Six combatants (three PCs and three Amphisbaena) were simultaneously exposed to a collapsing brazier: six individual Dexterity saves against DC 14, fixed 6 fire damage or 3 on success, frightened only on failure. One context read, one `resolve_hazard` commitment and one narration call. Totals 22, 6, 20, 25, 16, 9. Four successes received 3 damage each; Hori and the third serpent failed, receiving 6 damage and frightened. HP 35, 43, 46, 28, 28, 25. No initiative change and no invented dice. A fresh repeat after final hazard-duration hardening returned exactly the same mechanical receipt and rendered narration; the new fear expires at the normal hazard round boundary. Existing outside-combat `resolve_check` rejects active encounters, so this is a capability trial rather than a fabricated old/new latency comparison. Additional automated tests cover six separately rolled damage results, exact replay, hidden roll visibility and invalid target rejection.

## Boundaries

The engine conservatively requests an undeclared player defense before rolling; an explicitly authorized defense is evaluated only when triggered. Use separate decisions for undeclared reactions and optional boss interrupts; do not guess action consequences or future PC decisions. Death saves, companion sub-turns, and adjudication without a typed rule remain explicit operations; fast context identifies its truncated effect view and the DM can read exact encounter facts when needed. Legacy primitive movement retains its original reaction behavior; the fast plan pauses before the player opportunity reaction. The system does not parallelize writes to the campaign, use provider-specific APIs, or change the relay schema.

## Verification

- Full repository regression: 4,239 distinct cases across six shards plus the four root allocation tests. One archival verification case initially failed because the shallow clone lacked the known historical commit; fetched that exact commit and the isolated retry passed. No remaining failures in that regression run.
- Subsequent hardening (guard explicit opportunity policy, native hazard expiry/settlement, distinct opportunity defenders, prior child receipt key rejection) is covered by the expanded 16-test combat orchestration file. A targeted 178-test run after the opportunity/hazard hardening passed, and the expanded orchestration file was rerun after the final guard.
- Data validator, generated operations reference, canonical skill/mirror check and strict OpenSpec validation pass. The bestiary integrity GitHub workflow passed on the first PR commit.
