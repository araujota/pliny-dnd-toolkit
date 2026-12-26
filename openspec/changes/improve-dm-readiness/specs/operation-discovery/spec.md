## ADDED Requirements

### Requirement: Publish selectable schema and compact views
The toolkit SHALL derive a searchable machine schema and linked docs/AGENT_OPERATIONS.md from both allowlists with signatures, positional and keyword types, defaults, role, mode, prerequisites, effects, key scope, result fields, errors and tested examples. Mark unsupported and narrative-only intents with safe alternatives.

#### Scenario: operation-discovery-1
- **WHEN** A DM needs to record a witness and a temple
- **THEN** Return record_npc(npc_id,data) and record_location(location_id,data), executable stdin envelopes and matching signatures. Fail CI on drift, missing methods or unregistered examples.

#### Scenario: operation-discovery-2
- **WHEN** One fight previously returned 7,456 characters
- **THEN** Show revision, IDs, current actor, HP, AC, actions, slots, statuses, pending choice and changes since a specified revision. Offer full details by reference and a full refresh on unknown cursors.

#### Scenario: operation-discovery-3
- **WHEN** A dry run requires randomness
- **THEN** Return validated prerequisites and unresolved fields without predicting dice, consuming keys or mutating state.
