# event-store Specification

## Purpose

Retain ordered, append-only SQLite events and snapshot boundaries for auditing and replaying campaign mutations.

## Requirements

### Requirement: event-store

The event store SHALL persist all state-mutating operations as an append-only log in SQLite with monotonic autoincrement IDs, and SHALL support reconstructing state by replaying events from the last snapshot.

#### Scenario: Events are append-only and monotonic

- **WHEN** multiple events are appended to the event store
- **THEN** each event receives a strictly increasing event_id and no prior event is modified

#### Scenario: State reconstruction from snapshot

- **WHEN** a snapshot is taken at event_id N and events N+1..N+k are replayed
- **THEN** the reconstructed state equals the state produced by live mutation

#### Scenario: Snapshot persistence survives restart

- **WHEN** the process restarts and loads the campaign from the database
- **THEN** the current state is reconstructed from the last snapshot plus subsequent events, with no data loss
