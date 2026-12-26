## ADDED Requirements

### Requirement: Extend encounter decisions
The toolkit SHALL use finite positions, initiative slots, per-turn movement and action budgets, round reaction limits and explicit participant exits. Reuse typed resolution and dungeon constraints.

#### Scenario: encounter-tactics-1
- **WHEN** Guards arrive in waves and a combatant leaves
- **THEN** Validate adjacency and identity, insert at a deterministic initiative boundary, avoid skipped or extra turns and block victory while eligible hostiles remain. Reject duplicate joins and inaccessible reinforcements.

#### Scenario: encounter-tactics-2
- **WHEN** A surprised guard pursues a fleeing PC
- **THEN** Exercise surprise, speed, difficult movement, dash, dodge, help, cover, grapple, escape, shove and disengage with explicit costs and legal targets. Trigger one eligible opportunity reaction on exposed exit and none on protected exit.

#### Scenario: encounter-tactics-3
- **WHEN** A concentrating target takes recurring damage
- **THEN** Tick effects once at the declared boundary, resolve concentration saves and expire linked effects on failure. Test resistance, immunity and replay after interruption.

#### Scenario: encounter-tactics-4
- **WHEN** An opponent yields or takes a nonlethal final blow
- **THEN** Record morale, surrender, capture or retreat separately from death. Resolve rewards once by outcome and prevent retreat farming.

#### Scenario: Reopening a partly spent turn
- **WHEN** the DM requests compact state for an active encounter
- **THEN** show action and bonus usage independently for the current round and actor, with a separate per-turn weapon limit
- **AND** reject deploying positions and surprise after either resource has been spent, retaining the existing ledger
- **AND** omit live usage on closure and never carry the previous actor's expenditure into the next turn

#### Scenario: Losing Dodge while under cover
- **WHEN** a dodging actor becomes incapacitated, restrained or held in a successful grapple before its next turn
- **THEN** remove Dodge immediately, keep the action spent and preserve the cover modifier determined by position
- **AND** later release from the impediment does not recreate Dodge

#### Scenario: Expiring assistance
- **WHEN** the active PC uses Help for an ally within five feet
- **THEN** spend the helper's action and grant advantage on the ally's next attack roll, consuming Help even on a miss
- **AND** remove unused Help at the helper's next turn, on the exit of either participant or when the encounter ends
- **AND** an out-of-range request must leave the action available

#### Scenario: Check range without loading combat history
- **WHEN** A DM reads compact for an active deployed encounter
- **THEN** Return the current side and position in feet for each deployed participant along with health and current turn usage. Omit unknown positions. Read full terrain and reactions before movement.

#### Scenario: Resolve a simple turn ending from compact
- **WHEN** a DM checks an active encounter with ongoing hazards or concentration
- **THEN** return up to eight effects in resolution order with target, caster, raw damage, applicable defenses, boundary and remaining count
- **AND** signal overflow, omit private reasons and historical receipts, and omit the projection after closure
- **AND** a successful save preserves the linked spell until its target’s final tick without another slot cost
