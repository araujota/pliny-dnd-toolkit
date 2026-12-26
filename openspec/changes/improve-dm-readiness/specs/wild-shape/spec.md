## ADDED Requirements

### Requirement: Persist transformation and reversion
The toolkit SHALL publish versioned class, circle, level, CR, known-region, movement and creature-tag rules plus numerical uses, duration, recharge, action costs, retained traits and spell restrictions before exposing forms. Use the same eligibility function for queries and execution.

#### Scenario: wild-shape-1
- **WHEN** A confirmed level-two Moon Augeo selects an eligible known beast
- **THEN** Spend one use and the correct action, retain one actor identity and underlying HP, merge equipment without transfer, expose form AC, speed, HP and typed attacks, and resolve a real hit on a named NPC.

#### Scenario: wild-shape-2
- **WHEN** Damage exceeds remaining form HP by one
- **THEN** Revert atomically, apply exactly one damage to underlying HP, evaluate downed status and restore legal equipment and actions. Verify exact break, manual revert, expiry, rest and restart across encounters.

#### Scenario: wild-shape-3
- **WHEN** A player chooses Amphisbaena because twin_bites exists
- **THEN** Reject the monstrosity absent an explicit reviewed exception. Reject wrong class, level, movement, unknown forms, exhausted charges, illegal casting and duplicate activation.

#### Scenario: wild-shape-4
- **WHEN** A transformed character is exported or acts in multiplayer
- **THEN** Reject portable departure until reverted unless the format explicitly supports the entire state. Enforce host-only sealed actions and prevent recharge by reconnect.

#### Scenario: Other advertised unlocks
- **WHEN** a Feral Master crosses level seven or a Moon druid reaches levels six, ten or fourteen
- **THEN** check each grant in data/rules/progression.json against an explicit policy row, reject premature activation and keep unimplemented variants visibly unavailable
- **AND** do not confer Circle Forms on a ranger by matching the shared Wild Shape label

#### Scenario: Activation blocked while reversion remains legal
- **WHEN** the last available transformation has been used and the actor is still conscious in beast form
- **THEN** default discovery offers no further transformations, diagnostic discovery explains both locks, and voluntary reversion remains possible subject to encounter action costs
- **AND** reversion alone restores no charges, while an eligible rest reopens discovery

### Requirement: Explain eligibility without spending resources

Form discovery SHALL distinguish an unsupported class, a missing specialization, and a future class-level unlock. It SHALL expose swimming and flying thresholds separately from the challenge rating limit. It SHALL describe casting and passport restrictions for an active form.

#### Scenario: Feral Master below the threshold
- **WHEN** a level-six Feral Master asks to become a wolf
- **THEN** identify the level-seven unlock without implying a rest will unlock it
- **AND** a Hunter of level seven receives the subclass requirement without a promised future level

#### Scenario: The river remains dangerous
- **WHEN** the same Moon build at levels two and four checks the Nile crocodile in Egypt
- **THEN** swimming blocks the lower level only and CR 5 exceeds the CR 1 limit at both levels

#### Scenario: A wolf requests a spell or character passport
- **WHEN** the owner requests a cantrip while retaining wolf form or asks about exporting without reverting
- **THEN** disclose the restriction without spending a slot, issuing a passport or ending the form

#### Scenario: The transformation is locked before a CR limit applies
- **WHEN** a reader checks the wolf before the Feral Master unlock
- **THEN** retain max_cr zero for legacy callers, expose no effective limit, cost or duration, and omit any independent CR rejection
- **AND** report CR 0.5 at level seven only for the matching specialization
