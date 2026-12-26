## ADDED Requirements

### Requirement: Resume pending decisions safely
The toolkit SHALL offer an optional local helper that persists the exact pending envelope with campaign identity and one generated key before submission, protected from other users and excluding credentials. It carries no game authority.

#### Scenario: decision-recovery-1
- **WHEN** A process exits after commit before displaying a reply
- **THEN** Look up the original receipt, show the compact delta once, mark delivery separately and suppress automatic renarration when delivery is uncertain.

#### Scenario: decision-recovery-2
- **WHEN** A different writer advanced the revision and no receipt exists
- **THEN** Stop for fresh context and a new decision. Never rebase, swap campaigns or generate another key for an ambiguous write.

### Requirement: Ground each decision in durable campaign evidence
The DM SHALL record consequential player-visible claims before narrating them. The bridge SHALL offer scoped recall with the normal context request and a focused read. A recollection never overrides a mechanical record or grants an NPC knowledge.

#### Scenario: A clue falls out of recent context
- **WHEN** an independent DM receives a query about the porter's account after more than five unrelated beats
- **THEN** return the attributed account, its evidence type and stable key within a bounded response. Exclude secret translations and private notes. Preserve the revision on reads.

#### Scenario: Correction, ambiguity and failure
- **WHEN** a witness corrects an account, or a late operation rejects a proposed correction
- **THEN** expose only the latest committed account by default, retain its predecessor for audit, and never convert testimony into established truth. Preserve competing sources separately.

#### Scenario: The player remembers the old wording
- **WHEN** a witness has corrected an account twice and only the earliest public account contains the player's search term
- **THEN** return the current description with the old term in `prior_matches`, exclude the retracted description and preserve the distinction between earlier wording and current testimony

#### Scenario: More than ten records match the same clue
- **WHEN** a DM follows a continuation for a common witness or shared term
- **THEN** return the next bounded page of current accounts and matching identity hints in stable order. Each appears once. Keep retracted and private details out of every page.
- **AND** reject a changed query, campaign or revision and direct the DM to restart the search.

#### Scenario: A fresh DM takes over a promise
- **WHEN** the party makes a public promise and a later player turn paraphrases it after twelve unrelated observations
- **THEN** the writer commits the speaker, terms, kind and substance with the decision before narrating success
- **AND** the next DM supplies distinctive public terms with the ordinary context request on every turn and uses focused recall on a miss without searching raw campaign files
- **AND** the DM reports only supported details, keeps unknown attendance unresolved and leaves the revision unchanged for a question

#### Scenario: A player advances time while the party learns something
- **WHEN** an NPC shares hearsay, the group makes a decision and a player asks to wait an hour
- **THEN** commit separate attributed testimony and a decision alongside the single clock operation even without a request to take notes
- **AND** after unrelated events a fresh DM can advise on the decision from paraphrased clues without changing state
- **AND** a later correction preserves the original source label and leaves the group's decision in force

### Requirement: Keyword coverage across public fact pages

A paginated keyword result SHALL summarize query terms found anywhere in eligible party facts, including inherited correction matches. A GM identity hint alone SHALL NOT establish a match in party knowledge.

#### Scenario: A broad observation search fills the first page
- **WHEN** many lamp observations hide an older wolf report and a private note mentions a fox
- **THEN** fact_terms includes wolf and observation, excludes fox, and paging reaches the report
- **AND** if wolf occurs only in an identity hint, the DM treats a sighting as unconfirmed and can try a known alias

#### Scenario: A retry changes only a scalar type
- **WHEN** a solo or hosted step is retried with true replaced by 1 or 1.0 in a nested operation
- **THEN** reject the changed request without moving the revision or changing the receipt
- **AND** accept an identical request with reordered object keys

#### Scenario: An older save replaces a presented decision
- **WHEN** the journal says presented and the original matching receipt is missing
- **THEN** preserve the pending record, refuse resubmission, acknowledgement and discard, and require reconciliation before proceeding

#### Scenario: The saved value changes type
- **WHEN** an extension changes from a boolean to an equal-valued integer by direct write or draft
- **THEN** persist the new type across restart with one revision increment, reject a competing stale draft and leave object key reordering revision neutral
