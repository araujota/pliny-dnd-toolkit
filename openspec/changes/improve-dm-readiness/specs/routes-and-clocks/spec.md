## ADDED Requirements

### Requirement: Make travel and threats persistent
The toolkit SHALL attach sourced route endpoints, mode, accessibility, duration and uncertainty to existing locations. Drive finite chase, threat and deadline transitions from committed checks and the shared game clock.

#### Scenario: routes-and-clocks-1
- **WHEN** A party travels then rests across a deadline
- **THEN** Validate route and elapsed time, update region only on arrival, fire crossed thresholds once in defined order and preserve partial progress on reload. Reject impossible hops and negative time.

#### Scenario: routes-and-clocks-2
- **WHEN** A chase ends in escape or capture
- **THEN** Apply bounded progress from actual checks. Resolve terminal ties by declared policy, stop further ticks and synchronize custody without inferring death.

#### Scenario: Cross midnight with only a known hour
- **WHEN** A wolf form has one hour left and two patrol events are due in two hours at hour 23 without a known weekday
- **THEN** Show the hour without inferring a weekday. Waiting to hour 24 expires the form alone. Waiting through hour 1 fires both events exactly once in stable order. Repeating the same hour grants no rest or elapsed time.
