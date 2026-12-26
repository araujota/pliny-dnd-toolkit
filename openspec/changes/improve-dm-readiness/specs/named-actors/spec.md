## ADDED Requirements

### Requirement: Respect established NPC facts
The toolkit SHALL bind one narrative identity to one persistent build. Resolve explicit role, culture, class, faction, patron, spells, visible clothing, armor cap, weapon limits and treasure policy before seeded defaults.

#### Scenario: named-actors-1
- **WHEN** A linen-clad unarmed temple priest has no purse
- **THEN** Generate before narration, verify unarmored AC, legal spells, no hidden weapon or coins, visible description and private motives separated. Reload into combat without reroll.

#### Scenario: named-actors-2
- **WHEN** A retry changes the loadout or constraints conflict
- **THEN** Return the frozen build only for identical input. Reject altered keys' payloads or impossible constraints with field-specific guidance and no partial NPC.
