## ADDED Requirements

### Requirement: Guarantee a stop on long journeys
The engine SHALL interrupt trips longer than 72 hours at least once before arrival, for any means of passage, without rerolling on reload or chunking.

#### Scenario: Passage and threshold
- **WHEN** an accessible 72-hour voyage or a 73-hour crossing is requested in full
- **THEN** the former can arrive normally and the latter stops with positive time remaining and a stable encounter ID

#### Scenario: A storm blocks the way
- **WHEN** a blocking deadline occurs before or at the encounter hour
- **THEN** charge only the earliest boundary, apply simultaneous events in clock order, retain the stop and prohibit progress while blocked

### Requirement: Support DM-led scenes and recovery
The DM SHALL choose the encounter and offer a response. Travel SHALL remain suspended until the DM records a public outcome. A new DM MUST see the pending decision.

#### Scenario: Dungeon or stranger
- **WHEN** the DM presents an NPC, obstacle, combat, discovery or dungeon and the party engages, avoids or retreats
- **THEN** use existing mechanics, prohibit resumption inside a dungeon or combat, preserve the journey and record exactly one searchable outcome before continuing

#### Scenario: Repeated or changed decisions
- **WHEN** a receipt is lost or a late operation fails
- **THEN** exact retries preserve hours and facts, altered keys or payloads cannot resolve the wrong event, and failed batches leave the prior state intact

### Requirement: Support agreed itineraries
The bridge SHALL accept a custom mode and positive duration for a journey between catalog or registered campaign locations, respecting current location and applicable passage restrictions.

#### Scenario: Split voyage
- **WHEN** the DM advances by one day at a time, rests, then resumes in another process
- **THEN** retain the original mode, total, endpoints and randomized travel hour, without counting rest as progress or allowing a shortened declaration

#### Scenario: A batch tries to pre-resolve the encounter
- **WHEN** a travel call reaches a new encounter and more operations follow in the same batch
- **THEN** reject the batch atomically and require the DM to send the travel call last and offer the player a choice

#### Scenario: A DM-created port changes
- **WHEN** an agreed journey leads to a campaign location and the registered region changes before arrival
- **THEN** reject continuation without advancing time until the original destination is restored
- **AND** prioritize canonical location identity over any similarly named campaign note
