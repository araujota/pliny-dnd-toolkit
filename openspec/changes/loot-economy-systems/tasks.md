# Tasks

## Data Layer
- [x] Create `data/rules/magic_items_pliny.json` — Pliny-inspired magic item catalog (common through legendary, with Pliny book references)
- [x] Create `data/world/loot_tables.json` — per-enemy loot tables (by CR band), per-region tables (Roma, Gallia, Aegyptus, etc.), container tables (chest, corpse, ruin, hoard)

## Engine Layer
- [x] Create `src/dm_engine/loot.py` — LootGenerator class: roll_enemy_loot(cr, region_id, rng), roll_container_loot(container_type, region_id, rng), roll_hoard_loot(cr_band, rng)
- [x] Create `src/dm_engine/economy.py` — EconomyMutator: add_coins, spend_coins, convert_currency, buy_item, sell_item, add_gem, remove_gem; WealthState; Roman coin system (as/sestertius/denarius/aureus)

## Integration
- [x] Create `src/dm_engine/loot_integration.py` — Helper functions: roll_loot_for_defeated_enemies, add_loot_to_character, buy_item_from_campaign, sell_item_from_inventory, get_character_wealth_summary
- [x] Wire loot into combat resolution — post-combat automatic loot roll for defeated enemies (requires campaign persistence integration)
- [x] Wire wealth into character state — `wealth` field in CharacterState dataclass, inventory entries for non-coin items
- [x] Add money tracking to campaign persistence — serialize/deserialize wealth in campaign JSON (campaign_mode_manager.py)

## Tests
- [x] Smoke test: loot generation determinism (same seed → same loot) — test_loot_and_economy.py
- [x] Smoke test: economy mutations (add/spend/convert/buy/sell) — test_loot_and_economy.py
- [x] Smoke test: integration helpers (loot → character, buy, sell) — test_loot_integration.py
- [x] End-to-end smoke test (encounter → loot → wealth → buy/sell → serialization) — test_loot_economy_smoke.py
- [x] Loot + economy tests pass (34 tests across test_loot_and_economy.py + test_loot_integration.py)

## Validation
- [x] openspec validate loot-economy-systems --strict — no warnings
- [ ] Archive change after integration tasks complete
