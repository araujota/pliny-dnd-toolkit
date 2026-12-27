## ADDED Requirements
### Requirement: Compact discovery
The bridge SHALL offer ranked bounded search with mode filters and exact allowlisted schemas.
#### Scenario: Ordinary combat language
- **WHEN** a host searches for attack
- **THEN** resolve_combat_action ranks first and no schema is required in the compact response
### Requirement: Scoped turn guidance
The bridge SHALL return advisory sequences and filtered relevant facts without mutating the campaign.
#### Scenario: Guard at the gate
- **WHEN** a DM queries a guard with a cover story
- **THEN** the guard perspective contains the cover and no underlying secret
### Requirement: Regression evaluation
Discovery SHALL be measured on hundreds of requests and all registered methods.
#### Scenario: New tool
- **WHEN** a method lacks vocabulary
- **THEN** the coverage test fails
