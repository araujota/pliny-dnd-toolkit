#!/usr/bin/env python3
"""
Generate regional mythological creatures for dm-engine.
Based on Pliny HN Books 7-8 and regional mythologies contemporary to ~79 CE.
"""
import json
import sys

def create_gaulian_creatures():
    """Gaulish mythology: druids, sacred groves, Cernunnos, Taranis."""
    return {
        "cernunnos_wild_huntmaster": {
            "id": "cernunnos_wild_huntmaster",
            "name": "Cernunnos",
            "name_en": "Cernunnos (Horned God)",
            "type": "fey",
            "category": "monstrous",
            "habitat": "Sacred groves (nemeton) of Gaul, deep forests, river valleys.",
            "region_ids": ["gallia_lugdunensis", "gallia_belgica", "gallia_aquitania"],
            "pliny_description": "Gaulish horned god of wild animals, fertility, and the hunt. Recorded on the Gundestrup Cauldron and Gaulish reliefs. Not directly mentioned by Pliny, but druidic practices in sacred groves (HN 16.95) align with his domain.",
            "mechanical_stats": {
                "challenge_rating": "8",
                "armor_class": "15 (natural armor)",
                "hit_points": "127 (17d8 + 51)",
                "speed": "40 ft",
                "strength": 18,
                "dexterity": 16,
                "constitution": 17,
                "intelligence": 14,
                "wisdom": 16,
                "charisma": 18,
                "cr": "8"
            },
            "abilities": {
                "horned countenance": "Creatures that start their turn within 30 ft must succeed on DC 15 WIS save or be frightened until end of their next turn.",
                "wild speech": "Cernunnos can communicate with beasts and fey. Beasts that hear him must succeed on DC 15 WIS save or be charmed for 1 hour.",
                "sacred grove manifestation": "Within a nemeton (sacred grove), Cernunnos has advantage on all saves and his attacks count as magical."
            },
            "combat_tactics": "Fights from horseback with a spear. Calls beasts to fight alongside him. Uses fear and charm to control the battlefield.",
            "encounter_hooks": [
                "Druids summon Cernunnos to protect a sacred grove from loggers.",
                "A Gaulish chieftain worships Cernunnos and sends the hunters against Roman roads.",
                "Cernunnos tests the party's respect for nature before granting passage."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: Cernunnos makes a DC 16 WIS save against being frightened (if already frightened).",
                    "Costs 2 actions: Cernunnos calls 1d4 wolves (CR 1/4) within 60 ft. They appear in unoccupied spaces and act immediately after him.",
                    "Costs 2 actions: Cernunnos throws his spear. Make a ranged attack (+7, reach 60/120). Hit: 11 (2d6+4) piercing damage."
                ],
                "lair_actions": [
                    "On initiative count 20, roots and vines animate in a 30 ft radius. Creatures must succeed on DC 14 DEX save or take 7 (2d6) piercing damage and have speed reduced to 0 until start of their next turn.",
                    "On initiative count 20, a pack of spectral hounds appears. They howl, forcing DC 13 WIS save or frightened until end of next turn.",
                    "On initiative count 20, Cernunnos and allies within the grove gain +2 AC and advantage on saves."
                ],
                "regional_effects": "Within 6 miles of a nemeton dedicated to Cernunnos: animals are docile toward humanoids; plants grow 2x faster; disadvantage on saves against fear.",
                "recharge_abilities": {"wild speech": "5-6"}
            }
        },
        "gaulish_druidic_champion": {
            "id": "gaulish_druidic_champion",
            "name": "Druidicus Campio",
            "name_en": "Druidic Champion",
            "type": "humanoid",
            "category": "monstrous",
            "habitat": "Sacred groves, druidic strongholds, Gaulish tribal territories.",
            "region_ids": ["gallia_lugdunensis", "gallia_aquitania", "gallia_belgica"],
            "pliny_description": "Druids as warrior-priests who defended sacred sites. Pliny (HN 16.95) describes their rituals with mistletoe and oak; Lucan records human sacrifice to Gaulish gods.",
            "mechanical_stats": {
                "challenge_rating": "6",
                "armor_class": "14 (hide armor + shield)",
                "hit_points": "97 (13d8 + 39)",
                "speed": "30 ft",
                "strength": 14,
                "dexterity": 12,
                "constitution": 15,
                "intelligence": 13,
                "wisdom": 17,
                "charisma": 14,
                "cr": "6"
            },
            "abilities": {
                "spellcasting": "4th-level spellcaster. Spells: druid spell list. DC 15, +6 to hit. Spells (requires concentration): call lightning, animal shapes, plant growth.",
                "mistletoe ward": "Once per day, the druid can consume mistletoe (harvested from oak) to gain advantage on all saves for 1 hour.",
                "oak resistance": "The druid has resistance to bludgeoning and piercing damage from non-magical weapons while within a sacred grove."
            },
            "combat_tactics": "Casts spells from range, then engages in melee with a sickle-shaped sword. Calls lightning when surrounded.",
            "encounter_hooks": [
                "Druids attack Roman loggers desecrating a nemeton.",
                "A druidic champion guards a hostage or sacred site.",
                "Druids seek to assassinate a Roman collaborator."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The druid casts a cantrip (produce flame, druidcraft, or guidance).",
                    "Costs 1 action: The druid makes a DC 13 WIS save against a condition (frightened, charmed, poisoned).",
                    "Costs 2 actions: The druid moves up to half speed and makes a melee attack with their sickle sword (+5, 1d6+2 slashing)."
                ],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {"mistletoe ward": "long rest"}
            }
        },
        "gaulish_sacred_wolf": {
            "id": "gaulish_sacred_wolf",
            "name": "Lupus Sacrum",
            "name_en": "Sacred Gaulish Wolf",
            "type": "beast",
            "category": "land_animal",
            "habitat": "Forests of Gaul, sacred groves, mountain packs.",
            "region_ids": ["gallia_lugdunensis", "gallia_belgica", "gallia_aquitania"],
            "pliny_description": "Wolves as sacred animals in Celtic culture. Caesar (De Bello Gallico 6.18) notes Gaulish reverence for the wolf. Pliny mentions wolf intelligence and pack behavior (HN 8.68).",
            "mechanical_stats": {
                "challenge_rating": "3",
                "armor_class": "13 (natural armor)",
                "hit_points": "52 (7d8 + 21)",
                "speed": "50 ft",
                "strength": 15,
                "dexterity": 15,
                "constitution": 14,
                "intelligence": 6,
                "wisdom": 12,
                "charisma": 8,
                "cr": "3"
            },
            "abilities": {
                "keen hearing and smell": "Advantage on Wisdom (Perception) checks relying on hearing or smell.",
                "pack tactics": "When the wolf hits with an attack and an ally is within 5 ft of the target, the ally can make a reaction melee attack against the target.",
                "sacred howl": "Once per short rest, the wolf howls. All allies within 300 ft gain advantage on attack rolls until the end of their next turns."
            },
            "combat_tactics": "Ambushes from cover, isolates weak targets, uses pack tactics to surround prey. Howls to coordinate.",
            "encounter_hooks": [
                "A pack of sacred wolves defends a druidic grove from intruders.",
                "Wolves stalk a Gaulish village, seen as an omen by druids.",
                "A lone sacred wolf tests the party's hunting skills."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {"sacred howl": "short rest"}
            }
        }
    }

