## ADDED Requirements
### Requirement: Decisions and advancement
The engine SHALL support 14 class schedules and 42 paths, with unlock-aware choices, visible rules and persistent selections.
#### Scenario: Existing hero
- **WHEN** a high-level save lacks earlier choices
- **THEN** legal decisions can be made on that save, and replay never changes the selection
### Requirement: Mechanical consequences
Each recorded path milestone SHALL map to actionable or passive benefits and every class SHALL have a level twenty benefit.
#### Scenario: Progression
- **WHEN** a hero advances to each threshold
- **THEN** the new rules become available without granting locked effects or refilling spent resources
#### Scenario: Shape
- **WHEN** a qualified Moon hero chooses an elemental aspect
- **THEN** form defenses change until reversion
### Requirement: Balance
The toolkit SHALL bound repeated attacks, control and bonus stacking and supply a reproducible balance comparison.
#### Scenario: Sustained adventuring
- **WHEN** heroes expend abilities in successive encounters without resting
- **THEN** they cannot exceed their pool or refresh by retrying
