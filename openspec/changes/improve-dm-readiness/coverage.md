# Feedback coverage and controls

Source — PlinyND-feedback-triage-and-Codex-handoff.md, 26 December 2026, §§1–4 and original appendix. Main ec34309, reporter mostly 1da881a. Evidence below is from the supplied 97-request investigation, not a fresh run. This index omits private report identifiers and campaign text. Priorities apply to the earliest slice in each sheet.

| Finding | Priority | Decision and tests | Baseline evidence |
|---|---|---|---|
| 12 | P0 | [Publish selectable schema and compact views](specs/operation-discovery/spec.md) | Budget 250 yielded 1,531 characters versus 8,392 default. Existing reads work. |
| 13 | P1 | [Resume pending decisions safely](specs/decision-recovery/spec.md) | A repeated XP request already yielded 300→315 once. |
| 9 | P0 | [Confirm exact builds](specs/build-preview/spec.md) | Existing array, point-buy, ammo and equipment work. Canonical culture IDs lose bonuses. |
| 4 | P0 | [Enforce one spell policy](specs/spell-legality/spec.md) | Unknown IDs persisted and ictus_invisibilia was executable on an ineligible build. |
| 2,3 | P0 | [Bound adjudicated effects](specs/actor-effects/spec.md) | Typed priest HP 38→29→38 and slots 4→3 work. Extension HP 1 left actor at 17. Quiet HP writes are guarded. |
| 1 | P0 | [Persist transformation and reversion](specs/wild-shape/spec.md) | Moon at 300 XP listed forms but had no transformation or form actions. |
| 8 | P0 | [Separate health from custody](specs/survival/spec.md) | Eight hours at zero HP returned zero with no reason. Healing to one allowed rest to 17. |
| 6 | P0 | [Commit checks and consequences](specs/committed-checks/spec.md) | resolve_check rejected despite existing pure rules and named RNG. |
| 14 | P1 | [Link awards to outcomes](specs/advancement-choices/spec.md) | Progression tables and typed awards exist. Upgrade choices lack a complete checklist. |
| 5 | P1 | [Conserve ownership](specs/item-custody/spec.md) | PC transfer changed AC 13→12→13. No stash or accessible non-encounter recovery. |
| 16f | P0 | [Reconcile price and purse](specs/coin-accounting/spec.md) | Egypt debited 20 cp for a quoted 16. Sale, purchase and chest awards already work. |
| 7 | P1 | [Extend encounter decisions](specs/encounter-tactics/spec.md) | Static roster rejected join_encounter. Existing damage, conditions, ammo and subclass actions remain. |
| 10 | P1 | [Expose legal sourced forms](specs/regional-fauna/spec.md) | 90 normalized profiles already have three variants. Nine regions have only wolf as beast. |
| 11 | P1 | [Respect established NPC facts](specs/named-actors/spec.md) | Five Egyptian priests all had armor and purses. Gear constraints failed. |
| 15 | P2 | [Make local consequences retrievable](specs/regional-society/spec.md) | 64 locations and 32 factions exist. Witness, temple, knows and −10 reputation persisted but custom links were hard to retrieve. |
| 15,16e | P2 | [Make travel and threats persistent](specs/routes-and-clocks/spec.md) | Game time and rest exist without structured deadlines. |
| 16c | P2 | [Move an inactive campaign safely](specs/offline-migration/spec.md) | Same-save hosting, watcher, manual sealing and character passports already exist. |
| 16a | P2 | [Keep reporting private](specs/feedback-guidance/spec.md) | Agent-only receipt exists. Status is admin-only and 16 KiB is deliberate. |
| 16b | P0 | [Guide integration](specs/dm-navigation/spec.md) | [PR #4](https://github.com/araujota/pliny-dnd-toolkit/pull/4) open at ef16e21. Recheck before integration. |
| 16d | Regression | [Dungeon matrix](live-play.md) | Untested by reporter. Existing boss, retreat, topology and loot paths require regression coverage. |

## Additional defects

1. Raw spell leakage and executable illegal selection → spell-legality 1–3, gate 3.
2. Ancestry aliases → build-preview 1 and 3, gate 3.
3. Misquoted regional price → coin-accounting 1–2, gate 4.
4. Hidden custom links and notes → regional-society 3 and operation-discovery 2, gates 5 and 7.

## Sequence

Phase A starts with schema, skill and baseline trials. Preview depends on spell and ancestry rules. Fix price reporting independently of later change-making. Actor effects and survival precede form carryover. Establish eligibility on existing profiles before adding fauna. Commit simple checks before opposed checks, award links or clocks. Ship minimal custody and reachable loot before tactical extensions.

Phase B builds on those receipts for initiative changes, tactics, constrained actors, regional additions, literacy, institutions, travel and clocks. Run migration separately after save compatibility tests. Optional status lookup requires its own approved proposal. Preserve [world work](https://github.com/araujota/pliny-dnd-toolkit/pull/1), [authority](https://github.com/araujota/pliny-dnd-toolkit/pull/2), [hosting](https://github.com/araujota/pliny-dnd-toolkit/pull/3) and [feedback](https://github.com/araujota/pliny-dnd-toolkit/pull/5).