def create_britannian_creatures():
    """Brittonic mythology: Otherworld, sea serpents, mist-spirits."""
    return {
        "annwn_hound": {
            "id": "annwn_hound",
            "name": "Cŵn Annwn",
            "name_en": "Hound of Annwn (Otherworld Hound)",
            "type": "fey",
            "category": "land_animal",
            "habitat": "Mist-shrouded hills, ancient burial mounds, Otherworld boundaries.",
            "region_ids": ["britannia"],
            "pliny_description": "Welsh mythology: white hounds with red ears that hunt in Annwn (the Otherworld). Not in Pliny directly, but Brittonic druidic traditions (recorded by Roman authors) align with Otherworld beliefs.",
            "mechanical_stats": {
                "challenge_rating": "5",
                "armor_class": "14 (natural armor)",
                "hit_points": "76 (9d8 + 36)",
                "speed": "60 ft",
                "strength": 16,
                "dexterity": 17,
                "constitution": 16,
                "intelligence": 8,
                "wisdom": 14,
                "charisma": 12,
                "cr": "5"
            },
            "abilities": {
                "spectral howl": "Creatures within 60 ft that hear the hound's howl must succeed on DC 14 WIS save or be frightened for 1 minute. Frightened creatures can repeat the save at the end of each of their turns.",
                "mist camouflage": "The hound has advantage on DEX (Stealth) checks in mist, fog, or darkness. Attacks against it have disadvantage unless the attacker can see through the mist.",
                "otherworldly speed": "The hound can Dash as a bonus action. When it does, it leaves a trail of mist that obscures vision (lightly obscured, 10 ft radius, 1 minute)."
            },
            "combat_tactics": "Hits and runs, using mist and speed to avoid retaliation. Howls to frighten prey, then closes for the kill.",
            "encounter_hooks": [
                "Hounds hunt across a mist-shrouded barrow field at night.",
                "A druid summons Cŵn Annwn to guard a sacred site from Roman invaders.",
                "Hounds chase a party through the hills, testing their courage."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The hound moves up to half its speed without provoking opportunity attacks.",
                    "Costs 1 action: The hound makes a DC 13 WIS save against being frightened (if already frightened).",
                    "Costs 2 actions: The hound makes two bite attacks (+6, 1d8+3 piercing)."
                ],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of a barrow field dedicated to Annwn: mist appears at dusk (heavily obscuring); undead are drawn to the area; disadvantage on WIS saves against fear.",
                "recharge_abilities": {}
            }
        },
        "sea_serpent_of_st_goes": {
            "id": "sea_serpent_of_st_goes",
            "name": "Serpens Maris",
            "name_en": "Sea Serpent (Madoc's Serpent)",
            "type": "monstrosity",
            "category": "aquatic",
            "habitat": "Seas around Britannia, coastal caves, underwater trenches.",
            "region_ids": ["britannia"],
            "pliny_description": "Pliny (HN 8.91) describes sea serpents and monsters in Ocean. Irish/Welsh legends of sea serpents (Boann's serpent, Madoc's serpent) predate Christianization.",
            "mechanical_stats": {
                "challenge_rating": "10",
                "armor_class": "16 (thick scales)",
                "hit_points": "150 (16d10 + 64)",
                "speed": "20 ft, swim 60 ft",
                "strength": 20,
                "dexterity": 12,
                "constitution": 18,
                "intelligence": 4,
                "wisdom": 10,
                "charisma": 6,
                "cr": "10"
            },
            "abilities": {
                "constrict": "The serpent grapples a creature (DC 17 STR or DEX contest). On a success, the target is restrained. The serpent can constrict: 18 (4d8) bludgeoning damage, and the target must succeed on DC 15 CON save or have disadvantage on saves until end of next turn.",
                "water breathing": "The serpent can breathe underwater and in salt water.",
                "tsunami surge": "Once per long rest, the serpent creates a wave up to 20 ft high in a 60 ft cone. Creatures must succeed on DC 17 STR save or take 22 (5d8) bludgeoning damage and be pushed 30 ft."
            },
            "combat_tactics": "Ambushes from water, constricts large prey, uses wave attacks against groups on ships or shorelines.",
            "encounter_hooks": [
                "A sea serpent attacks fishing boats off the coast of Britannia.",
                "Druids summon a serpent to protect a coastal sacred site.",
                "A serpent guards a treasure hoard in a sea cave."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The serpent makes a DC 13 STR save against being grappled or restrained.",
                    "Costs 1 action: The serpent makes a tail attack (+9, reach 15 ft, 2d6+5 bludgeoning).",
                    "Costs 2 actions: The serpent moves up to half its speed (swimming) without provoking opportunity attacks."
                ],
                "lair_actions": [
                    "On initiative count 20, a wave crashes over a 60 ft radius. Creatures must succeed on DC 14 DEX save or be knocked prone and take 7 (2d6) bludgeoning damage.",
                    "On initiative count 20, the serpent and allies within 120 ft of water gain +2 AC and advantage on STR checks.",
                    "On initiative count 20, water jets erupt in three 10 ft cubes. Creatures must succeed on DC 15 DEX save or take 10 (3d6) bludgeoning damage and be pushed 10 ft."
                ],
                "regional_effects": "",
                "recharge_abilities": {"tsunami surge": "long rest"}
            }
        },
        "mist_spirit_of_britannia": {
            "id": "mist_spirit_of_britannia",
            "name": "Spiritus Nebulae",
            "name_en": "Mist Spirit",
            "type": "fey",
            "category": "monstrous",
            "habitat": "Misty moors, fog-shrouded islands, Otherworld boundaries.",
            "region_ids": ["britannia"],
            "pliny_description": "Brittonic belief in mist and fog as portals to the Otherworld. Roman authors noted the misty islands sacred to druids (Anglesey, Scilly). Pliny (HN 4.102) describes insular mist and Otherworld beliefs.",
            "mechanical_stats": {
                "challenge_rating": "4",
                "armor_class": "13 (natural invisibility)",
                "hit_points": "67 (11d8 + 22)",
                "speed": "40 ft, fly 40 ft (hover)",
                "strength": 10,
                "dexterity": 17,
                "constitution": 14,
                "intelligence": 12,
                "wisdom": 15,
                "charisma": 16,
                "cr": "4"
            },
            "abilities": {
                "mist form": "The spirit is invisible except in direct sunlight. It has advantage on DEX (Stealth) checks in mist or fog.",
                "chill touch": "Melee Spell Attack: +5 to hit, reach 5 ft., one target. Hit: 10 (3d6) cold damage, and the target's speed is reduced by 10 ft until the end of the spirit's next turn.",
                "fog cloud": "The spirit can cast fog cloud (save DC 13) once per short rest, no material components required."
            },
            "combat_tactics": "Strikes from invisibility, retreats into mist, chills and slows prey before finishing them off.",
            "encounter_hooks": [
                "Mist spirits guide or mislead travelers on a fog-shrouded moor.",
                "Spirits attack a Roman patrol lost in mist.",
                "A druid bargains with mist spirits for safe passage through Otherworld territory."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The spirit turns invisible until the start of its next turn or until it attacks.",
                    "Costs 1 action: The spirit moves up to half its speed (including flying) without provoking opportunity attacks.",
                    "Costs 2 actions: The spirit makes two chill touch attacks (+5, 3d6 cold damage)."
                ],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of a mist-shrouded island or moor: fog rolls in at dawn (heavily obscuring); disadvantage on Perception checks that rely on sight; fey creatures have advantage on saves against being frightened.",
                "recharge_abilities": {"fog cloud": "short rest"}
            }
        }
    }

