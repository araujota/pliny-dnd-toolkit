# Loot & Economy Systems Implementation

## Why
The campaign currently lacks loot discovery from defeated enemies, treasure hoards, and money tracking. Players have no way to find magic items, gems, or wealth through exploration and combat. This breaks immersion and removes a core RPG reward loop. The Pliny-era setting offers rich source material (Naturalis Historia Books 28-37 on gems, metals, magical remedies) to ground loot in historical/mythological authenticity.

## What Changes
1. **World Data Extensions** — Create loot tables by enemy (CR-based) and by region (Gaul, Rome, Egypt, etc.)
2. **Magic Item Catalog** — Design items grounded in Pliny's accounts: gems with properties, antidotes, ritual implements
3. **Loot Engine** — Roll for treasure when defeating enemies, searching containers, exploring ruins
4. **Economy System** — Track coin (sesterces, denarii, aurei), gems, trade goods; enable buying/selling
5. **Integration** — Wire loot rolls into combat resolution, inventory mutations, and campaign persistence

## Capabilities
- `loot-generation` — NEW: Enemy/region loot table generation
- `economy-tracking` — NEW: Money, gems, trade goods management
- `magic-items-pliny` — NEW: Pliny-inspired magical item catalog

## Impact
- New data files: `data/world/loot_tables.json`, `data/rules/magic_items_pliny.json`
- New engine modules: `src/dm_engine/loot.py`, `src/dm_engine/economy.py`
- Campaign JSON schema: Add `wealth` field to characters (coins, gems, trade_goods)
- Integration points: combat.py (post-combat loot rolls), inventory_mutations.py (money transfers)
- Tests: Smoke tests for loot generation, economy mutations, item discovery
