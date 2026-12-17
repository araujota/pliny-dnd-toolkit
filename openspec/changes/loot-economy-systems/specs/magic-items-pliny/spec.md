## Purpose
Catalog of magic items inspired by Pliny the Elder's Naturalis Historia (Books 28-37 on remedies, gems, metals, magical practices). Items are grounded in Pliny's accounts of antidotes, ritual implements, gem properties, and Roman/Gaulish magical practices.

## ADDED Requirements

### Requirement: Pliny-Sourced Item Catalog
The engine SHALL provide a catalog of magic items (`data/rules/magic_items_pliny.json`) with:
- Item ID, display name, rarity (common/legendary)
- Pliny book references (e.g., "Book 37: Precious Stones")
- Mechanical effects (bonus to checks, resistance, limited-use abilities)
- Value in cp (for buying/selling)

#### Scenario: Emerald of Vitality (Uncommon)
- **WHEN** a player finds or buys an Emerald of Vitality
- **THEN** the item grants advantage on Constitution saves (Pliny Book 37: emeralds preserve eyesight and health)

### Requirement: Regional Magic Item Themes
Magic items SHALL have regional variants:
- **Roma/Italia**: Ritual implements, Roman gods' favors (Jupiter's lightning, Mars's courage)
- **Gallia**: Druidic amulets, misty veil, oak-leaf charms
- **Aegyptus**: Nile gems, papyrus scrolls, Anubis's guidance
- ** Syria/Graecia**: Greek philosophical talismans, Stoic endurance

#### Scenario: Druidic Amulet found in Gallia
- **WHEN** a magic item is rolled in `gallia_lugdunensis`
- **THEN** 40% chance it's a Gaulish/Druidic item (misty veil, oak charm, etc.)

### Requirement: Item Rarity and Power Scaling
Magic item power SHALL scale with rarity:
- **Common**: +1 bonus to one check type, or 1/day minor effect
- **Uncommon**: +1 to AC/attacks/saves, or 1/day moderate effect
- **Rare**: +2 bonus, or 1/day major effect, or limited wish (1x)
- **Very Rare**: +3 bonus, or 2/day major effects
- **Legendary**: Campaign-defining artifact, unique ability

#### Scenario: Legendary item is campaign-defining
- **WHEN** a legendary item is discovered
- **THEN** it has a unique name, backstory (Pliny reference), and game-changing ability (e.g., "Phoenix Feather: once per campaign, revive from death")

### Requirement: Attunement and Curses
Some items SHALL require attunement (short rest to bond) or carry curses (negative effects until removed).

#### Scenario: Cursed ring of Avarice
- **WHEN** a player attunes to a cursed item
- **THEN** they suffer a penalty (e.g., disadvantage on Wisdom saves) until a remove curse spell is cast