def create_egyptian_creatures():
    """Egyptian mythology: Isis, Osiris, sacred animals, sphinxes."""
    return {
        "sphinx_of_giza": {
            "id": "sphinx_of_giza",
            "name": "Sphinx Gizehensis",
            "name_en": "Sphinx of Giza",
            "type": "monstrosity",
            "category": "monstrous",
            "habitat": "Deserts, sacred necropolises, temple precincts.",
            "region_ids": ["aegyptus"],
            "pliny_description": "Pliny (HN 7.2.14) describes sphinxes: 'brown hair, two breasts.' Egyptian sphinxes guard sacred sites and pose riddles.",
            "mechanical_stats": {
                "challenge_rating": "9",
                "armor_class": "17 (natural armor)",
                "hit_points": "136 (16d10 + 48)",
                "speed": "40 ft, fly 60 ft",
                "strength": 20,
                "dexterity": 12,
                "constitution": 17,
                "intelligence": 16,
                "wisdom": 15,
                "charisma": 18,
                "cr": "9"
            },
            "abilities": {
                "riddling presence": "When the sphinx reduces a creature to 0 HP or a creature starts its turn within 30 ft, the target must succeed on DC 15 INT save or be stunned until the end of its next turn as it is overwhelmed by the sphinx's riddles.",
                "desert stride": "The sphinx ignores difficult terrain in desert environments and can move through creatures' spaces (no opportunity attacks from creatures it moves over).",
                "sacred guardian": "The sphinx has advantage on attack rolls against creatures that have desecrated a sacred site or stolen from a tomb."
            },
            "combat_tactics": "Guards its territory, uses riddling presence to stun intruders, then attacks with claws and bite.",
            "encounter_hooks": [
                "A sphinx guards a pharaoh's tomb from looters.",
                "Sphinx poses riddles to travelers, rewarding wisdom and punishing arrogance.",
                "A sphinx attacks Roman grave robbers desecrating Egyptian sacred sites."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The sphinx makes a DC 14 WIS save against being charmed or frightened.",
                    "Costs 1 action: The sphinx poses a riddle. One creature within 60 ft must succeed on DC 14 INT save or be stunned until the end of its next turn.",
                    "Costs 2 actions: The sphinx makes two claw attacks (+9, 2d6+5 slashing)."
                ],
                "lair_actions": [
                    "On initiative count 20, sand blows in a 30 ft radius. Creatures must succeed on DC 14 CON save or be blinded until end of their next turn.",
                    "On initiative count 20, the sphinx and allies within 120 ft gain +2 AC and advantage on INT saves.",
                    "On initiative count 20, a spectral guardian appears (use specter stats) and acts on the sphinx's initiative count."
                ],
                "regional_effects": "Within 6 miles of a sacred necropolis: disadvantage on DEX (Stealth) checks; undead are drawn to the area; advantage on INT saves against being stunned.",
                "recharge_abilities": {}
            }
        },
        "crocodile_of_the_nile": {
            "id": "crocodile_of_the_nile",
            "name": "Crocodilus Nilus",
            "name_en": "Sacred Crocodile of the Nile",
            "type": "beast",
            "category": "aquatic",
            "habitat": "Nile River, swampy deltas, sacred pools.",
            "region_ids": ["aegyptus"],
            "pliny_description": "Pliny (HN 8.72) describes Egyptian crocodiles as sacred to certain gods. Crocodiles were worshipped in some nomes and mummified as offerings.",
            "mechanical_stats": {
                "challenge_rating": "5",
                "armor_class": "14 (thick scaly hide)",
                "hit_points": "85 (10d10 + 30)",
                "speed": "30 ft, swim 50 ft",
                "strength": 19,
                "dexterity": 10,
                "constitution": 17,
                "intelligence": 2,
                "wisdom": 10,
                "charisma": 5,
                "cr": "5"
            },
            "abilities": {
                "death roll": "When the crocodile hits with a bite attack, it can grapple the target (DC 15 STR escape). If grappled, the crocodile can roll, dealing automatic bite damage and moving the target up to 20 ft in any direction.",
                "ambush predator": "The crocodile has advantage on attack rolls against creatures in water. It can hide in water despite being visible if it stays motionless.",
                "sacred protection": "Crocodiles dedicated to a god (as determined by the GM) have resistance to non-magical weapons."
            },
            "combat_tactics": "Ambushes from water, death-rolls large prey, drags victims underwater.",
            "encounter_hooks": [
                "A sacred crocodile attacks fishermen on the Nile.",
                "Crocodiles guard a sacred pool from profane intruders.",
                "A crocodile is mummified as an offering, and its spirit defends the site."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {}
            }
        },
        "apis_bull_of_memphis": {
            "id": "apis_bull_of_memphis",
            "name": "Apis Memphis",
            "name_en": "Apis Bull (Sacred Bull of Ptah)",
            "type": "beast",
            "category": "land_animal",
            "habitat": "Memphis, sacred enclosures, temple precincts.",
            "region_ids": ["aegyptus"],
            "pliny_description": "Pliny (HN 8.45) describes Egyptian bull worship. Apis was sacred to Ptah, worshipped in Memphis, and mummified after death. Herodotus (Histories 3.28) gives detailed descriptions.",
            "mechanical_stats": {
                "challenge_rating": "4",
                "armor_class": "12 (thick hide)",
                "hit_points": "76 (8d10 + 32)",
                "speed": "50 ft",
                "strength": 18,
                "dexterity": 10,
                "constitution": 16,
                "intelligence": 3,
                "wisdom": 12,
                "charisma": 8,
                "cr": "4"
            },
            "abilities": {
                "sacred charge": "When the bull moves at least 20 ft straight toward a target and hits with a horn attack, the target takes an extra 7 (2d6) piercing damage, and the target must succeed on DC 15 STR save or be knocked prone.",
                "divine blessing": "Once per long rest, the bull can touch a creature (no action required). That creature gains advantage on one saving throw or ability check within 1 hour.",
                "thick hide": "The bull has resistance to bludgeoning, piercing, and slashing damage from non-magical weapons."
            },
            "combat_tactics": "Charges enemies, uses divine blessing to protect worshippers.",
            "encounter_hooks": [
                "An Apis bull is worshipped in a temple, and its priests defend it fiercely.",
                "A bull charges Roman soldiers who desecrated a sacred enclosure.",
                "An Apis bull dies, and its mummification becomes a plot point (who will control the sacred rites?)."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {"divine blessing": "long rest"}
            }
        }
    }

