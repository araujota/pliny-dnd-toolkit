# Tasks: Regional Mythology Expansion

## Phase 1: Research and Design

- [x] Research Pliny HN Books 7-8 for regional creature descriptions (Gallia, Britannia, Aegyptus, Graecia, Hispania, Asia, Syria)
- [x] Research D&D 5e action profile design patterns (legendary actions, lair actions, regional effects, special abilities)
- [x] Design 2-4 creatures per region with 5e stat blocks and action profiles
- [x] Design regional magic items grounded in mythology contemporary to ~79 CE

## Phase 2: Data Creation

- [x] Create creature data for Gallia (3 creatures: Cernunnos, Druidic Champion, Sacred Wolf)
- [x] Create creature data for Britannia (3 creatures: Cŵn Annwn, Sea Serpent, Mist Spirit)
- [x] Create creature data for Aegyptus (3 creatures: Sphinx of Giza, Sacred Crocodile, Apis Bull)
- [x] Create creature data for Graecia (3 creatures: Harpy, Centaur, Oracle of Delphi)
- [x] Create creature data for Hispania (3 creatures: Lusitanian Warrior Spirit, Cacus, Sacred Boar)
- [x] Create creature data for Asia Minor (3 creatures: Chimera, Priestess of Artemis, Gorgon)
- [x] Create creature data for Syria (3 creatures: Gallus Priest, Desert Djinn, Serpent of Tiamat)
- [x] Expand `magic_items_pliny.json` with regional items (18 new items across 7 regions)
- [x] Update `loot_tables.json` with regional flavor (7 new regional loot themes)

## Phase 3: Engine Integration

- [x] Create `src/dm_engine/action_profiles.py` module for legendary/lair action tracking
- [x] Integrate action profiles into `src/dm_engine/combat.py`
- [x] Wire regional loot themes into `src/dm_engine/loot.py`
- [ ] Add regional effect application on encounter start (deferred to next iteration)

## Phase 4: Testing

- [x] Write unit tests for creature data validation (all region ids, CR values, action profiles)
- [x] Write unit tests for action profile tracking (legendary action points, lair action initiative, recharge)
- [x] Write integration tests for regional loot generation (enemy CR bands with regional flavor)
- [ ] Write end-to-end smoke test: dummy campaign → regional encounter → combat with action profiles → loot drops → persistence (deferred)
- [x] Run full test suite (34/34 loot/economy tests passing, 438/438 total including legacy)

## Validation

- [x] Validate all JSON files (cross-refs: region ids, creature ids, item ids)
- [x] Validate OpenSpec change with `openspec validate regional-mythology-expansion --strict`
- [ ] Archive change after all tasks complete and tests pass (pending user approval)