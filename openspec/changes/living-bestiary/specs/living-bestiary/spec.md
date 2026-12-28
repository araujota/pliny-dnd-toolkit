## ADDED Requirements
### Requirement: Regional combat
The engine SHALL store regionally sourced creature mechanics and apply them through persistent encounter actions.
#### Scenario: Replayed turn
- **WHEN** a party repeats a saved counter or ability
- **THEN** the first receipt returns without another cost or effect
### Requirement: Diversity
Rules validation SHALL detect renamed duplicates independently of statistics and prose.
#### Scenario: Cosmetic reskin
- **WHEN** only an action label and damage die change in a cloned encounter
- **THEN** the tactical check fails and names the related entries
