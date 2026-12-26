## ADDED Requirements

### Requirement: Move an inactive campaign safely
The toolkit SHALL provide a versioned offline whole-campaign export, integrity check, compatibility preview and atomic restore distinct from snapshot and passport. Exclude credentials, pending host authority and secrets from transport of hosting configuration.

#### Scenario: offline-migration-1
- **WHEN** An offline owner moves a campaign to a fresh machine
- **THEN** Verify IDs, revision, roster, NPCs, pending decisions, rooms, RNG and receipts. Require explicit source retirement before activating destination. Preserve private game data under owner-only access.

#### Scenario: offline-migration-2
- **WHEN** The save is hosted, corrupt, newer than supported or collides
- **THEN** Fail before activation or overwrite. Require verified deactivation for hosted saves and explicit new provisioning. Demonstrate rollback with one writable authority.
