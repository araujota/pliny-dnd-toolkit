## ADDED Requirements

### Requirement: Separate health from custody
The toolkit SHALL represent conscious, downed, stable and dead independently of capture and rescue. Use existing death-save helpers and persisted counters. Define who may stabilize, when saves occur, healing transitions and one rest clock per party.

#### Scenario: survival-1
- **WHEN** An unstable PC reaches its save step
- **THEN** Roll once, verify natural 1 and 20, three successes and three failures against versioned rules. Stop saves on stabilization or death. Test damage while stable and healing above zero.

#### Scenario: survival-2
- **WHEN** A companion stabilizes and rescues a captive
- **THEN** Require access and a lawful method, preserve zero HP until legitimate recovery, release custody independently and reject dead or already ineligible targets.

#### Scenario: survival-3
- **WHEN** A mixed party rests or levels
- **THEN** Report eligibility and skip reason per actor, elapsed hours and resources. Permit eligible recovery after healing. Never resurrect by rest or advancement, including in dungeon rest.

#### Scenario: Physical access on a deployed battlefield
- **WHEN** A helper attempts direct stabilization, healing by hand or rescue, or a captor attempts to seize a subdued target on the deployed line
- **THEN** Use current positions and require at most five feet of separation. Reject a distant attempt before recording an action, a roll or custody. Allow a legal move into reach followed by aid, without automatically moving a character who chose to stay put. Resolve typed spells by their own ranges.

#### Scenario: A poisoned healer with a bonded emerald
- **WHEN** a helper attempts stabilization with a condition imposing disadvantage or an attuned item granting Medicine advantage
- **THEN** use the same DC 10 Wisdom check and proficiency rules as other Medicine checks, cancel opposing effects, record the dice and kept roll and consume one action in combat
- **AND** retain the existing first die for the same save and attempt index, including after restart
- **AND** refuse capture by an incapacitated or departed captor without changing custody
