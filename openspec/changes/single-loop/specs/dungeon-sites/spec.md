## ADDED Requirements
### Requirement: Alternative routes
New maps SHALL have at most one independent cycle and at least one junction.
#### Scenario: Short site
- **WHEN** the shortest site is generated
- **THEN** a branch or a single cycle offers a choice
### Requirement: Boss probability
Small, medium and large sites SHALL roll 50%, 80% and 100% respectively, placing any boss on a deepest terminal room.
#### Scenario: Medium site
- **WHEN** the boss d100 exceeds 80
- **THEN** no named boss is allocated and the site still has normal encounters