def create_greek_creatures():
    """Greek mythology: oracles, mysteries, monsters, heroes."""
    return {
        "harpy_of_stymphalus": {
            "id": "harpy_of_stymphalus",
            "name": "Harpia Stymphalidos",
            "name_en": "Harpy of Stymphalus",
            "type": "monstrosity",
            "category": "aerial",
            "habitat": "Mountains, forests, storm-wracked islands.",
            "region_ids": ["achaea", "insularum_graeciae"],
            "pliny_description": "Pliny (HN 10.56) describes harpies as birds with women's faces. Greek myth: harpies were the hounds of Zeus, or spirits of the storm winds. The Stymphalian Birds were one of Heracles' labors.",
            "mechanical_stats": {
                "challenge_rating": "6",
                "armor_class": "13 (natural armor)",
                "hit_points": "90 (12d8 + 36)",
                "speed": "20 ft, fly 60 ft",
                "strength": 14,
                "dexterity": 17,
                "constitution": 14,
                "intelligence": 8,
                "wisdom": 12,
                "charisma": 10,
                "cr": "6"
            },
            "abilities": {
                "wind scream": "The harpy screeches with the force of a gale. Creatures within 30 ft must succeed on DC 14 CON save or take 10 (3d6) thunder damage and be knocked prone. Creatures that succeed take half damage and are not knocked prone.",
                "dive attack": "When the harpy flies at least 20 ft straight toward a target and hits with a claw attack, the target takes an extra 7 (2d6) slashing damage.",
                "storm camouflage": "The harpy has advantage on DEX (Stealth) checks in wind, rain, or stormy conditions."
            },
            "combat_tactics": "Dives from above, uses wind scream to disorient groups, then attacks with talons.",
            "encounter_hooks": [
                "Harpies terrorize a Greek colony, stealing food and children.",
                "A harpy guards a sacred oracle site from desecrators.",
                "Harpies attack a ship during a storm, seen as divine retribution."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The harpy flies up to half its flying speed without provoking opportunity attacks.",
                    "Costs 1 action: The harpy makes a DC 14 DEX save against being knocked prone (if already prone).",
                    "Costs 2 actions: The harpy makes two claw attacks (+6, 1d6+3 slashing)."
                ],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of a harpy nest: strong winds (disadvantage on ranged attack rolls); lightning storms; disadvantage on Perception checks that rely on hearing.",
                "recharge_abilities": {}
            }
        },
        "centaur_of_thessaly": {
            "id": "centaur_of_thessaly",
            "name": "Kentauros Thessalios",
            "name_en": "Centaur of Thessaly",
            "type": "monstrosity",
            "category": "land_animal",
            "habitat": "Mountains, forests, plains of Thessaly.",
            "region_ids": ["achaea", "insularum_graeciae", "magna_graecia"],
            "pliny_description": "Pliny (HN 7.3.19) describes centaurs as 'monstrous births' with human upper bodies and horse lower bodies. Greek myth: centaurs were warlike, drunk, and lived in mountains. Chiron was the wise exception.",
            "mechanical_stats": {
                "challenge_rating": "5",
                "armor_class": "12 (leather armor or natural)",
                "hit_points": "76 (9d8 + 36)",
                "speed": "60 ft",
                "strength": 17,
                "dexterity": 14,
                "constitution": 16,
                "intelligence": 10,
                "wisdom": 12,
                "charisma": 10,
                "cr": "5"
            },
            "abilities": {
                "hooves": "The centaur can kick as a bonus action after taking Dash action. Melee Weapon Attack: +5 to hit, reach 5 ft., one target. Hit: 11 (2d8 + 3) bludgeoning damage.",
                "weapon versatility": "The centaur can use melee weapons (xiphos, spear) or ranged weapons (bow) with equal proficiency.",
                "herd tactics": "When two or more centaurs are within 5 ft of a target, they have advantage on attack rolls against that target."
            },
            "combat_tactics": "Charges on horseback, uses hit-and-run tactics, retreats to forest when overwhelmed.",
            "encounter_hooks": [
                "Centaurs raid a Macedonian outpost, drunk on wine.",
                "A wise centaur (Chiron archetype) offers guidance or warns of danger.",
                "Centaurs defend their forest territory from loggers."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The centaur moves up to half its speed without provoking opportunity attacks.",
                    "Costs 1 action: The centaur makes a DC 13 STR save against being grappled.",
                    "Costs 2 actions: The centaur makes a xiphos attack (+6, 1d8+3 slashing) and a hoof attack (+6, 2d8+3 bludgeoning)."
                ],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {}
            }
        },
        "oracle_of_delphi": {
            "id": "oracle_of_delphi",
            "name": "Pythia Delphike",
            "name_en": "Oracle of Delphi (Pythia)",
            "type": "humanoid",
            "category": "monstrous",
            "habitat": "Temple of Apollo at Delphi, sacred caves, oracular sites.",
            "region_ids": ["achaea", "insularum_graeciae"],
            "pliny_description": "Pliny (HN 2.104) describes the oracle at Delphi. Plutarch (1st century CE) was a priest at Delphi and wrote 'On the Decline of Oracles.' The Pythia entered a trance state on a sacred tripod over a chasm.",
            "mechanical_stats": {
                "challenge_rating": "3",
                "armor_class": "10 (robe)",
                "hit_points": "45 (10d8)",
                "speed": "30 ft",
                "strength": 8,
                "dexterity": 10,
                "constitution": 10,
                "intelligence": 16,
                "wisdom": 20,
                "charisma": 18,
                "cr": "3"
            },
            "abilities": {
                "prophecy": "The Pythia can ask the GM one question about future events. The GM provides a cryptic or ambiguous answer. Once per long rest.",
                "divine inspiration": "Allies within 30 ft of the Pythia have advantage on WIS (Religion) checks and WIS (Arcana) checks to identify divine matters.",
                "trance state": "When the Pythia is giving a prophecy, she is incapacitated and has AC 10. She cannot be targeted by attacks unless attackers approach within 5 ft."
            },
            "combat_tactics": "Non-combatant. Flee or beg for protection. Priests defend her.",
            "encounter_hooks": [
                "A city-state sends envoys to consult the oracle before war.",
                "Romans seek the oracle's blessing for a military campaign.",
                "A mysterious figure consults the oracle, and the prophecy drives the plot."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of Delphi: prophetic dreams (DC 15 WIS save or receive a cryptic omen); advantage on WIS (Religion) checks; disadvantage on CHA (Deception) checks within earshot of the temple.",
                "recharge_abilities": {"prophecy": "long rest"}
            }
        }
    }

