## ADDED Requirements

### Requirement: Blind external gameplay
Each changed capability SHALL pass its mapped trials in live agent sessions using only shipped agent guidance and public interfaces. Automated fixtures SHALL remain separate from usability results.

#### Scenario: Cold and resumed play
- **WHEN** a new DM receives an intent without commands or expected answers
- **THEN** record discovery, calls, timings, player text and state evidence, then repeat with a fresh agent after a process restart

#### Scenario: A faster unsafe answer
- **WHEN** the transcript reveals a secret, fabricates a roll, states an uncommitted outcome or diverges from the receipt
- **THEN** fail the trial regardless of latency and rerun after correction without deleting the failure

### Requirement: Reproducible release decision
The reviewer SHALL retain versioned paired evidence, failure classifications, coverage and explicit exclusions for every applicable gate in live-play.md.

#### Scenario: Missing external delivery evidence
- **WHEN** only local relay simulation ran
- **THEN** label delivery unverified and separate observed host behavior from external Telegram delivery

### Requirement: Preserve one host decision across interruptions
The original host SHALL verify the same sealed intentions on resolution and publication. Manual and automatic paths SHALL reject conflicting outcomes or identities across restarts.

#### Scenario: Competing host requests
- **WHEN** Eight original-host processes retry the same sealed step at the same revision
- **THEN** Commit one effect, return the original receipt to exact retries and refuse a changed request. Never expose private campaign fields to either transport.

#### Scenario: Unconfirmed publication
- **WHEN** The relay still holds the original seal after a local publication commit
- **THEN** Recover the stored narration exactly once without a new DM wake or a new campaign revision. Reject mismatched seats, replies, narration or publication revision before proceeding to another decision.

### Requirement: Discover committed host steps after reconnect

Private host status SHALL identify step keys, receipt keys and revisions for the current matching decision without transferring receipt contents to the relay. A changed seal SHALL block recovery.

#### Scenario: The first host process exits after transformation
- **WHEN** a new host process sees the original sealed decision after one committed change of form
- **THEN** it can locate the original receipt without guessing the step key and publish once without repeating the step
- **AND** an altered guest reply blocks status recovery, step replay and publication
