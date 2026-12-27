## ADDED Requirements
### Requirement: Audience isolation
The engine SHALL separate truth, belief and cover at each committed revision and filter before retrieval.
#### Scenario: Private identity
- **WHEN** a witness sees only a cover
- **THEN** the witness receives no truth or hidden references and a host brief warns against disclosure
### Requirement: Consequential rolls and narration
The game SHALL preserve roll identities, committed outcomes and previous deliveries.
#### Scenario: Regeneration
- **WHEN** narration is regenerated or disputed
- **THEN** the original receipt and roll remain unchanged and any correction is explicit
### Requirement: Durable decisions
The game SHALL check revision, attribution and blocking decisions before applying intent.
#### Scenario: Host restarts
- **WHEN** context is renewed
- **THEN** eligible unresolved choices survive and insufficient space reports overflow
