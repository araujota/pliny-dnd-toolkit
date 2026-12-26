## Purpose
Tracks player wealth (coins, gems, trade goods) and enables realistic buying, selling, and currency conversion. Roman monetary system: as (copper), sestertius (brass), denarius (silver), aureus (gold).

## ADDED Requirements

### Requirement: Wealth Tracking
Each character SHALL have a `wealth` field tracking:
- `coins`: dict with `as`, `sestertius`, `denarius`, `aureus` (integer counts)
- `gems`: list of `{gem_id, quantity, value_cp}` (emerald, sapphire, diamond, etc.)
- `trade_goods`: list of `{item_id, quantity, value_cp}` (wine amphora, olive oil jar, etc.)

#### Scenario: Character receives 50 sesterces from loot
- **WHEN** loot includes 50 sesterces
- **THEN** `wealth.coins.sestertius` increases by 50

### Requirement: Currency Conversion
The engine SHALL support Roman currency conversion:
- 1 aureus = 25 denarii
- 1 denarius = 4 sesterces
- 1 sesterces = 4 asses

Conversion SHALL be lossless (no fractional coins).

#### Scenario: Convert 100 sesterces to denarii
- **WHEN** a player converts 100 sesterces
- **THEN** they receive 25 denarii (100 / 4 = 25)

### Requirement: Buying and Selling
Characters SHALL be able to buy and sell items using wealth. Prices SHALL reference:
- Item `value_cp` from `data/rules/items.json` or `data/rules/magic_items_pliny.json`
- Regional price modifiers (Rome: +20% for luxury goods; Gallia: -10% for trade goods)

#### Scenario: Buy a potion of healing for 50 sesterces
- **WHEN** a player buys a potion (value_cp: 200 = 50 sesterces)
- **THEN** `wealth.coins.sestertius` decreases by 50, inventory gains the potion

### Requirement: Gem and Trade Good Valuation
Gems and trade goods SHALL have `value_cp` estimates and be sellable to merchants. Sale price SHALL be 50% of value_cp (haggling).

#### Scenario: Sell an emerald worth 1000 cp
- **WHEN** a player sells an emerald (value_cp: 1000)
- **THEN** they receive 500 cp (125 sesterces) in coins
