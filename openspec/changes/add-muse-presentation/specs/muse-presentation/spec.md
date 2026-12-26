## ADDED Requirements
### Requirement: Muse status
Muse guidance SHALL end each campaign reply with status based on verified data and audience.
#### Scenario: Shared channel
- **WHEN** the audience is shared or uncertain
- **THEN** no private sheet data appears even in collapsed content
#### Scenario: Committed turn
- **WHEN** the owner sees a result
- **THEN** the footer reflects the matching committed state or signals unavailable
### Requirement: Choices
Selections SHALL express intent and preserve the host decision protocol.
#### Scenario: Old target list
- **WHEN** a player answers an earlier target list
- **THEN** the agent rechecks the target and current window before proceeding
