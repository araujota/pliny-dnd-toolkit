# Spell Casting Spec Delta

## Purpose

Spell slot expenditure, recovery, and validation for casting spells. Covers mechanical slot management without implementing specific spell effects.

## ADDED Requirements

### Requirement: Spell slot expenditure

The system SHALL decrement the available spell slots of the specified level when a spell is cast, and SHALL raise a RuleViolationError if no slots remain at that level.

#### Scenario: Successful slot expenditure

- **WHEN** a character casts a 1st-level spell and has 2 of 3 slots remaining
- **THEN** the character's 1st-level slots decrement to 1 of 3, and a "spell_cast" event is emitted with the spell level and caster ID

#### Scenario: Casting with no slots remaining

- **WHEN** a character attempts to cast a 2nd-level spell with 0 of 2 slots remaining
- **THEN** the engine raises RuleViolationError and no state change occurs

#### Scenario: Invalid spell level

- **WHEN** a character attempts to cast a spell at a level they have no slots for (e.g., 4th-level slots when max is 3)
- **THEN** the engine raises RuleViolationError

### Requirement: Slot recovery on long rest

The system SHALL restore all spell slots to maximum when a long rest is processed.

#### Scenario: Long rest restores all slots

- **WHEN** a character with 0 of 3 first-level slots and 1 of 2 second-level slots completes a long rest
- **THEN** all slots are restored to maximum (3 of 3 first-level, 2 of 2 second-level)

### Requirement: Warlock short rest recovery

The system SHALL restore all Warlock spell slots on a short rest, in addition to the normal short rest HP recovery.

#### Scenario: Warlock recovers slots on short rest

- **WHEN** a Warlock character with 0 of 2 Pact Magic slots completes a short rest
- **THEN** Pact Magic slots are restored to maximum (2 of 2), and a "spell_slots_recovered" event is emitted