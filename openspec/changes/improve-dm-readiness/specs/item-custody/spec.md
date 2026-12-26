## ADDED Requirements

### Requirement: Conserve ownership
The toolkit SHALL extend equip and transfer with location-bound custody records, unique quest objects, owner, custodian, quantity, accessibility and claim provenance. Restrict active gear changes to authorized events.

#### Scenario: item-custody-1
- **WHEN** A prisoner loses armor and weapon
- **THEN** Unequip and transfer into a lawful stash atomically. Remove AC and attacks, preserve item identities, distinguish wearing a disguise from passing a check and restore effects only after recovery and equip.

#### Scenario: item-custody-2
- **WHEN** A defeated named opponent outside a normal fight holds a key and purse
- **THEN** Require recorded defeat, reachability and entitlement. Move actual frozen goods once through existing claim rules. Reject live targets, remote rooms, locked stashes, overdrafts and duplicate claims inside and outside dungeons.

#### Scenario: Checking the keeper’s remains
- **WHEN** a fresh DM has an exact name or ID and needs to verify a local defeat or an earlier claim
- **THEN** inspect_custody with claim_for returns identity, prior recipient if claimed, and any local remains holder or applicable defeat key without inventory, private profiles or sibling operations
- **AND** require disambiguation for identical names and independent confirmation of accessibility before transfer
