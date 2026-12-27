## ADDED Requirements
### Requirement: Party progression
The engine SHALL use the participating party mean for automatic size and the final size for chamber rarity.
#### Scenario: Veteran explorers
- **WHEN** level 17 characters roll 13 on automatic size
- **THEN** they receive a large site, unless an explicit size is supplied
#### Scenario: Bigger rewards
- **WHEN** a large site rolls 3 on a zero-based guarded-room percentile before a legendary chamber exists
- **THEN** that room becomes legendary with the usual enemy and loot restrictions
### Requirement: Visual inspection
A GM atlas SHALL preserve every room and passage while identifying depth, junctions and loops.
#### Scenario: Comparing types
- **WHEN** the atlas is generated
- **THEN** each illustrated site type has one real map of each size