def create_hispanic_creatures():
    """Hispano-Celtic mythology: warrior cults, Lusitanian deities, sacred groves."""
    return {
        "lusitanian_warrior_spirit": {
            "id": "lusitanian_warrior_spirit",
            "name": "Umbra Bellatoris",
            "name_en": "Lusitanian Warrior Spirit",
            "type": "undead",
            "category": "monstrous",
            "habitat": "Battlefields, burial mounds, sacred groves of warrior cults.",
            "region_ids": ["hispania_lusitania", "hispania_tarraconensis"],
            "pliny_description": "Lusitanian and Celtiberian warrior cults (recorded by Roman authors). Deities like Endovelicus (healing, prophecy) and Bandua (war) were worshipped by warrior brotherhoods. Human sacrifice and ritual combat attested.",
            "mechanical_stats": {
                "challenge_rating": "7",
                "armor_class": "15 (spiritual armor + shield)",
                "hit_points": "112 (15d8 + 45)",
                "speed": "30 ft",
                "strength": 16,
                "dexterity": 12,
                "constitution": 15,
                "intelligence": 10,
                "wisdom": 14,
                "charisma": 12,
                "cr": "7"
            },
            "abilities": {
                "vengeful presence": "Creatures within 30 ft that reduce the spirit to 0 HP or that kill a humanoid within 30 ft must succeed on DC 14 WIS save or be frightened until the end of their next turn.",
                "spirit weapon": "The spirit's weapon attacks count as magical and silvered for overcoming resistance.",
                "call to battle": "Once per short rest, the spirit lets out a war cry. All undead within 60 ft can move up to half their speed as a reaction (no opportunity attacks) toward the spirit."
            },
            "combat_tactics": "Fights recklessly, calls undead reinforcements, terrifies living enemies.",
            "encounter_hooks": [
                "A Roman battlefield is haunted by the spirits of fallen Lusitanians.",
                "Warrior spirits attack a Roman fort built on a sacred site.",
                "A druid summons warrior spirits to defend a grove from invaders."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The spirit makes a DC 14 WIS save against being turned or turned (if applicable).",
                    "Costs 1 action: The spirit moves up to half its speed without provoking opportunity attacks.",
                    "Costs 2 actions: The spirit makes two sword attacks (+6, 1d8+3 slashing plus 1d6 necrotic)."
                ],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of an ancient battlefield: disadvantage on WIS saves against fear; undead have advantage on attack rolls; dreams of battle (DC 12 WIS save or wake exhausted).",
                "recharge_abilities": {"call to battle": "short rest"}
            }
        },
        "caculus_fire_breather": {
            "id": "caculus_fire_breather",
            "name": "Caculus Ignivomus",
            "name_en": "Cacus (Fire-Breathing Monster)",
            "type": "monstrosity",
            "category": "monstrous",
            "habitat": "Caves, gorges, volcanic regions of Italy and Hispania.",
            "region_ids": ["hispania_tarraconensis", "italia"],
            "pliny_description": "Pliny (HN 1.4, 7.4) describes Cacus as a fire-breathing monster who stole Hercules' cattle. Roman myth placed Cacus in a cave on the Aventine Hill. Mythical monsters attributed to Italy and Spain.",
            "mechanical_stats": {
                "challenge_rating": "8",
                "armor_class": "14 (natural armor)",
                "hit_points": "120 (14d8 + 56)",
                "speed": "40 ft",
                "strength": 18,
                "dexterity": 13,
                "constitution": 18,
                "intelligence": 7,
                "wisdom": 10,
                "charisma": 8,
                "cr": "8"
            },
            "abilities": {
                "fire breath": "Recharge 5-6. The monster exhales fire in a 30 ft cone. Each creature must make a DC 16 DEX save, taking 22 (5d8) fire damage on a failure, or half as much on a success.",
                "cave stealth": "The monster has advantage on DEX (Stealth) checks in caves, tunnels, or rocky terrain.",
                "fire immunity": "The monster is immune to fire damage."
            },
            "combat_tactics": "Ambushes from cave, uses fire breath to rout groups, retreats into darkness.",
            "encounter_hooks": [
                "Cacus raids cattle from a Roman pasture and hides them in a cave.",
                "A fire-breathing monster terrorizes a region, and Rome sends hunters.",
                "Cacus is worshipped by a cult that sacrifices to him for protection."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The monster makes a DC 14 CON save against being poisoned or diseased (if applicable).",
                    "Costs 1 action: The monster moves up to half its speed without provoking opportunity attacks.",
                    "Costs 2 actions: The monster makes two claw attacks (+8, 2d6+4 slashing)."
                ],
                "lair_actions": [
                    "On initiative count 20, magma erupts in a 20 ft radius. Creatures must succeed on DC 15 DEX save or take 14 (4d6) fire damage.",
                    "On initiative count 20, smoke fills a 30 ft radius, heavily obscuring it. The monster and allies within the smoke have advantage on attack rolls.",
                    "On initiative count 20, stalactites fall in three 5 ft cubes. Creatures must succeed on DC 14 DEX save or take 10 (3d6) piercing damage."
                ],
                "regional_effects": "Within 6 miles of Cacus's lair: volcanic activity (occasional tremors, sulfur vents); disadvantage on Perception checks that rely on smell; fire resistance to monsters native to the area.",
                "recharge_abilities": {"fire breath": "5-6"}
            }
        },
        "celtiberian_sacred_boar": {
            "id": "celtiberian_sacred_boar",
            "name": "Aprus Sacrum",
            "name_en": "Celtiberian Sacred Boar",
            "type": "beast",
            "category": "land_animal",
            "habitat": "Forests, mountains, sacred groves of Celtiberian tribes.",
            "region_ids": ["hispania_tarraconensis", "hispania_lusitania"],
            "pliny_description": "Celtiberian tribes revered boars as sacred animals (recorded by Roman authors). Boar hunts were rituals of passage. Pliny (HN 8.67) describes boars as dangerous and fierce.",
            "mechanical_stats": {
                "challenge_rating": "4",
                "armor_class": "12 (thick hide)",
                "hit_points": "68 (8d8 + 32)",
                "speed": "50 ft",
                "strength": 17,
                "dexterity": 12,
                "constitution": 16,
                "intelligence": 3,
                "wisdom": 12,
                "charisma": 6,
                "cr": "4"
            },
            "abilities": {
                "vengeful charge": "When the boar is reduced to less than half its hit points, it gains advantage on attack rolls and its charges deal extra damage (an extra 7 (2d6) piercing damage).",
                "ferocious toughness": "The boar has resistance to bludgeoning, piercing, and slashing damage from non-magical weapons while it has half or more of its hit points.",
                "sacred ferocity": "When the boar reduces a creature to 0 HP, it can make a reaction bite attack against a creature within 5 ft."
            },
            "combat_tactics": "Charges recklessly, fights to the death, targets weakened or isolated creatures.",
            "encounter_hooks": [
                "A sacred boar terrorizes a Celtiberian village, seen as an omen.",
                "Boars guard a sacred grove from loggers.",
                "A ritual boar hunt tests the party's hunting skills and courage."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "",
                "recharge_abilities": {}
            }
        }
    }

