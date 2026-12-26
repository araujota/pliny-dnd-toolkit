## ADDED Requirements

### Requirement: Bound adjudicated effects
The toolkit SHALL allow only enumerated damage, healing, slot expenditure or restoration and timed conditions for legitimate sources on reachable actors. Require reason, source, target, bounds and applicable cost. Prefer typed actions where available.

#### Scenario: actor-effects-1
- **WHEN** A priest takes an adjudicated hit and healing in active combat
- **THEN** Update actors[id].hp_current and encounter view together. Keep hp_at_start at 38. Check full health cap, slot tier and maximum, immunity, expiry and cross-process reads.

#### Scenario: actor-effects-2
- **WHEN** A caller requests an ordinary active HP overwrite, foreign actor, negative damage or impossible slot
- **THEN** Reject without revision change. Ignore freeform HP mechanically. Allow outside-combat effects only in an eligible scene.

#### Scenario: actor-effects-3
- **WHEN** The last hostile falls in a dungeon
- **THEN** Resolve lifecycle, initiative, room clearance, accessible loot and victory XP once. finish_mechanical_encounter alone remains disengagement with no victory.

#### Scenario: Automatic round transition after defeat
- **WHEN** the last combatant in initiative falls and both sides still have participants
- **THEN** save the damage, advance to the next live actor, expire timed conditions and temporary HP, and decrement active transformation durations exactly once
- **AND** reopening and replaying the same event preserves the new round and remaining durations
