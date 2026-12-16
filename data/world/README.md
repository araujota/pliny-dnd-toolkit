# World Lore Data - Pliny Historical Campaign Setting

This directory contains historical and geographical data for a D&D 5e campaign set in the Roman Empire era (c. 77 CE), based on Pliny the Elder's *Naturalis Historia*.

## File Structure

### Core Data Files

- **regions.json** (83 KB) - Geographic regions of the Roman world
  - 32 regions including provinces, frontier zones, and distant lands
  - Each region has: description, climate, terrain, major cities, resources, gameplay hooks, Pliny references
  - Adjacency graph for travel validation
  - **NEW:** Elemental affinity (fire/water/air/earth/balanced), wind patterns, magical resonance, ley lines

- **peoples.json** (57 KB) - Cultural data for peoples of the Roman world
  - 15 peoples: Romani, Galli, Germani, Britannii, Iberi, Aegyptii, Graeci, Parthi, Numidae, Aethiopes, Indians, Seres, **Monopyres, Gymnosophistae, Sciapodes**
  - Each people has: language, religion, social structure, warfare, customs, relations with Rome, naming conventions, gameplay traits
  - Mechanical traits (skills, abilities) for NPCs
  - **NEW:** Gameplay effects (ability bonuses, skill bonuses, magical potential), campaign hooks

- **natural_history.json** (31 KB) - Creatures, resources, and natural phenomena
  - 8 creatures: lion, elephant, monoceros, manticore, phoenix, **bear, wolf, boar**
  - 5 resources: gold, pepper, silk, **amber, pearls**
  - 3 phenomena: earthquake, volcanic eruption, Nile flood
  - Each entry includes: Pliny's description, mechanical stats (combat stats, values), gameplay hooks
  - **NEW:** Magical potential (innate abilities, ritual use, spell alternatives)

- **historical_timeline.json** (22 KB) - Historical eras and major events
  - 4 eras: Roman Kingdom, Republic, Julio-Claudian Dynasty, Flavian Dynasty
  - 6 wars: Punic Wars, Gallic Wars, Jewish Revolt, **Social War, Servile War, Third Punic War**
  - Each event has: date, description, region affected, campaign hooks
  - **NEW:** Magical events (divine favor, omens, portents)

- **naming_conventions.json** (36 KB) - Naming patterns and generators
  - Roman naming: praenomen + nomen + cognomen structure
  - Celtic, Germanic, Greek naming conventions
  - Place-naming patterns (colonia, municipium, oppidum)
  - Name generator lists for random NPC creation
  - **NEW:** Magical naming (auspicious/inauspicious names, divine names, magical names)
  - **NEW:** Egyptian naming (theophoric names, deities)
  - **NEW:** Jewish naming (theophoric names, prophetic names)

- **hybrid_species.json** (38 KB) - Human-animal hybrid species from Pliny Book 7
  - 6 species: Cynocephali (dog-headed), Blemmyes (faceless), Sciapodes (shadow-foot), Myrmidons (insect-people), Empusae (shape-shifters), Lamiae (serpent-women)
  - Each species has: Pliny reference, D&D 5e stat block, social structure, habitat, roleplay hooks
  - **NEW:** Magical abilities (innate magic, ritual use, spell alternatives)

- **cosmology.json** (39 KB) - Pliny's cosmological structure
  - Four elements: Fire, air, water, earth (qualities, natural place, gameplay effects)
  - Humors: Blood, yellow bile, black bile, phlegm (personality, disease, treatment)
  - Winds: Notus, Septentrino, Eurus, Zephyrus, Boreas, Auster (effects on travel, combat, magic)
  - Celestial bodies: Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn (influences, gameplay effects)
  - Sympathy/antipathy: Natural magic system (attractions/repulsions between substances)
  - Astrology: Planetary hours, decans, omens, astrology spells

