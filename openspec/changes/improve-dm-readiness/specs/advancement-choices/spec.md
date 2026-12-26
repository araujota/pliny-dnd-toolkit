## ADDED Requirements

### Requirement: Link awards to outcomes
The toolkit SHALL reuse progression.json and CombatAward, CheckAward, NarrativeAward and MilestoneAward. Bind each award to an outcome and beneficiary across all award paths. Show remaining XP, eligible levels and required subclass, ASI, spells and feature choices.

#### Scenario: advancement-choices-1
- **WHEN** An important DC15 success rolls 16+2 or a major discovery occurs
- **THEN** Verify 30 and 50 XP respectively with existing tables. Reject a second grant under a different turn key for the same outcome, including victory and scene overlap.

#### Scenario: advancement-choices-2
- **WHEN** A level is available but a required choice is missing
- **THEN** Return the outstanding options without partial advancement. On confirmation apply one level, show HP, slots and XP changes, preserve expenditure and reject illegal or repeated choices.
