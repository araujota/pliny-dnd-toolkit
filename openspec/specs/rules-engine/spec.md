# rules-engine Specification

## Purpose

Resolve game rules with typed, repeatable results that a narrator can explain without changing the underlying roll.

## Requirements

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

#### Scenario: Spell casting with slot expenditure

- **WHEN** a character casts a spell at level 2 with 1 of 2 slots remaining
- **THEN** the slot is decremented to 0 of 2, and the spell effect is applied

#### Scenario: Condition applied with duration

- **WHEN** a poisoned condition with duration "1 hour" is applied to a character
- **THEN** the condition is added to the character's active conditions with an expiry timestamp

#### Scenario: Damage removes invisibility

- **WHEN** an invisible character deals damage with an attack
- **THEN** the "invisible" condition is removed before the attack resolves

#### Scenario: Damage removes hidden

- **WHEN** a hidden character takes damage
- **THEN** the "hidden" condition is removed

### Requirement: Condition duration processing

The rules engine SHALL process condition durations during rest and turn advancement, removing expired conditions.

#### Scenario: Poisoned expires after 1 hour rest

- **WHEN** a character with a poisoned condition (duration: 1 hour) completes a long rest
- **THEN** the "poisoned" condition is removed

#### Scenario: Grappled condition persists until combat end

- **WHEN** a character is grappled and combat ends
- **THEN** the "grappled" condition is removed
