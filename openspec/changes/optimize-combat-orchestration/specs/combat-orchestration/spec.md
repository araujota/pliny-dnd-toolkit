## ADDED Requirements
### Requirement: Revision-scoped combat context
The bridge SHALL expose a bounded private combat context from one committed snapshot, including current initiative, relevant actions, conditions, costs, targets, ongoing effects and interrupt windows, without duplicating historic encounter receipts.
#### Scenario: Read combat context
- **WHEN** the DM queries an active encounter
- **THEN** all returned facts belong to the indicated campaign revision, and no state is committed.

### Requirement: Conditional ordered turn plans
The engine SHALL validate explicit typed combat operations, execute them in the existing versioned transaction, expose atomic receipts and preserve the existing dice, event keys and action economy.
#### Scenario: Defeat before advancement
- **WHEN** an authorized attack ends the encounter
- **THEN** the valid attack and resulting settlement commit, the unnecessary advance is skipped, and no next action occurs.
#### Scenario: Invalid initial intent or ambiguous retry
- **WHEN** an invalid plan is submitted or an exact committed request is retried
- **THEN** an invalid request commits nothing and an exact retry returns the original receipt without repeating dice or state.
#### Scenario: NPC sequence
- **WHEN** an explicit plan includes consecutive legal NPC turns after the declared player turn
- **THEN** execution stops at another PC, unresolved player reaction, or unresolved interrupt, without retargeting or fabricating a decision.

### Requirement: Typed group hazard
The engine SHALL resolve an established shared hazard's explicit targets with deterministic saves, success/failure damage and optional condition in one operation using existing defenses, concentration, defeat and loot settlement.
#### Scenario: Six exposed combatants
- **WHEN** a legal group hazard supplies an ability, DC, damage and targets
- **THEN** every eligible specified participant receives an individual stored save and applicable outcome in one commitment.

### Requirement: Sealed host turn ownership
New combat decision windows SHALL bind the current actor and initiative round to the sealed player intent, and reject attempts to mechanically advance a later PC turn under the same window.
#### Scenario: Initiative returns to owner
- **WHEN** a sealed decision resolves the owner and subsequent NPCs and then reaches the owner again or another player
- **THEN** that later PC turn requires a new sealed decision.

#### Scenario: Movement crosses a player reaction boundary
- **WHEN** a planned NPC movement would trigger a player opportunity attack
- **THEN** persist the exact movement and ask the eligible defender, without moving or rolling; resume only after their decision, preserving native initiative and interruption.
