# deterministic-replay Specification

## Purpose

Reconstruct a campaign from a saved snapshot and subsequent events so that retries and recovery reproduce committed outcomes.

## Requirements

### Requirement: deterministic-replay

The engine SHALL guarantee that replaying the event log from a snapshot with the same RNG seed reproduces identical state, enabling debugging, checkpointing, and verification.

#### Scenario: Replay reproduces state

- **WHEN** a campaign is saved at event_id N, then events N+1..N+k are replayed from the snapshot
- **THEN** the final state equals the state at event N+k (byte-identical serialization)

#### Scenario: Replay with different seed diverges

- **WHEN** replay uses a different RNG seed
- **THEN** outcomes that depend on randomness differ (demonstrating the seed matters)
