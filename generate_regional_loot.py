#!/usr/bin/env python3
"""
Generate regional magic items and loot themes.
Based on regional mythologies contemporary to ~79 CE.
"""
import json
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def generate_regional_magic_items():
    """Create regional magic items grounded in mythology."""
    return {
        # GAULIA - Druidic items
        "golden_sickle_of_gaul": {
            "display_name": "Golden Sickle of Gaul",
            "rarity": "rare",
            "pliny_ref": "Pliny HN 16.95: Gaulish druids cut mistletoe with a golden sickle on the sixth day of the moon.",
            "effect": "While holding this sickle, you can harvest mistletoe as an action (no proficiency needed). Mistletoe harvested with this sickle grants advantage on saves against poison and disease. The sickle also functions as a +1 shortsword.",
            "value_cp": 15000,
            "attunement": True,
            "description": "A golden sickle used by Gaulish druids for harvesting sacred mistletoe. The blade glints with inner light even in darkness, and the handle is wrapped in oak bark that never decays.",
            "region_origin": ["gallia_lugdunensis", "gallia_belgica", "gallia_aquitania"]
        },
        "nemeton_acorn_pendant": {
            "display_name": "Acorn of the Nemeton",
            "rarity": "uncommon",
            "pliny_ref": "Gaulish sacred groves (nemeton) recorded by Roman authors. Pliny HN 16.94: druids worship in groves dedicated to the gods.",
            "effect": "While carrying this acorn, you can cast speak with plants once per day. Plants within 30 ft of you are friendly and can share basic information about their surroundings.",
            "value_cp": 2000,
            "attunement": False,
            "description": "A perfect acorn from the sacred oak of a Gaulish nemeton, polished smooth and strung on leather. It hums faintly when near other plants dedicated to the same gods.",
            "region_origin": ["gallia_lugdunensis", "gallia_aquitania"]
        },
        "taranis_thunder_ring": {
            "display_name": "Ring of Taranis",
            "rarity": "very_rare",
            "pliny_ref": "Gaulish thunder god Taranis, recorded by Lucan and on Gaulish coinage with wheel symbols. Pliny HN 2.61: Gaulish gods and Roman interpretations.",
            "effect": "While wearing this ring, you can cast call lightning once per long rest (save DC 15). Additionally, you have resistance to lightning damage.",
            "value_cp": 75000,
            "attunement": True,
            "description": "A bronze ring embossed with the wheel symbol of Taranis, the Gaulish thunder god. Small arcs of electricity dance across the wheel when the wearer is in a storm or holds a weapon.",
            "region_origin": ["gallia_lugdunensis", "gallia_belgica"]
        },
        # BRITANNIA - Otherworld items
        "otherworld_apple_branch": {
            "display_name": "Branch of Apples (Avalon)",
            "rarity": "rare",
            "pliny_ref": "Brittonic Otherworld mythology: islands of apples (Avalon/Môn). Silver bough in Virgil's Aeneid (6.771) reflects Celtic otherworld traditions.",
            "effect": "While holding this branch, you can cast misty step at will (no material components). The branch never wilts, and mist shrouds you when you cast from it.",
            "value_cp": 20000,
            "attunement": True,
            "description": "A branch from the sacred apple trees of the Brittonic Otherworld, silver-barked and always heavy with fruit that never falls. Cutting it releases the smell of orchards at twilight.",
            "region_origin": ["britannia"]
        },
        "mist_thread_spool": {
            "display_name": "Spool of Guidance Thread",
            "rarity": "uncommon",
            "pliny_ref": "Brittonic/Celtic Otherworld traditions: thread used to find one's way through mist or labyrinth (Ariadne's thread parallels).",
            "effect": "This spool holds 10 ft of silvery thread. As an action, you can unspool the thread and it finds its way home (to where it was last stored), even through solid barriers. The thread is immune to damage and cannot be cut.",
            "value_cp": 3000,
            "attunement": False,
            "description": "A wooden spool wound with thread that glimmers like mist. When unspooled, the thread moves of its own accord, leading through darkness and barriers toward its destination.",
            "region_origin": ["britannia"]
        },
        # AEGYPTUS - Egyptian magic
        "eye_of_horus_amulet": {
            "display_name": "Wedjat Eye of Horus",
            "rarity": "rare",
            "pliny_ref": "Egyptian magical papyri and cippi of Horus: protection against venomous bites and stings. Pliny HN 37.11: Egyptian gems and amulets.",
            "effect": "While wearing this amulet, you have advantage on saves against poison and disease. Once per long rest, you can touch a creature and end one disease or poison effect on it.",
            "value_cp": 18000,
            "attunement": True,
            "description": "A faience amulet shaped like the Wedjat eye, painted blue and green, strung on linen. The eye seems to follow observers, and it never collects dust.",
            "region_origin": ["aegyptus"]
        },
        "book_of_the_dead_papyrus": {
            "display_name": "Papyrus of the Dead",
            "rarity": "very_rare",
            "pliny_ref": "Egyptian Book of the Dead (Funeral Rites of the Ancient Egyptians), spells for protection in the underworld. Roman-period Egyptian magical texts.",
            "effect": "This papyrus contains 10 spells. While holding it, you can cast one spell per long rest from this list: speak with dead, protection from evil and good, lesser restoration, remove curse, or revive (the last requires a 10th-level slot equivalent). The papyrus has 3 charges and regains 1d3 expended charges daily at dawn.",
            "value_cp": 120000,
            "attunement": True,
            "description": "A scroll of Egyptian funerary texts, written in hieroglyphs that shift and change when no one is looking. Reading aloud grants brief visions of the Duat (underworld).",
            "region_origin": ["aegyptus"]
        },
        "isis_knot_bracelet": {
            "display_name": "Knot of Isis",
            "rarity": "uncommon",
            "pliny_ref": "Isis worship in the Roman world: Iseium Campense in Rome, Temple of Isis at Pompeii (buried 79 CE). Isis as healer and protector.",
            "effect": "While wearing this bracelet, you have advantage on heals and death saving throws. Once per day, you can touch a creature and grant it advantage on one death saving throw.",
            "value_cp": 4000,
            "attunement": False,
            "description": "A braided bracelet tied with the knot of Isis, a symbol of protection and healing. The knot never loosens, no matter how much the bracelet is worn.",
            "region_origin": ["aegyptus", "italia"]
        },
        # SYRIA - Atargatis cult
        "sacred_fish_scale": {
            "display_name": "Scale of the Sacred Fish",
            "rarity": "uncommon",
            "pliny_ref": "Cult of Atargatis at Hierapolis: sacred fish that could not be eaten. Lucian, De Dea Syria: fish pond sacred to the goddess.",
            "effect": "While carrying this scale, you can breathe underwater for up to 1 hour (no need to surface). The scale glimmers blue-green in water.",
            "value_cp": 3500,
            "attunement": False,
            "description": "A single scale from the sacred fish of Atargatis, shimmering with iridescent light. It is cool to the touch and never dries out, even in the desert.",
            "region_origin": ["syria", "mesopotamia_rome"]
        },
        "dove_of_atargatis_statuette": {
            "display_name": "Dove of Atergatis",
            "rarity": "rare",
            "pliny_ref": "Atargatis worship: doves sacred to the goddess. Lucian, De Dea Syria: doves flew free in the temple precinct.",
            "effect": "This statuette can be transformed into a familiar (use owl or hawk stats) once per day. The familiar serves you for 1 hour, then returns to statuette form. While the familiar is active, you can communicate with birds.",
            "value_cp": 12000,
            "attunement": True,
            "description": "A small bronze statuette of a dove, sacred to Atargatis. In moonlight, the statue's eyes glow, and it sometimes ruffles its wings before returning to stillness.",
            "region_origin": ["syria"]
        },
        "galli_eunuch_dagger": {
            "display_name": "Dagger of the Galli",
            "rarity": "rare",
            "pliny_ref": "Galli priests of Atargatis/Cybele: ritual castration and ecstatic worship. Roman authors (Juvenal, Catullus) describe the Galli.",
            "effect": "While holding this dagger, you can cast suggestion once per day (save DC 14). The dagger grants advantage on CHA checks to influence worshippers of Atargatis or Cybele.",
            "value_cp": 16000,
            "attunement": True,
            "description": "A slender ceremonial dagger used by the Galli in rites to the Syrian goddess. The hilt is wrapped in linen, and the blade is etched with ecstatic symbols that seem to move when viewed from the corner of the eye.",
            "region_origin": ["syria", "asia_minor"]
        },
        # HISPANIA - Celtiberian warrior cults
        "bandua_warrior_torC": {
            "display_name": "Torc of Bandua",
            "rarity": "very_rare",
            "pliny_ref": "Lusitanian and Galician war god Bandua, worshipped by warrior brotherhoods. Epigraphic evidence from Hispania (1st century CE).",
            "effect": "While wearing this torc, you gain +1 to AC and advantage on STR checks and saves against being grappled or restrained. Once per long rest, you can cast shield of faith (no concentration required).",
            "value_cp": 90000,
            "attunement": True,
            "description": "A heavy gold torc in the style of Hispano-Celtic warrior aristocracy, embossed with the wheel symbol of Bandua. It hums faintly before battle.",
            "region_origin": ["hispania_lusitania", "hispania_tarraconensis"]
        },
        "endovelicus_healing_spring_water": {
            "display_name": "Water of Endovelicus",
            "rarity": "uncommon",
            "pliny_ref": "Lusitanian god Endovelicus (Belenus): healing and prophecy. Inscriptions from sanctuaries in Hispania record votive offerings for healing.",
            "effect": "This vial holds 1 flask of sacred water. As an action, you can drink it or give it to another creature. The drinker regains 2d6+2 hit points and ends one disease or poison effect. The vial holds 3 doses and regains all expended doses daily at dawn.",
            "value_cp": 2500,
            "attunement": False,
            "description": "A clay vial stoppered with wax, containing water from a healing spring dedicated to Endovelicus. The water tastes of iron and pine, and it never spoils.",
            "region_origin": ["hispania_lusitania"]
        },
        "celtiberian_oath_bracelet": {
            "display_name": "Bracelet of the Warrior Brotherhood",
            "rarity": "uncommon",
            "pliny_ref": "Celtiberian warrior brotherhoods (hetairoi) recorded by Greek and Roman authors. Oath-brothers fought together until death.",
            "effect": "While wearing this bracelet, you have advantage on CHA checks to rally or inspire allies who share an oath with you (as determined by the GM). Once per short rest, you can grant an ally within 30 ft advantage on one attack roll or saving throw.",
            "value_cp": 3000,
            "attunement": False,
            "description": "A bronze bracelet engraved with Celtic knots, worn by oath-bound warriors of Celtiberian brotherhoods. The bracelet grows warm when near other wearers of the same brotherhood's tokens.",
            "region_origin": ["hispania_tarraconensis"]
        },
        # GRAECIA - Oracles and mysteries
        "laurel_of_delphi_crown": {
            "display_name": "Laurel Crown of Delphi",
            "rarity": "rare",
            "pliny_ref": "Oracle of Delphi: Pythia chewed laurel leaves to enter trance. Plutarch (1st century CE) was priest at Delphi. Laurel sacred to Apollo.",
            "effect": "While wearing this crown, you can cast augury once per day (no material components). Additionally, you have advantage on WIS checks to discern divine messages or omen interpretation.",
            "value_cp": 14000,
            "attunement": True,
            "description": "A crown of laurel leaves that never wilt, dedicated to Apollo at Delphi. The leaves rustle with faint whispers when someone asks a question of the gods.",
            "region_origin": ["achaea", "insularum_graeciae"]
        },
        "eleusinian_mystery_key": {
            "display_name": "Key of the Eleusinian Mysteries",
            "rarity": "very_rare",
            "pliny_ref": "Eleusinian Mysteries: initiation promises a better afterlife. Secret rites in the Telesterion at Eleusis. Roman-period initiation still practiced.",
            "effect": "This bronze key can open any non-magical lock, but only once. After use, the key crumbles to dust. Additionally, while holding the key, you have advantage on saves against being frightened by undead or constructs.",
            "value_cp": 60000,
            "attunement": False,
            "description": "A bronze key shaped like a sheaf of wheat, the sacred symbol of Demeter. It is cold to the touch and seems to absorb light around it.",
            "region_origin": ["achaea", "insularum_graeciae"]
        },
        # ASIA MINOR - Hellenistic traditions
        "artemis_epesia_statuette": {
            "display_name": "Statuette of Artemis of Ephesus",
            "rarity": "rare",
            "pliny_ref": "Cult of Artemis Ephesia: Temple at Ephesus (one of the Seven Wonders). Pliny HN 16.211: the temple and cult.",
            "effect": "While carrying this statuette, you can cast lesser restoration once per day. Additionally, you have advantage on saves against being petrified or turned to stone.",
            "value_cp": 18000,
            "attunement": True,
            "description": "A small wooden statuette of Artemis of Ephesus, carved with multiple bull-testicles (a misinterpretation of the cult image by Romans). The statue is warm to the touch and smells of incense.",
            "region_origin": ["asia_minor"]
        },
        "pergamon_altar_fragment": {
            "display_name": "Fragment of the Great Altar",
            "rarity": "very_rare",
            "pliny_ref": "Pergamon: capital of the Attalid kingdom, Great Altar dedicated to Zeus and Athena. Roman-period architecture and sculpture.",
            "effect": "While holding this marble fragment, you can cast protection from evil and good (no concentration required) and have advantage on saves against being charmed or frightened by celestial or fey creatures.",
            "value_cp": 55000,
            "attunement": True,
            "description": "A fragment of the marble Great Altar of Pergamon, carved with a Gigantomachy relief. The fragment hums with divine power, and small sparks fly when evil approaches.",
            "region_origin": ["asia_minor", "bithynia"]
        }
    }

