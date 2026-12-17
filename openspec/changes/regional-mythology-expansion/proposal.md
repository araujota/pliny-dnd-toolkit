# Regional Mythology Expansion

## Why

The campaign has involved almost entirely sword-and-board enemies. Players need diverse encounters drawn from the regional mythologies of Gallia, Britannia, Aegyptus, Graecia, Hispania, Asia Minor, and Syria—contemporary to ~79 CE when Pliny the Elder published his Naturalis Historia. These creatures and magic items should be grounded in classical sources and the concurrent mythologies of the regional peoples of the time, but present enough variety to enrich encounters without tipping into high-fantasy excess. The world of the Historia Naturalis is fictional history from our perspective, not complete fantasy, so mythological elements must be rooted in what Pliny and contemporary authors recorded.

Additionally, enemies need action profiles beyond naive strike attacks—legendary actions, lair actions, regional effects, and special abilities that create tactical depth and make encounters memorable.

## What Changes

1. **Expanded creature roster** — Add 2-4 mythological creatures per region (7 regions × 3 creatures = ~21 new creatures), grounded in Pliny HN Books 7-8 and regional mythology contemporary to ~79 CE:
   - **Gallia**: Cernunnos (horned god), druidic beasts (sacred groves), Gaulish wolves
   - **Britannia**: Otherworld creatures, sea serpents, mist-spirits
   - **Aegyptus**: Sacred animals (ibis, crocodile), sphinxes, Apis bulls
   - **Graecia**: Minotaurs, centaurs, harpies, various monsters from myth
   - **Hispania**: Celtiberian war beasts, Lusitanian warriors, sacred grove creatures
   - **Asia Minor**: Anatolian monsters, Pergamon beasts, Hellenistic mythological creatures
   - **Syria**: Desert beasts, Atargatis cult creatures, Syrian mythology monsters

2. **Action profiles** — Each creature gets:
   - Legendary actions (3/round, taken after another creature's turn)
   - Lair actions (initiative count 20, 3-4 options)
   - Regional effects (passive environmental effects within 1-6 miles)
   - Multiattack with varied options
   - Special abilities with recharge limits
   - Area attacks at ~70% reduced damage if used every turn

3. **Regional magic items** — Expand `magic_items_pliny.json` with items grounded in regional mythology:
   - Gaulish druidic items (mistletoe, nemeton, sacred springs)
   - Egyptian magical items (Isis magic, Book of the Dead references)
   - Syrian cult items (Atargatis, Hierapolis temple)
   - Hispano-Celtic war items (Celtiberian brotherhoods, warrior cults)
   - Greek mythological items (oracles, mysteries, hero relics)

4. **Regional loot tables** — Update `loot_tables.json` to include region-specific drops:
   - Enemy CR bands with regional flavor
   - Container tables by region
   - Rare/legendary drops by regional theme

5. **Engine integration** — Wire action profiles into combat resolution:
   - Legendary action tracking per combatant
   - Lair action initiative counting
   - Regional effect application on encounter start
   - Special ability recharge tracking

## Capabilities

### New Capabilities

- **regional-creature-profiles**: D&D 5e stat blocks with action profiles for mythological creatures across 7 regions
- **regional-magic-items**: Magic items grounded in regional mythology contemporary to ~79 CE
- **regional-loot-themes**: Region-specific loot tables with enemies, containers, and rare drops

### Modified Capabilities

- **loot-generation**: Add regional flavor to existing CR-based loot distribution
- **combat-resolution**: Track legendary/lair actions and regional effects during encounters

## Impact

- **World data files**: `data/world/natural_history.json`, `data/world/loot_tables.json`, `data/rules/magic_items_pliny.json`
- **Engine modules**: `src/dm_engine/combat.py`, potentially new `src/dm_engine/action_profiles.py` for legendary/lair action tracking
- **Tests**: New test files for creature profiles, regional loot, and action profile integration
- **Campaign impact**: Existing campaigns unaffected (new content is opt-in); new campaigns can use regional encounters