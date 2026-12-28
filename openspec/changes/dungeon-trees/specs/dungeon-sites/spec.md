## ADDED Requirements
### Requirement: Minimal branching
New procedural sites SHALL have no loops and exactly one, two or three non-entry leaves at 5–8, 9–14 or 15–18 rooms respectively.
#### Scenario: Largest map
- **WHEN** a site has eighteen rooms
- **THEN** its seventeen edges reach all rooms within seven steps of the entrance and exactly two junctions occur
### Requirement: Guaranteed deepest leader
Every new map SHALL contain exactly one named boss at maximum entrance distance.
#### Scenario: Five-room house
- **WHEN** the party enters the smallest generated house
- **THEN** its fourth step reaches the boss room and the entrance remains safe
#### Scenario: Legacy map
- **WHEN** a saved site lacks a boss or has loops
- **THEN** it retains its links and original actors
