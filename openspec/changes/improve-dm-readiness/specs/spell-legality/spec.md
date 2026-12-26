## ADDED Requirements

### Requirement: Enforce one spell policy
The toolkit SHALL use one versioned player eligibility table for preview, creation, level-up, corrections, projection and execution. Normalize aliases before duplicate detection. Distinguish known lore from typed actions and granted spells from selections.

#### Scenario: spell-legality-1
- **WHEN** A low-level Augeo submits not_a_real_spell, unavailable custos_lotus or inappropriate ictus_invisibilia
- **THEN** Reject each independently with legal alternatives. Test cantrip and leveled limits separately, wrong subclass, duplicate aliases and lawful exceptions. No hidden raw entries.

#### Scenario: spell-legality-2
- **WHEN** A player asks to replace a mistaken selection
- **THEN** Validate the whole resulting set and ownership before a reasoned learn, forget or replace receipt. Preserve spent slots and protected grants, remove stale actions and compare raw versus projected IDs.

#### Scenario: spell-legality-3
- **WHEN** An old save contains invalid or grandfathered selections
- **THEN** Preserve original choices, identify each conflict explicitly and block disputed actions until confirmed correction or documented grandfather policy. Never silently filter or refund.

#### Scenario: A disputed selection becomes eligible on advancement
- **WHEN** an increased selection limit, spell tier or subclass would automatically admit a previously disputed entry
- **THEN** identify the conflict in the corresponding advancement choice, reject the write before mutation and obtain a confirmed correction
- **AND** allow the player to choose the spell at its legal level after clearing the old entry
- **AND** keep unrelated unresolved entries withheld without blocking paths where they remain ineligible

#### Scenario: An eligible spell cannot fit
- **WHEN** the character has already filled a selection category at the proposed level
- **THEN** retain its full eligibility list for reference, show zero remaining picks in that category and omit those spells from optional additions
- **AND** count permitted cantrips and levelled spells separately and exclude grants from the count
