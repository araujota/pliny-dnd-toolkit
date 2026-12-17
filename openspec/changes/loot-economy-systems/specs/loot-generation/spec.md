## Purpose
Generates randomized treasure (coins, gems, magic items, trade goods) when players defeat enemies, search containers, or explore ruins. Loot is determined by enemy challenge rating, geographic region, and container type, grounded in Pliny's Naturalis Historia and D&D 5e treasure tables.

## ADDED Requirements

### Requirement: Enemy Loot Generation
The engine SHALL generate loot when an enemy is defeated, determined by:
- Challenge rating (CR 0-4: common/uncommon; CR 5-10: uncommon/rare; CR 11+: rare+)
- Geographic region (regions.json resources, campaign_hooks)
- Random distribution using the campaign RNG service

#### Scenario: CR 2 bandit defeated in Roma
- **WHEN** a CR 2 enemy is defeated in the `italia` region
- **THEN** loot includes coins (1d6×10 sesterces), possible mundane items, 5% chance of uncommon magic item

### Requirement: Container Loot Generation
The engine SHALL generate loot when a container (chest, corpse, ruin, hoard) is searched, determined by:
- Container type (small chest: 1d4 items; large hoard: 2d6 items + guaranteed magic item chance)
- Region (trade goods from local resources, regional magic item themes)
- Random distribution

#### Scenario: Search a merchant's chest in Lutetia (Gallia)
- **WHEN** a player searches a container in `gallia_lugdunensis`
- **THEN** loot includes regional trade goods (wine, olive oil, Gaulish amber), possible coins, region-appropriate magic item chance

### Requirement: Regional Loot Themes
Loot tables SHALL reference `data/world/regions.json` for:
- `resources` — trade goods common in that region
- `campaign_hooks` — quest-relevant items
- `elemental_affinity` — magic item themes (fire-resistant items in fire-dominant regions)

#### Scenario: Loot from Egypt has papyrus scrolls and Nile gems
- **WHEN** loot is generated in `aegyptus`
- **THEN** possible items include papyrus scrolls, Nile sapphire, Egyptian ritual implements

### Requirement: Magic Item Rarity Distribution
Magic items SHALL follow D&D 5e rarity distribution:
- Common: 50% of magic item rolls
- Uncommon: 30%
- Rare: 15%
- Very Rare: 4%
- Legendary: 1%

#### Scenario: CR 5-10 encounter rolls a magic item
- **WHEN** a magic item is rolled for a CR 5-10 enemy
- **THEN** 70% chance uncommon or lower, 25% chance rare, 5% chance very rare or legendary
