## ADDED Requirements

### Requirement: A full ladder of original spells
The spellbook SHALL add 96 original, mechanically executable spells, three per region. Include circles zero through nine and cover field investigation, movement, wards, rescue, social play, transformation, misdirection, summoning, elemental damage and terrain control. At least a third MUST have a meaningful use without combat.

#### Scenario: A noncombat cast
- **WHEN** an eligible caster uses a seal to check whether a witnessed document changed
- **THEN** reveal only supported tampering, consume the correct cost once and grant neither translation, truth of the contents nor the identity of the culprit
- **AND** unsupported targets fail before a slot or component is spent

### Requirement: Enforce casting and counterplay
A cast SHALL use one shared legality path across preview, play, AI and post-restart state. A valid resisted cast MUST still pay costs. Invalid requests MUST leave the save and RNG unchanged.

#### Scenario: An ongoing effect crosses a scene
- **WHEN** concentration is replaced, broken by damage, dispelled or expires during travel
- **THEN** remove exactly its effects, preserve unrelated sources and never restore a consumed slot on reload
- **AND** test each level boundary, immunity, allied targets, friendly fire, line of effect, interrupted reactions and repeated keys