def generate_regional_loot_themes():
    """Create regional loot themes."""
    return {
        "gallia_lugdunensis": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "sling"],
            "magic_item_bias": "gaulish_religion",
            "price_modifier": 1.1
        },
        "britannia": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "waterskin"],
            "magic_item_bias": "brittonic_otherworld",
            "price_modifier": 1.0
        },
        "aegyptus": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "waterskin"],
            "magic_item_bias": "egyptian_necropolis",
            "price_modifier": 1.3
        },
        "syria": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "incense"],
            "magic_item_bias": "syrian_temple",
            "price_modifier": 1.2
        },
        "hispania_tarraconensis": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "sling"],
            "magic_item_bias": "celtiberian_warrior",
            "price_modifier": 1.15
        },
        "achaea": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "olive_oil"],
            "magic_item_bias": "hellenic_oracle",
            "price_modifier": 1.25
        },
        "asia_minor": {
            "trade_goods": ["rope_hempen", "torch", "rations", "dagger", "incense"],
            "magic_item_bias": "anatolian_temple",
            "price_modifier": 1.2
        }
    }

def main():
    """Generate regional magic items and loot themes."""
    print("=== Generating regional magic items ===")
    items = generate_regional_magic_items()
    print(f"Generated {len(items)} regional magic items")
    for item_id, item in items.items():
        print(f"  - {item_id} ({item['rarity']}) from {item['region_origin']}")
    
    print("\n=== Generating regional loot themes ===")
    themes = generate_regional_loot_themes()
    print(f"Generated {len(themes)} regional loot themes")
    for region_id, theme in themes.items():
        print(f"  - {region_id}: {len(theme['trade_goods'])} trade goods, {theme['magic_item_bias']} bias, {theme['price_modifier']}x prices")
    
    # Load existing files
    with open('data/rules/magic_items_pliny.json') as f:
        mi = json.load(f)
    
    with open('data/world/loot_tables.json') as f:
        lt = json.load(f)
    
    # Merge new items
    mi['items'].update(items)
    print(f"\nUpdated magic_items_pliny.json: {len(mi['items'])} total items")
    
    # Merge new loot themes
    lt['regional_loot_themes'].update(themes)
    print(f"Updated loot_tables.json: {len(lt['regional_loot_themes'])} total regional themes")
    
    # Write back
    with open('data/rules/magic_items_pliny.json', 'w') as f:
        json.dump(mi, f, indent=2)
    
    with open('data/world/loot_tables.json', 'w') as f:
        json.dump(lt, f, indent=2)
    
    print("\nAll regional data generated and saved.")

if __name__ == '__main__':
    main()