- **gameplay_integration.json** (29 KB) - How all systems tie together into actual gameplay
  - Elemental magic system: Spell schools mapped to elements, regional effects, ritual magic
  - Wind/weather system: Wind effects on travel, combat, magic, health
  - Humor/health system: Humoral effects on character, medicine skill checks, bloodletting
  - Astrology/planetary system: Planetary influences, planetary hours, astrology checks
  - Sympathy/antipathy magic: Natural magic rituals, alchemy system
  - Hybrid species gameplay: Innate magical abilities, encounter hooks

## How to Use

### For LLM Narration

When narrating scenes, reference the appropriate data files:

1. **Geographic context**: Load `regions.json` to get climate, terrain, major cities, and gameplay hooks for a region
2. **NPC creation**: Use `peoples.json` for cultural traits, social structure, and naming conventions
3. **Creature encounters**: Reference `natural_history.json` for creature stats, habitat, and loot
4. **Historical events**: Check `historical_timeline.json` for era-appropriate context
5. **Resource economics**: Use `natural_history.json` resources section for values and trade routes

### Example Narration Patterns

**Describing a region:**
```
You enter Gallia Narbonensis, the most Romanized province of Gaul. The Mediterranean climate brings hot, dry summers and mild, wet winters. Massalia (Marseille), founded by Phocean Greeks, is a thriving port city. The land is fertile, producing olive oil and wine. You see Roman roads connecting the region to Italia, and Gaulish farmers working the fields alongside Roman settlers.
```

**Creating an NPC:**
```
Name: Gaius Julius Caesar (Roman citizen)
Background: From a patrician family, educated in rhetoric and philosophy
Traits: Charismatic, ambitious, skilled orator
Skills: Persuasion +5, History +3, Insight +2
Languages: Latin, Greek
Equipment: Tog (ceremonial), gladius (sidearm), letter of introduction
```

**Creature encounter:**
```
A monoceros charges through the Indian forest! This rhinoceros-like beast has a black horn in the middle of its forehead. It's fierce and territorial, hating elephants. Challenge rating 4, AC 13, 68 HP. Its horn deals 2d8 additional damage on a charge. Loot: monoceros horn (150 gp), hide (armor - 100 gp).
```

### Integration with Campaign Engine

The world-lore data integrates with the DM Engine as follows:

1. **Campaign initialization**: Load regions for starting location
2. **Movement validation**: Use region adjacency graph for travel
3. **NPC generation**: Use peoples.json for cultural traits and names
4. **Combat encounters**: Use natural_history.json creature stats
5. **Resource trading**: Use natural_history.json resource values
6. **Historical context**: Use historical_timeline.json for era-appropriate events

## Data Sources

All data is based on:
- **Pliny the Elder, Naturalis Historia** (c. 77 CE) - Primary source for geography, natural history, and cultural descriptions
- **Roman historical records** - Events, wars, emperors, political structure
- **Archaeological evidence** - Settlement patterns, trade routes, material culture

## Version

- Version: 1.0.0
- Last Updated: 2026-12-14
- Status: Validated (all cross-references pass)

## Campaign Seeds

### Sample Campaign Hooks

1. **Merchant Caravan Escort**: "A merchant caravan from Petra needs escort through the deserts of Arabia to Gaza. Bandits threaten the route, and sandstorms are common."

2. **Philosophical Debate**: "Socrates has been accused of impiety in Athens. The trial approaches, and you must navigate the political tensions between democratic Athens and Sparta."

3. **Volcanic Disaster**: "Mount Vesuvius is rumbling. The people of Pompeii ignore the signs. You must evacuate the city before the eruption, but the roads are congested and the wealthy refuse to leave."

4. **Lost Legion**: "The Legions lost in the Teutoburg Forest years ago. Rumors say a survivor is being held by the Cherusci. Find them before the Romans send another expedition."

5. **Silk Road Expedition**: "A merchant claims to know the route to Serica (China). You must escort them through Parthian territory, avoiding both Parthian middlemen and desert raiders."

## Notes

- All data is historically grounded in Pliny's accounts, not modern historical reconstructions
- Mechanical hooks are designed for D&D 5e but can be adapted to other systems
- Cross-references have been validated (all region IDs, people references, and resource sources are consistent)
- The data is content-only - no engine code modifications required
