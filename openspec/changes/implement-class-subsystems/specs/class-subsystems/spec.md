## ADDED Requirements
### Requirement: Discoverable class mechanics
The engine SHALL derive PC techniques and resource counts from the roster, level and path and expose their timing and targets.
#### Scenario: Unqualified character
- **WHEN** a PC requests another path's technique
- **THEN** the turn fails without a debit

### Requirement: Durable resolution
The engine SHALL apply paid effects to actual checks, attacks or actor state and enforce action costs and finite uses.
#### Scenario: Resume play
- **WHEN** a committed preparation is retried after reload
- **THEN** the original receipt returns and the next eligible roll benefits once for a single-use effect
#### Scenario: Recovery
- **WHEN** a party member finishes a short rest
- **THEN** only that member's short-rest pools refresh among those who did not take a long rest

### Requirement: Companion commands
A Beast Master SHALL select a local ordinary species. A Battle Smith SHALL construct a defender. Commands SHALL consume a bonus action and require the correct bond.
#### Scenario: Command a strike
- **WHEN** a qualified owner commands a strike against an adjacent foe on their turn
- **THEN** the attack resolves through combat, the command count increases and the owner retains an unused main action

### Requirement: Timed local work
Coloni SHALL manage one active plot per region. The system SHALL advance clocks for planting and harvest.
#### Scenario: Return to a mature plot
- **WHEN** the farmer returns after 90 game days and gathers the yield
- **THEN** inventory gains twice proficiency in rations and the local plot clears
#### Scenario: Broker a sale
- **WHEN** a Mercator prepares a premium and a sale fails because the goods are missing
- **THEN** the premium remains available for the first successful sale

### Requirement: Consequences through normal actions
The engine SHALL resolve class adjustments using the matching campaign check, attack, defense or spell resource and SHALL preserve unrelated effects.
#### Scenario: Skilled preparation
- **WHEN** a Thief prepares Fast Hands and makes a Stealth check before Acrobatics
- **THEN** only Acrobatics gains the prepared die and repeating the check with a fresh key gets no further bonus
#### Scenario: Defense
- **WHEN** a raging warrior with a guard takes physical damage
- **THEN** rage halves the incoming amount before guard points are consumed
#### Scenario: Spell recovery
- **WHEN** a caster selects an eligible depleted tier
- **THEN** recovery restores one slot and spends points equal to that tier
