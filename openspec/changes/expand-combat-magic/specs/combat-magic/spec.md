## ADDED Requirements
### Requirement: Distinct combat repertoires
The game SHALL support repeatable attacks and protection for each caster with exclusive full caster spells at every rank and sourced fictional lore.
#### Scenario: Empty slots
- **WHEN** a caster uses a learned combat cantrip
- **THEN** the action resolves without consuming a slot and offensive dice scale with level
### Requirement: Durable choices
The engine SHALL account for targets, reactions, concentration, defenses, expiry and shared item costs in saved combat.
#### Scenario: Replayed discharge
- **WHEN** an equipped relic uses its alternative and the same request retries
- **THEN** the original outcome persists with only one charge spent
