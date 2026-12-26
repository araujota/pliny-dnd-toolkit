## ADDED Requirements

### Requirement: Mandatory preface and direct routing
The canonical entry SHALL fit within 800 words including its table of contents. It SHALL identify role, verified campaign, authoritative read, revision, stable key, blocking receipt, failure recovery, private data boundaries and the prohibition on direct save edits before any optional reading.

#### Scenario: Cold solo resume
- **WHEN** a player asks to continue and multiple saves match
- **THEN** list safe identifying choices and wait for selection before reading private details or writing
- **AND** load only session guidance and committed context, skipping hosting and transfer setup

#### Scenario: Role changes
- **WHEN** a player supplies an invite to another owner's room mid-session
- **THEN** switch to guest guidance without creating a room, requesting host secrets, importing a character or committing a DM turn

### Requirement: Procedures by decision
The index SHALL directly address session setup, character creation, copy versus transfer, turn recovery, setting and travel, exploration, combat, rewards and progression, narration, host setup, guest joining and sanitized feedback. Each route SHALL identify when to read it and when to stop.

#### Scenario: Exploration becomes combat
- **WHEN** an agent crosses a dungeon threshold into combat
- **THEN** read the current room and encounter through existing methods, expose only perceptible details and resolve the next legal decision before narrating
- **AND** avoid rereading setup or exposing the GM map

#### Scenario: Ambiguous result
- **WHEN** a turn response is lost
- **THEN** read the original receipt before retrying, reuse the identical request only if absent and reconcile stale revisions from fresh state
- **AND** never describe a proposed effect as committed

### Requirement: Portable references
All supported skill roots SHALL ship equivalent resolvable procedures without relying on the invoking working directory.

#### Scenario: Broken mirror
- **WHEN** one referenced procedure is absent or differs in a copied mirror
- **THEN** verification fails with its path and the agent stops the affected action without guessing syntax

### Requirement: Player-facing decisions
Agents SHALL present natural concise choices grounded in available mechanics and local lore. Recheck PR #4 before integrating its player guide, preserving PR #5 reporting boundaries.

#### Scenario: Guide still pending
- **WHEN** the player asks for all character options
- **THEN** use available verified catalog entries, distinguish typed effects from flavor and avoid relying on an absent guide or showing commands
- **AND** once integrated, verify every guide option against current data without maintaining another option list

### Requirement: Recover public commitments across DM handoffs

The DM SHALL include a targeted party-knowledge query at each decision and commit lasting public information before narrating it. The reader SHALL search explicit public aliases and the fact kind alongside description, source and ID. A kind match alone is insufficient evidence of identity. Hidden aliases and private notes must never enter search.

#### Scenario: Different wording after a scene change
- **WHEN** Meryt publicly gives a ferryman her word to deliver a jar and a fresh DM is asked about the boatman after twelve unrelated observations
- **THEN** the DM can verify the correct source, location and deadline by known alias or promise search even if the description omits the word promise
- **AND** the lookup commits no travel, item movement or other state change and exposes no unrelated private information

#### Scenario: A trade contact has a different display name
- **WHEN** a reader needs stock or evidence in India (Trade Contact)
- **THEN** the short region header gives the exact key india_trade without requiring the full dossier
- **AND** a mistaken india lookup directs the reader to the region key without silently substituting another region

### Requirement: Campaign identity before access

The agent list SHALL return only exact campaign IDs, titles, dates and counts. The manager SHALL verify an explicitly selected save matches its requested ID on load and transaction. An invalid discovery result SHALL NOT authorize a new campaign.

#### Scenario: Two campaigns have the same title
- **WHEN** a player identifies a save only by a shared name
- **THEN** present safe identifying choices and wait without reading either campaign’s private details
- **AND** a private description on either save stays outside the list response

#### Scenario: A save was renamed or replaced
- **WHEN** the selected file links elsewhere or contains a different valid campaign ID
- **THEN** refuse selection or transaction before rebinding, disclosing a different game or recording an effect
- **AND** preserve both original saves and the previous selection
