# Condition Duration Spec Delta

## Purpose

Conditions with duration tracking (hours or rounds), automatic expiry, and interaction rules. Covers duration mechanics without implementing complex condition stacking.

## ADDED Requirements

### Requirement: Condition duration tracking

The system SHALL track the duration of each active condition as either hours (for out-of-combat conditions) or rounds (for combat conditions), and SHALL automatically remove the condition when its duration expires.

#### Scenario: Poisoned condition expires after 1 hour

- **WHEN** a character is poisoned with duration 1 hour and 1 hour of game time passes
- **THEN** the "poisoned" condition is removed from the character and a "condition_expired" event is emitted

#### Scenario: Grappled condition expires after combat ends

- **WHEN** a character is grappled (duration: until escape or combat end) and combat ends
- **THEN** the "grappled" condition is removed

#### Scenario: Condition with no duration persists

- **WHEN** a character is blinded with duration "until dispelled"
- **THEN** the condition remains active until explicitly removed or dispelled by an effect

### Requirement: Condition expiry on damage

The system SHALL remove the "invisible" and "hidden" conditions when a character deals or takes damage.

#### Scenario: Invisible condition ends on attack

- **WHEN** an invisible character makes an attack roll
- **THEN** the "invisible" condition is removed before the attack is resolved

#### Scenario: Hidden condition ends on damage

- **WHEN** a hidden character takes damage
- **THEN** the "hidden" condition is removed

### Requirement: Unconscious ends on damage

The system SHALL remove the "unconscious" condition when a character takes any damage (unless the damage would reduce them to 0 HP, in which case death saves apply instead).

#### Scenario: Unconscious character wakes from damage

- **WHEN** an unconscious character at 5 HP takes 3 damage
- **THEN** HP is reduced to 2 and the "unconscious" condition is removed

#### Scenario: Unconscious character at 0 HP does not wake

- **WHEN** an unconscious character at 0 HP takes damage
- **THEN** death saves are rolled instead of removing the condition