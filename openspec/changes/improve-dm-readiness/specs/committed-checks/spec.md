## ADDED Requirements

### Requirement: Commit checks and consequences
The toolkit SHALL resolve ability, skill and save requests using persisted actor modifiers, proficiency, difficulty, advantage cancellation and named deterministic streams. Return dice, kept die, modifiers, total, threshold, outcome and eligible rewards.

#### Scenario: committed-checks-1
- **WHEN** An agent investigates, persuades, intimidates, disguises, sneaks or navigates
- **THEN** Resolve using actual proficiencies. Apply only declared valid outcome branches and eligible XP atomically. Reject supplied rolls, fabricated bonuses and impossible consequences.

#### Scenario: committed-checks-2
- **WHEN** A group flees opposing guards
- **THEN** Freeze participants and order, declare tie and group thresholds before rolling, record individual results, advance pursuit once and replay identical results after restart. Reject duplicate participants.

#### Scenario: Recover a result without repeating the roll
- **WHEN** A resumed DM asks about a named PC's earlier check using the scene, skill or check key
- **THEN** Return up to five matching personal results with reasons, totals, outcomes and earned XP. Bind continuation to character, query and revision. Omit opponent rolls, random streams and unrelated operations. A miss leaves the save unchanged.

#### Scenario: Multiple attempts in the same place
- **WHEN** the party asks which of several matching checks was first or last
- **THEN** order equally relevant results by verified original turn and within-turn sequence, most recent first
- **AND** a later repeat of an already committed check cannot change that ordering
- **AND** keep legacy results without reliable timing undated and disclose no sibling operations or private branches
