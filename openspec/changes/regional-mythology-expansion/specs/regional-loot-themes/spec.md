# Regional Loot Themes

## Purpose

Region-specific loot tables that add thematic flavor to the existing CR-based enemy loot system. Enemies defeated in a region have a chance to drop items, gems, and magic items themed to that region's mythology and resources.

## ADDED Requirements

### Requirement: Regional loot theme structure

Regional loot themes SHALL be stored in `data/world/loot_tables.json` under `regional_loot_themes` as a dict keyed by region id. Each regional theme SHALL describe the local drop pools and thresholds.

#### Scenario: Theme fields
- **WHEN** the engine loads a regional theme
- **THEN** the following fields are present
- `name`: display name (e.g., "Gaulish Wilds", "Egyptian Necropolis")
- `mundane_bias`: array of item ids from `data/rules/items.json` or `pliny_items.json` that are thematically common in this region
- `magic_bias`: array of magic item ids from `data/rules/magic_items_pliny.json` that are thematically from this region
- `gem_bias`: array of gem ids that are thematically found in this region
- `special_drops`: array of objects with `{item_id, chance, min_cr}` for rare/legendary items that only drop in this region at CR threshold or higher

#### Scenario: Regional theme validates against item ids
- **WHEN** regional loot theme is loaded and item ids are checked
- **THEN** every mundane_bias item exists in `data/rules/items.json` or `pliny_items.json`
- **THEN** every magic_bias item exists in `data/rules/magic_items_pliny.json`
- **THEN** every special_drops item_id exists in `magic_items_pliny.json`

#### Scenario: Regional theme has valid region id
- **WHEN** regional loot theme is loaded
- **THEN** the region id key exists in `data/world/regions.json` under `regions`

### Requirement: Regional loot integration

The loot system SHALL resolve defeated enemy rewards by CR and applicable regional theme.

#### Scenario: Order of regional selection
- **WHEN** an eligible enemy drops loot
- **THEN** resolve the following steps in order
1. Determine enemy CR band (0-4, 5-10, 11-16, 17-20)
2. Roll base loot (coins, mundane items, magic items, gems) per CR band
3. If the enemy's region has a regional loot theme, apply regional bias:
   - Mundane item table is replaced with `mundane_bias` (instead of CR band default)
   - Magic item rarity distribution is modified to favor `magic_bias` items
   - Gem table is replaced with `gem_bias` (instead of CR band default)
4. Check `special_drops` for region-appropriate rare/legendary items (roll chance for each entry where enemy CR >= min_cr)

#### Scenario: Regional loot bias applies
- **WHEN** loot is rolled for enemy with region_id="gallia_lugdunensis" and CR=8
- **THEN** mundane item table uses gallia regional theme `mundane_bias` (if present)
- **THEN** magic item selection favors gallia regional theme `magic_bias` (if present)

#### Scenario: Regional special drops check
- **WHEN** loot is rolled for enemy with region_id="aegyptus" and CR=14
- **THEN** system rolls for each special_drop entry where region is aegyptus and min_cr <= 14
- **THEN** if roll succeeds, the special_drop item_id is added to loot

### Requirement: Regional coverage

Regional loot themes SHALL be provided for the 7 target regions:
- gallia_lugdunensis (or other gallia_* ids)
- britannia
- aegyptus
- achaea (or other graecia ids)
- hispania_tarraconensis (or other hispania_* ids)
- asia_minor (or other asian ids)
- syria

#### Scenario: All target regions have loot themes
- **WHEN** `regional_loot_themes` is loaded
- **THEN** each target region id appears as a key in `regional_loot_themes`

### Requirement: Loot system is backward-compatible

Enemies with no regional loot theme, or regions without a theme entry, SHALL use the default CR band loot tables without modification. The regional system is opt-in flavor, not a replacement.

#### Scenario: Default loot still works
- **WHEN** loot is rolled for enemy with region_id="germania_magna" (no regional theme)
- **THEN** loot uses default CR band tables unchanged