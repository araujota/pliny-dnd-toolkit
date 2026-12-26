# Regional Magic Items

## Purpose

Magic items grounded in regional mythology contemporary to ~79 CE, expanding the Pliny-based catalog with items inspired by Gaulish druidic practices, Egyptian magic, Syrian cults, Hispano-Celtic warrior traditions, Greek oracles and mysteries, and Asia Minor Hellenistic traditions.

## ADDED Requirements

### Requirement: Regional magic item structure

Each regional magic item SHALL identify its mechanical effect, regional origin, attunement and value.

#### Scenario: Item fields
- **WHEN** the engine loads an item
- **THEN** it supplies all of the following fields
- `display_name`: item name (English)
- `rarity`: common, uncommon, rare, very_rare, or legendary
- `pliny_ref`: citation to Pliny HN Book/Chapter OR regional mythology source contemporary to ~79 CE
- `effect`: string describing mechanical effect (advantage on saves, +N to rolls, resistance to damage, etc.)
- `value_cp`: integer value in copper pieces (Roman currency: as=1, sestertius=4, denarius=16, aureus=400)
- `attunement`: boolean (true if item requires attunement)
- `description`: flavor text describing the item's appearance and history
- `region_origin`: array of region ids where this item is thematically from (must match `data/world/regions.json`)

#### Scenario: Regional item validates against region ids
- **WHEN** regional magic item is loaded and `region_origin` is checked
- **THEN** every region id exists in `data/world/regions.json` under `regions`

#### Scenario: Regional item has rarity
- **WHEN** regional magic item is loaded
- **THEN** `rarity` is one of: common, uncommon, rare, very_rare, legendary

### Requirement: Regional items are grounded in mythology

Each regional magic item SHALL have a `pliny_ref` citing:
- Pliny HN Book/Chapter (e.g., "Book 16, Ch. 95: Gaulish druids and mistletoe") OR
- Regional mythology source (e.g., "Egyptian Book of the Dead, Spell 27" or "Syrian cult of Atargatis at Hierapolis")

#### Scenario: Pliny or regional citation is present
- **WHEN** regional magic item is loaded
- **THEN** `pliny_ref` contains "Pliny", "Book", or a regional source reference

### Requirement: Regional coverage

Regional magic items SHALL represent each of the seven regional traditions.

#### Scenario: Thematic distribution
- **WHEN** reviewing the regional item roster
- **THEN** check themes in every group below against contemporary evidence
- **Gallia**: druidic items (mistletoe, nemeton, sacred springs), Gaulish gods (Taranis, Esus, Cernunnos)
- **Aegyptus**: Egyptian magic (Isis, Osiris, Horus, Book of the Dead), sacred animals
- **Graecia**: Greek myths (oracles, mysteries, hero relics, monsters)
- **Hispania**: Celtiberian warrior cults, Lusitanian deities (Endovelicus, Bandua)
- **Syria**: Atargatis cult (Hierapolis), Syrian goddess worship, sacred prostitution temples
- **Asia Minor**: Hellenistic traditions, Artemis Ephesia, Pergamon, Anatolian gods
- **Britannia**: Otherworld items, sacred islands, druidic strongholds

#### Scenario: All regions have at least one item
- **WHEN** regional magic items are grouped by `region_origin`
- **THEN** each target region id appears in at least one item's `region_origin`

### Requirement: Item value is in Roman currency

Each regional magic item SHALL have `value_cp` expressed in copper pieces (asses):
- Common: 50-500 cp
- Uncommon: 500-5,000 cp
- Rare: 5,000-50,000 cp
- Very rare: 50,000-250,000 cp
- Legendary: 250,000+ cp

#### Scenario: Item value is reasonable for rarity
- **WHEN** regional magic item is loaded
- **THEN** `value_cp` falls within the expected range for its rarity tier