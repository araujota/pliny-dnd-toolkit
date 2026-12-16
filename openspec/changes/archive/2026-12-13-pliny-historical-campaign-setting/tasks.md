# Tasks

## 1. Geographic Foundation

- [x] 1.1 Create `data/world/regions.json` with Roman Empire provinces (Italia, Gallia, Hispania, Britannia, Aegyptus, Syria, Asia, Achaea, etc.)
- [x] 1.2 Add major cities per region (Rome, Mediolanum, Massalia, Carthago, Alexandria, Antiochia, etc.)
- [x] 1.3 Add natural features: rivers (Rhenus, Nilus, Euphrates, Danubius), mountains (Alpes, Caucasus, Atlas), deserts (Sahara, Syriae Deserto)
- [x] 1.4 Add regions beyond Rome: Germania Magna, Caledonia (Scotland), Hibernia (Ireland), Sarmatia, India, Serica (China), Ethiopia, Parthia
- [x] 1.5 Define adjacency graph: each region lists neighbor region IDs for travel validation

## 2. Peoples and Cultures

- [x] 2.1 Create `data/world/peoples.json` with Celtic peoples: Gauls (all tribes Pliny lists), Belgae, Aquitani
- [x] 2.2 Add Germanic peoples: Cherusci, Suebi, Basternae, Getae
- [x] 2.3 Add British peoples: Britanni, Picti, Caledoni, Iceni
- [x] 2.4 Add Iberian peoples: Iberes, Celtiberi, Lusitani
- [x] 2.5 Add North African peoples: Aegyptii, Libyphoenices (Punic survivors), Numidae, Garamantes, Aethiopes
- [x] 2.6 Add Eastern peoples: Graeci (Greeks), Syri, Parthi, Iudaei (Jews), Arabes Nabataei
- [x] 2.7 Add exotic peoples per Pliny: Monopyres (one-eyed), Gymnosophistae (naked philosophers), Blemmyes (headless), Sciapodes (shadow-feet)
- [x] 2.8 For each people: add physical traits, customs, social structure, relationship with Rome, famous cities, notable individuals

## 3. Historical Timeline

- [x] 3.1 Create `data/world/historical_timeline.json` with Roman kings period (753-509 BCE)
- [x] 3.2 Add Roman Republic (509-27 BCE): Punic Wars, Julius Caesar, civil wars
- [x] 3.3 Add Julian-Claudian dynasty (27 BCE-68 CE): Augustus, Tiberius, Caligula, Claudius, Nero
- [x] 3.4 Add Flavian dynasty (69-96 CE): Vespasian, Titus, Domitian (Pliny dedicated Natural History to Titus)
- [x] 3.5 Add major wars: Punic Wars, Gallic Wars (58-50 BCE), Jewish Revolt (66-73 CE), Batavian Revolt (69-70 CE)
- [x] 3.6 Add natural disasters: eruption of Vesuvius (79 CE, after Pliny wrote, but in his lifetime), earthquakes, famines Pliny mentions
- [x] 3.7 For each event: add date, region affected, key figures, outcomes, impact on world-lore

## 4. Natural History

- [x] 4.1 Create `data/world/natural_history.json` with creatures from Book 8 (land animals): lion, bear, wolf, fox, elephant, panther, hippopotamus, crocodile
- [x] 4.2 Add legendary creatures: monoceros (rhinoceros), manticore, cimex (chimera), draco (dragon), satyrs, fauns
- [x] 4.3 Add birds from Book 10: eagle, owl, peacock, phoenix (legendary), harpies
- [x] 4.4 Add marine creatures from Book 9: whale, dolphin, sea-serpents, mermaids (legendary)
- [x] 4.5 Add natural phenomena: earthquakes, volcanic eruptions, floods (Nile), eclipses, comets
- [x] 4.6 Add resources: gold mines (Hispania, Dalmatia), silver mines (Spain), gems (India, Arabia), pearls (Sarmatia, Red Sea), spices (India, Arabia), incense (Arabia Felix)
- [x] 4.7 For each creature/resource: add Pliny's description, habitat, known locations, mechanical hooks (combat stats, skill checks, value)

## 5. Naming Conventions

- [x] 5.1 Create `data/world/naming_conventions.json` with Latin naming rules: praenomen + nomen + cognomen for Roman citizens
- [x] 5.2 Add local naming patterns: Celtic (Gaulish, British), Germanic, Greek, Egyptian, Semitic
- [x] 5.3 Add place-name patterns: colonia (colony), municipium, oppidum, vicus for settlements
- [x] 5.4 Add natural feature naming: mons (mountain), flumen (river), lacus (lake), desertum (desert)
- [x] 5.5 Provide name generators: list of common praenomina, nomina, cognomina per culture
- [x] 5.6 Document transliteration rules: Greek → Latin, local languages → Latin

## 6. Cross-Reference and Validation

- [x] 6.1 Validate all region IDs in adjacency graphs exist
- [x] 6.2 Validate all people reference valid region_ids for homelands
- [x] 6.3 Validate all events reference valid region_ids
- [x] 6.4 Validate all resources reference valid source_region_ids
- [x] 6.5 Cross-check creature habitats match region climates (e.g., elephants in North Africa/India, not Britannia)
- [x] 6.6 Verify historical dates are internally consistent

## 7. Documentation and Usage

- [x] 7.1 Create `data/world/README.md` explaining file structure and relationships
- [x] 7.2 Document how LLM should reference world-lore data when narrating
- [x] 7.3 Provide examples: "naming an NPC from Gallia", "describing a journey from Rome to Alexandria", "encountering a creature in Germania"
- [x] 7.4 Add to engine usage guide: when to load which world-lore files
- [x] 7.5 Create sample campaign hook: "A merchant caravan from Petra needs escort through deserta Arabia to Gaza"

## 8. Integration Testing

- [x] 8.1 Test that campaign-state can load a region as a starting location
- [x] 8.2 Test that location-movement validates adjacency using region neighbor graph
- [x] 8.3 Test that NPCs from different peoples have mechanically distinct traits (skills, languages)
- [x] 8.4 Test that creatures from natural_history.json can be instantiated as combat encounters
- [x] 8.5 Test that resources from natural_history.json have correct values and rarity
- [x] 8.6 Full test suite passes with no regressions
- [x] 8.7 `openspec validate pliny-historical-campaign-setting --strict` passes