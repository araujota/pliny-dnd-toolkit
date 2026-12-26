# combat-engine Specification

## Purpose

Give the DM a single initiative order, turn cursor and encounter lifecycle for all participating actors.

## Requirements

### Requirement: combat-engine

The combat engine SHALL manage encounter lifecycle (start, rounds, turns, end) over campaign state, with initiative order determined by the RNG service.

#### Scenario: Initiative order is deterministic

- **WHEN** combat starts with a given RNG seed
- **THEN** initiative order is computed from the "initiative" RNG stream and is reproducible

#### Scenario: Turn advancement

- **WHEN** the current turn is advanced
- **THEN** the turn index moves to the next combatant, wrapping to the next round when the list is exhausted

#### Scenario: Encounter end

- **WHEN** all combatants on one side are defeated or the encounter is explicitly ended
- **THEN** the encounter status is set to "completed" and a combat_ended event is appended