def create_asian_creatures():
    """Asia Minor/Hellenistic mythology: Pergamon, Ephesus, Anatolian gods."""
    return {
        "chimera_of_lycia": {
            "id": "chimera_of_lycia",
            "name": "Chimara Lykia",
            "name_en": "Chimera of Lycia",
            "type": "monstrosity",
            "category": "monstrous",
            "habitat": "Mountains, volcanic regions, rocky wastelands of Asia Minor.",
            "region_ids": ["asia_minor", "galatia", "cappadocia"],
            "pliny_description": "Pliny (HN 7.5, 11.122) describes the Chimera as a fire-breathing monster with a lion's head, goat's body, and serpent's tail. Greek myth: Bellerophon killed the Chimera with Athena's aid. Found in Lycia (southwestern Asia Minor).",
            "mechanical_stats": {
                "challenge_rating": "10",
                "armor_class": "15 (thick hide + fire-resistant scales)",
                "hit_points": "155 (17d10 + 68)",
                "speed": "40 ft, fly 60 ft",
                "strength": 19,
                "dexterity": 13,
                "constitution": 19,
                "intelligence": 5,
                "wisdom": 12,
                "charisma": 12,
                "cr": "10"
            },
            "abilities": {
                "fire breath": "Recharge 5-6. The Chimera exhales fire in a 30 ft cone. Each creature must make a DC 17 DEX save, taking 22 (5d8) fire damage on a failure, or half as much on a success.",
                "goat head breath": "The goat head breathes fire in a 15 ft radius (no save, 7 (2d6) fire damage, once per round as a bonus action).",
                "multihead attacks": "The Chimera can make three attacks per turn: lion head bite (+9, 2d10+4), goat head headbutt (+9, 2d8+4), serpent tail sting (+9, 2d6+4 plus DC 15 CON save or poisoned for 1 minute)."
            },
            "combat_tactics": "Uses fire breath to rout groups, then closes for multihead attacks. Flies to avoid ground combat when possible.",
            "encounter_hooks": [
                "The Chimera terrorizes a Lycian region, burning crops and livestock.",
                "Bellerophon (or a party acting as heroes) is sent to kill the Chimera.",
                "A cult worships the Chimera as a divine punishment for sins."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The Chimera makes a DC 14 CON save against being poisoned (if already poisoned).",
                    "Costs 1 action: The Chimera flies up to half its flying speed without provoking opportunity attacks.",
                    "Costs 2 actions: The Chimera makes a goat head headbutt attack (+9, 2d8+4 bludgeoning)."
                ],
                "lair_actions": [
                    "On initiative count 20, magma erupts in a 30 ft radius. Creatures must succeed on DC 16 DEX save or take 18 (4d8) fire damage.",
                    "On initiative count 20, sulfur clouds appear in three 10 ft cubes. Creatures must succeed on DC 15 CON save or be poisoned until the end of their next turn.",
                    "On initiative count 20, the Chimera and allies within 120 ft gain resistance to fire damage for 1 round."
                ],
                "regional_effects": "Within 6 miles of the Chimera's lair: volcanic heat (disadvantage on CON saves against extreme heat); fire damage from environmental sources is doubled; advantage on saves against being frightened by monsters.",
                "recharge_abilities": {"fire breath": "5-6"}
            }
        },
        "artemis_of_epesus_priestess": {
            "id": "artemis_of_epesus_priestess",
            "name": "Sacerdos Ephesia",
            "name_en": "Priestess of Artemis of Ephesus",
            "type": "humanoid",
            "category": "monstrous",
            "habitat": "Temple of Artemis at Ephesus, sacred precincts, cities of Asia Minor.",
            "region_ids": ["asia_minor", "bithynia", "galatia"],
            "pliny_description": "Pliny (HN 16.211) describes the Temple of Artemis at Ephesus as one of the Seven Wonders. The cult of Artemis Ephesia was one of the most significant in the Mediterranean world, continuous from Bronze Age through Roman period.",
            "mechanical_stats": {
                "challenge_rating": "6",
                "armor_class": "12 (robe) or 16 (spiritual armor if temple guarded)",
                "hit_points": "88 (13d8 + 26)",
                "speed": "30 ft",
                "strength": 10,
                "dexterity": 14,
                "constitution": 12,
                "intelligence": 16,
                "wisdom": 18,
                "charisma": 16,
                "cr": "6"
            },
            "abilities": {
                "divine command": "The priestess can ask the goddess for aid once per long rest. Effect: the priestess or one ally within 30 ft gains advantage on one attack roll, saving throw, or ability check.",
                "temple guardians": "The priestess can call 1d4 temple guards (use guard stats) to defend the sacred site. They arrive in 1d4 rounds.",
                "sacred site blessing": "Within a temple precinct dedicated to Artemis, the priestess and allies have advantage on WIS saves and can't be frightened."
            },
            "combat_tactics": "Supports temple guards, uses divine command to protect the sacred site, flees if overwhelmed.",
            "encounter_hooks": [
                "Priestess defends the Temple of Artemis from looters or invaders.",
                "A priestess seeks the party's help against a cult desecrating the temple.",
                "Priestess offers a boon (blessing, prophecy, magical item) in exchange for a quest."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The priestess makes a DC 14 CHA check to rally allies within 30 ft. Allies gain advantage on the next attack roll before the start of the priestess's next turn.",
                    "Costs 1 action: The priestess moves up to half its speed without provoking opportunity attacks.",
                    "Costs 2 actions: The priestess makes a dagger attack (+5, 1d4+2 piercing)."
                ],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of a major temple to Artemis: advantage on WIS (Religion) checks; disadvantage on CHA (Deception) checks within sight of the temple; consecrated ground (undead have disadvantage on attack rolls).",
                "recharge_abilities": {"divine command": "long rest"}
            }
        },
        "gorgon_of_the_anatolia": {
            "id": "gorgon_of_the_anatolia",
            "name": "Gorgon Anatolia",
            "name_en": "Gorgon (Serpent-haired Monster)",
            "type": "monstrosity",
            "category": "monstrous",
            "habitat": "Ruins, deserts, cursed sites of Asia Minor.",
            "region_ids": ["asia_minor", "cappadocia", "armenia_minor"],
            "pliny_description": "Pliny (HN 7.56) describes Medusa and the Gorgons. Greek myth: Medusa's gaze turned onlookers to stone. Perseus beheaded her with a mirrored shield. Gorgons were serpentine-haired monsters.",
            "mechanical_stats": {
                "challenge_rating": "9",
                "armor_class": "16 (natural armor + serpent scales)",
                "hit_points": "130 (15d8 + 60)",
                "speed": "40 ft, climb 40 ft",
                "strength": 18,
                "dexterity": 15,
                "constitution": 18,
                "intelligence": 9,
                "wisdom": 12,
                "charisma": 16,
                "cr": "9"
            },
            "abilities": {
                "petrifying gaze": "When a creature starts its turn within 30 ft of the Gorgon and can see the Gorgon's face, the creature must make a DC 16 CON save. On a failure, the creature is restrained as eyes turn to stone. On a success, the creature is immune to this Gorgon's gaze for 24 hours. A restrained creature can repeat the save at the end of each of its turns.",
                "serpent hair": "The Gorgon's hair attacks creatures within 5 ft. As an action, the Gorgon can make 1d4 snake head attacks (+8, 1d4+4 piercing plus DC 14 CON save or poisoned for 1 minute).",
                "stone resilience": "The Gorgon has resistance to non-magical bludgeoning, piercing, and slashing damage."
            },
            "combat_tactics": "Uses petrifying gaze to disable threats, then closes for serpent hair attacks and melee.",
            "encounter_hooks": [
                "A Gorgon terrorizes a region, turning livestock and people to stone.",
                "A hero seeks the Gorgon's head (or a mirror shield) for a quest.",
                "A Gorgon is worshipped as a divine punisher by a cult."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The Gorgon makes a DC 14 CON save against being poisoned (if already poisoned).",
                    "Costs 1 action: The Gorgon moves up to half its speed (including climbing) without provoking opportunity attacks.",
                    "Costs 2 actions: The Gorgon makes one snake hair attack (+8, 1d4+4 piercing plus poison)."
                ],
                "lair_actions": [
                    "On initiative count 20, stone spikes erupt in a 20 ft radius. Creatures must succeed on DC 15 DEX save or take 14 (4d6) piercing damage.",
                    "On initiative count 20, statues of previous victims animate as specters. They appear in unoccupied spaces within 60 ft and act immediately after the Gorgon.",
                    "On initiative count 20, the Gorgon and allies within 120 ft gain advantage on saves against being petrified."
                ],
                "regional_effects": "Within 6 miles of a Gorgon's lair: chance of encountering stone statues (DC 13 WIS save or frightened for 1 minute); disadvantage on saves against being frightened; serpents and vermin are common.",
                "recharge_abilities": {}
            }
        }
    }

