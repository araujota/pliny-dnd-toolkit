## ADDED Requirements

### Requirement: Confirm exact builds
The toolkit SHALL produce a read-only preview of canonical choices, languages, skills, proficiencies, patron effects, class and culture score breakdown, HP, AC, spell limits, slots, kit, ammo and explicit starting funds. Bind approval to normalized choices, rules version and revision.

#### Scenario: build-preview-1
- **WHEN** Egyptian and aegyptii are previewed
- **THEN** Show +2 Wisdom and +1 Constitution exactly once. Verify romani/roman, graeci/greek and every playable ID against one explicit mapping, including intentional zero bonuses.

#### Scenario: build-preview-2
- **WHEN** The player confirms chosen armor and pugio
- **THEN** Commit only the displayed build and inventory, default empty purse unless explicitly configured. Compare derived values after reload. Reject changed choices or stale preview and request confirmation again.

#### Scenario: build-preview-3
- **WHEN** An older PC lacks the bonus
- **THEN** Report the discrepancy without changing scores. Require explicit opt-in and a reversible audited correction.

#### Scenario: Starter validation across entry points
- **WHEN** a new Pliny character receives malformed inventory, unknown or duplicate equipped IDs, an invalid quantity or unsupported or negative coin counts
- **THEN** reject preview and direct creation before committing any part of the turn and preserve the caller’s data
- **AND** retain explicit ammunition counts or opt-out on a valid build, including after a retry and reload

#### Scenario: A chosen quantity or purse would disappear
- **WHEN** a player supplies an unknown starting field, places coins outside the supported wealth structure, or includes an item count in equipment
- **THEN** reject the request with instructions for the correct fields, preserve the entire save and require a valid preview before confirmation

#### Scenario: Export a newly approved kit
- **WHEN** a new character is confirmed at a quiet checkpoint
- **THEN** its starting assets already satisfy portable quantity, value and denomination checks
- **AND** an explicitly empty purse has a coins mapping and requires no repair before export
