## ADDED Requirements
### Requirement: Reliable architectural matching
The engine SHALL allow direct generation by place and region without a discovery roll and retain prior saved sites.
#### Scenario: Occupied mine
- **WHEN** the party enters a new hostile mine in Italia
- **THEN** the DM generates and enters mine workings with locally appropriate details and inhabitants
#### Scenario: Supper
- **WHEN** the party visits a friendly home for dinner
- **THEN** the DM uses an ordinary scene
### Requirement: Exceptional chambers
The engine SHALL freeze room rarity and register guarded rewards within party caps.
#### Scenario: Legendary chamber
- **WHEN** the party revisits a legendary chamber
- **THEN** the original plan and any claimed reward persist and no second treasure is issued

### Requirement: Retired discovery gate
New CLI sessions and agent operations SHALL omit the old discovery roll. The authority SHALL preserve old receipts and maps.
#### Scenario: Prior miss
- **WHEN** an old campaign holds a failed discovery and the party enters the hostile temple
- **THEN** the GM can create the temple immediately without changing the former result
#### Scenario: Revisit
- **WHEN** an existing site is entered again
- **THEN** the DM uses the existing key and retains visits, actors, notes and opened caches
#### Scenario: Conflict
- **WHEN** a new request combines an explicit catalog ID with a place type, supplies an unsupported place, or anchors to a foreign region
- **THEN** the transaction fails without creating a partial site

### Requirement: Regional specificity
The engine SHALL expose 22 place types across 32 regions alongside the historical local templates, validating local variants, threshold cues and fictional provenance.
#### Scenario: Local mining works
- **WHEN** the party enters mine workings in Hispania Tarraconensis
- **THEN** the map uses a sluice gate and washing floor plan with regional occupants and eligible regional loot
#### Scenario: Different geometries
- **WHEN** deep galleries, a courtyard, stairs or an axial complex are generated
- **THEN** layout bias respects the entrance leaf, seven-step radius, three-link degree and connected room graph

### Requirement: Threat and treasure limits
The generator SHALL make at most one occupied room legendary and preserve entrance safety, a quiet cache, regional item eligibility and the six-cache ceiling.
#### Scenario: Legendary guard
- **WHEN** the first eligible two-percent draw succeeds
- **THEN** the room uses the full encounter budget, a thematic warning and the highest locally eligible cache grade within the level cap
#### Scenario: Locked cache
- **WHEN** the party tries to open the cache before defeating its guards
- **THEN** it receives no treasure and can claim exactly once after clearing the room