def create_syrian_creatures():
    """Syrian/Mesopotamian mythology: Atargatis, Hierapolis, desert beasts."""
    return {
        "atargatis_fish_priest": {
            "id": "atargatis_fish_priest",
            "name": "Gallus Atargatis",
            "name_en": "Gallus Priest of Atargatis",
            "type": "humanoid",
            "category": "monstrous",
            "habitat": "Temple of Atargatis at Hierapolis, sacred pools, Syrian cities.",
            "region_ids": ["syria", "mesopotamia_rome"],
            "pliny_description": "Lucian (De Dea Syria, 1st-2nd century CE) describes the cult of Atargatis at Hierapolis. The Galli were eunuch priests who served the goddess. Sacred fish and doves; ritual castration and ecstatic worship.",
            "mechanical_stats": {
                "challenge_rating": "5",
                "armor_class": "13 (sacred robes)",
                "hit_points": "71 (13d8 + 13)",
                "speed": "30 ft",
                "strength": 10,
                "dexterity": 15,
                "constitution": 12,
                "intelligence": 14,
                "wisdom": 17,
                "charisma": 16,
                "cr": "5"
            },
            "abilities": {
                "ecstatic trance": "The Gallus can enter a trance state as an action. While tranced, the Gallus has advantage on WIS and CHA saves and can't be charmed or frightened. The trance lasts 1 minute or until dismissed (no action required). Once per short rest.",
                "sacred fish blessing": "Once per long rest, the Gallus can bless a body of water (at least 5 ft cube). Creatures that drink from or bathe in the water gain advantage on one saving throw within 24 hours.",
                "dove summoning": "The Gallus can cast find familiar (as a ritual) once per day, appearing as a dove (familiar stats with fly 60 ft)."
            },
            "combat_tactics": "Non-combatant by choice. Uses trance to endure pain, blesses water, summons doves for scouting. Temple guards defend the Gallus.",
            "encounter_hooks": [
                "A Gallus priest seeks the party's help against temple desecrators.",
                "A Gallus offers a blessing or prophecy in exchange for a quest.",
                "Galli priests perform a ritual, and the party must protect them from attackers."
            ],
            "action_profile": {
                "legendary_actions": [],
                "lair_actions": [],
                "regional_effects": "Within 6 miles of a temple to Atargatis: sacred fish and doves are common; disadvantage on attacks against animals (they are protected by the goddess); water sources are blessed (advantage on saves against poison).",
                "recharge_abilities": {"ecstatic trance": "short rest", "sacred fish blessing": "long rest"}
            }
        },
        "desert_djinn_of_syria": {
            "id": "desert_djinn_of_syria",
            "name": "Genus Deserti",
            "name_en": "Desert Djinn (Jinni)",
            "type": "elemental",
            "category": "monstrous",
            "habitat": "Deserts, ruins, cursed oases of Syria and Mesopotamia.",
            "region_ids": ["syria", "mesopotamia_rome"],
            "pliny_description": "Syrian and Mesopotamian folklore: djinn (jinni) were spirits of fire and wind, worshipped or propitiated in pre-Islamic Arabia and Syria. Pliny (HN 5.19, 7.15) describes strange peoples and spirits in the East.",
            "mechanical_stats": {
                "challenge_rating": "8",
                "armor_class": "16 (natural armor + wind-blown form)",
                "hit_points": "120 (14d8 + 56)",
                "speed": "40 ft, fly 60 ft (hover)",
                "strength": 16,
                "dexterity": 18,
                "constitution": 17,
                "intelligence": 14,
                "wisdom": 15,
                "charisma": 17,
                "cr": "8"
            },
            "abilities": {
                "sand storm form": "The djinn can assume a sand storm form as an action. While in sand storm form, it has resistance to non-magical damage, and creatures that start their turn within 10 ft of it take 7 (2d6) slashing damage. The form lasts 1 minute or until dismissed (no action required). Once per short rest.",
                "winds of fate": "The djinn can cast gust of wind (save DC 15) once per short rest, no material components required.",
                "wish fragment": "Once per long rest, the djinn can grant a small boon (equivalent to the 1st-level spell comprehend languages, detect magic, or identify) to a creature that has offered it service or a gift."
            },
            "combat_tactics": "Uses sand storm form to resist damage, winds of fate to control battlefield, grants boons to worshippers.",
            "encounter_hooks": [
                "A djinn terrorizes a caravan, demanding tribute.",
                "A djinn offers a boon in exchange for a quest (rescue a prisoner, retrieve an artifact).",
                "A djinn is bound in an artifact, and the party must decide whether to free it."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The djinn makes a DC 14 CHA check to frighten one creature within 30 ft (DC 14 WIS save or frightened until end of djinn's next turn).",
                    "Costs 1 action: The djinn flies up to half its flying speed without provoking opportunity attacks.",
                    "Costs 2 actions: The djinn makes two scimitar attacks (+7, 1d6+4 slashing plus 1d6 thunder)."
                ],
                "lair_actions": [
                    "On initiative count 20, a sandstorm erupts in a 30 ft radius. Creatures must succeed on DC 15 CON save or be blinded until the end of their next turn.",
                    "On initiative count 20, wind pushes creatures in a 60 ft line (30 ft wide). Creatures must succeed on DC 15 STR save or be pushed 20 ft and knocked prone.",
                    "On initiative count 20, the djinn and allies within 120 ft gain +2 AC and advantage on DEX saves."
                ],
                "regional_effects": "Within 6 miles of a djinn's lair: sandstorms occur randomly (DC 12 DEX save or take 3 (1d6) slashing damage per round in the storm); disadvantage on Perception checks that rely on sight beyond 100 ft; advantage on CHA checks to bargain with spirits.",
                "recharge_abilities": {"sand storm form": "short rest", "winds of fate": "short rest", "wish fragment": "long rest"}
            }
        },
        "serpent_of_tiamat": {
            "id": "serpent_of_tiamat",
            "name": "Serpens Tiamat",
            "name_en": "Serpent of Tiamat (Chaos Serpent)",
            "type": "monstrosity",
            "category": "monstrous",
            "habitat": "Primordial waters, abyssal depths, cursed ruins.",
            "region_ids": ["syria", "mesopotamia_rome"],
            "pliny_description": "Babylonian mythology: Tiamat was the primordial sea goddess, personification of chaos. After her defeat by Marduk, her body was split to create heaven and earth. serpent/dragon monsters in Mesopotamian myth represent primordial chaos.",
            "mechanical_stats": {
                "challenge_rating": "13",
                "armor_class": "17 (thick chaotic scales)",
                "hit_points": "184 (19d10 + 76)",
                "speed": "40 ft, swim 40 ft",
                "strength": 22,
                "dexterity": 12,
                "constitution": 20,
                "intelligence": 16,
                "wisdom": 14,
                "charisma": 18,
                "cr": "13"
            },
            "abilities": {
                "chaotic breath": "Recharge 5-6. The serpent exhales chaotic energy in a 60 ft cone. Each creature must make a DC 19 DEX save, taking 44 (8d10) chaos damage on a failure (half as much on a success). Chaos damage ignores resistance to non-magical damage.",
                "legendary resistance": "The serpent has 3 legendary resistance points per day. When it fails a saving throw, it can use a reaction to spend 1 legendary resistance to succeed instead.",
                "shape reality": "Once per short rest, the serpent can cast warp wood, plant growth, or wall of stone (save DC 17), representing its power to reshape creation."
            },
            "combat_tactics": "Uses legendary resistance to ensure saves succeed, chaotic breath to rout groups, shape reality to control battlefield.",
            "encounter_hooks": [
                "A serpent of Tiamat is sealed in a cursed ruin, and its seal weakens.",
                "A cult seeks to free the serpent and plunge the world back into primordial chaos.",
                "The serpent guards a primordial artifact (Tablets of Destiny, first magical item)."
            ],
            "action_profile": {
                "legendary_actions": [
                    "Costs 1 action: The serpent makes a DC 16 CON save against being poisoned or diseased (if applicable).",
                    "Costs 1 action: The serpent moves up to half its speed (swimming or walking) without provoking opportunity attacks.",
                    "Costs 2 actions: The serpent makes two claw attacks (+11, 2d8+6 slashing)."
                ],
                "lair_actions": [
                    "On initiative count 20, primordial waters surge in a 40 ft radius. Creatures must succeed on DC 17 STR save or be pushed 20 ft and restrained until the end of their next turn.",
                    "On initiative count 20, reality warps in three 20 ft cubes. Creatures must succeed on DC 16 WIS save or be polymorphed into a harmless creature (use sheep shape) for 1 minute.",
                    "On initiative count 20, chaotic energy erupts. All creatures within 60 ft (including allies) must succeed on DC 16 CON save or take 10 (3d6) chaos damage."
                ],
                "regional_effects": "Within 6 miles of the serpent's lair: reality is unstable (wild magic effects on DC 13, DM's discretion); advantage on saves against being polymorphed or transformed; disadvantage on saves against chaos damage.",
                "recharge_abilities": {"chaotic breath": "5-6", "shape reality": "short rest"}
            }
        }
    }

def main():
    """Generate all regional creatures and add to natural_history.json."""
    creatures = {}
    creatures.update(create_gaulian_creatures())
    creatures.update(create_britannian_creatures())
    creatures.update(create_egyptian_creatures())
    creatures.update(create_greek_creatures())
    creatures.update(create_hispanic_creatures())
    creatures.update(create_asian_creatures())
    creatures.update(create_syrian_creatures())
    
    print(f"Generated {len(creatures)} regional creatures")
    for creature_id in creatures.keys():
        print(f"  - {creature_id}")
    
    # Load existing natural_history.json
    with open('data/world/natural_history.json') as f:
        nh = json.load(f)
    
    # Merge new creatures
    nh['creatures'].update(creatures)
    
    # Write back
    with open('data/world/natural_history.json', 'w') as f:
        json.dump(nh, f, indent=2)
    
    print(f"\nUpdated natural_history.json: {len(nh['creatures'])} total creatures")

if __name__ == '__main__':
    main()