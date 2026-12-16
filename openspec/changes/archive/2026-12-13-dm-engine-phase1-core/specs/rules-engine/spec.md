# Delta Spec: rules-engine

## ADDED Requirements

### Requirement: rules-engine

The rules engine SHALL resolve D&D 5e mechanical actions as pure functions (no I/O, no LLM calls), producing typed results with individual rolls, modifiers, totals, and state deltas.

#### Scenario: Ability check with advantage

- **WHEN** an ability check is resolved with advantage=true
- **THEN** two d20s are rolled, the higher is used, and the result includes both rolls

#### Scenario: Attack roll vs AC

- **WHEN** an attack is resolved with attack_mod=5 against target AC=15
- **THEN** the result is a hit if d20 + 5 >= 15, a miss otherwise; natural 20 is always a hit (critical)

#### Scenario: Damage with resistance

- **WHEN** damage of type "fire" is applied to a target with fire resistance
- **THEN** the final damage is halved (rounded down)

#### Scenario: Death saves at 0 HP

- **WHEN** a character at 0 HP rolls a death save
- **THEN** a natural 20 restores 1 HP; a roll of 10+ is a success; a roll of 9 or lower is a failure; three failures = death; three successes = stable

#### Scenario: Long rest recovery

- **WHEN** a long rest is processed
- **THEN** HP is restored to max, spell slots are fully restored, and half of maximum hit dice (rounded up) are recovered