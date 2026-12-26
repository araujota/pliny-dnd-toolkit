# rng-service Specification

## Purpose

Keep independent random streams reproducible from the campaign seed so unrelated draws cannot change an established outcome.

## Requirements

### Requirement: rng-service

The RNG service SHALL provide deterministic randomness via named streams derived from a master seed, such that the same master seed and stream name always produce the same sequence of values, independent of other streams.

#### Scenario: Same seed reproduces same sequence

- **WHEN** two RNGService instances are created with the same master seed and both draw from stream "initiative"
- **THEN** both produce identical sequences of die rolls

#### Scenario: Different streams are independent

- **WHEN** an RNGService draws from stream "initiative" and stream "damage" with the same master seed
- **THEN** the two streams produce different sequences (no cross-contamination)

#### Scenario: Die expression parsing

- **WHEN** the RNG service rolls "2d6+3"
- **THEN** it returns individual die results, the modifier, and the total (sum of dice + modifier)
