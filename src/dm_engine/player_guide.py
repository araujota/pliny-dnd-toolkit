"""Read-only, player-facing choices derived from the same campaign rule data.

IDs and flags are for callers, not dialogue. Lore is deliberately distinct
from implemented effects; this is not a new authority or a character builder.
"""
from __future__ import annotations

import json
from dm_engine.actor_factory import ActorFactory, CLASS_SPELLS, ABILITIES
from dm_engine.ability_allocation import AbilityScoreAllocator, POINT_BUY_COSTS, STANDARD_ARRAY
from dm_engine.economy import COIN_RATES


CLASS_GLOSSES = {
    "miles":"Soldier", "rerum_investigator":"Natural philosopher", "pontifex":"Priest",
    "sagittarius":"Scout and archer", "custos":"Infiltrator", "artifex":"Craftsperson",
    "augeo":"Guardian of nature", "monachus":"Martial adept", "auctor":"Warrior",
    "auctor_bardus":"Poet and storyteller", "mercator":"Merchant", "colonus":"Settler",
    "alchemist":"Alchemist", "augur":"Interpreter of omens",
}
SPELL_GLOSSES = {
    "salus_vulnerantis":"Healing Touch", "ictus_invisibilia":"Invisible Darts",
    "scutum_aegis":"Protective Shield", "ignis_orbis":"Sphere of Fire",
    "contra_magiam":"Countermagic", "redditus_animae":"Recall the Spirit",
    "ambulare_ventis":"Wind Walking", "ritus_planetae":"Planetary Rite",
    "sympathetica_sanatio":"Sympathetic Healing", "antipathia_maledictum":"Curse of Antipathy",
    "tempestas_invocatio":"Summon the Storm", "divinare_venting":"Read the Winds",
    "humorum_restitutio":"Restore the Humors",
}
CATEGORIES = ("region","ancestry","class","subclass","ability","allocation","patron","spell",
              "item","magic_item","language","skill","background","alignment","humor","affinity")
PATRON_HOOKS = {
    "sol":"When astrology is enabled, fire damage gains one point during the Sun's planetary hour.",
    "mars":"When astrology is enabled, weapon damage gains one point during Mars's planetary hour.",
    "notus":"When astrology is enabled, air-aspected spell damage gains one point when the south wind is active.",
}
MYTHIC_PEOPLES = {"monopyres","sciapodes"}


def title(value):
    return str(value).replace("_", " ").title()


def joined(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else (names[0] if names else "")


def bonuses(values):
    return joined([f"{title(k)} {'+' if v>=0 else ''}{v}" for k,v in values.items()]) or "No automatic ability-score adjustment"


def coin_price(value):
    labels={"aureus":("aureus","aurei"),"denarius":("denarius","denarii"),
            "sestertius":("sestertius","sestertii"),"as":("as","asses")}
    parts=[]
    for key,rate in sorted(COIN_RATES.items(),key=lambda x:-x[1]):
        count,value=divmod(value,rate)
        if count:parts.append(f"{count} {labels[key][count!=1]}")
    return joined(parts) or "nothing"


def with_sentence(text):
    text=text.strip()
    return text if text.endswith((".", "!", "?")) else text+"."


class PlayerGuide:
    def __init__(self, world, language_roster=None, *, region_id=None, hybrids=True):
        self.world=world
        self.factory=ActorFactory(world.data_dir)
        self.allocator=AbilityScoreAllocator(world.data_dir/"rules/progression.json")
        self.guidance=json.loads((world.data_dir/"rules/player_guidance.json").read_text(encoding="utf-8"))
        self.language_roster=language_roster
        self.region_id=region_id
        self.hybrids=hybrids

    def _name(self,kind,id):
        d=self.world.lookup(kind,id)
        if kind=="language" and id in self.guidance["language_display"]:return self.guidance["language_display"][id]
        return d.get("display_name") or d.get("name_en") or d.get("name") or d.get("title") or title(id)

    def _row(self,id,name,lore,gameplay,*,available=True,**extra):
        return {"id":id,"name":name,"blurb":with_sentence(lore),"gameplay":with_sentence(gameplay),
                "available":available,**extra}

    def _local(self,pack,key,id):
        return id in pack.get(key,[])

    def choices(self,category,*,region_id=None,class_id=None,subclass_id=None,level=1,option_id=None,ancestry_id=None,compact=False,combat_only=False):
        if type(combat_only) is not bool or combat_only and category!="spell":
            raise ValueError("combat_only is a boolean spell filter")
        if type(compact) is not bool:
            raise ValueError("compact must be a boolean")
        """All options, with exact IDs and player-ready text. Local is a suggestion, not a lock."""
        if category not in CATEGORIES:
            raise ValueError("Unknown player choice category")
        if type(level) is not int or not 1<=level<=20:
            raise ValueError("Character level must be 1–20")
        region_id=region_id or self.region_id
        pack=self.world.region_bible(region_id) if region_id else {}
        if class_id is not None and class_id not in self.factory.generation["classes"]:
            raise ValueError("Unknown Pliny class")
        if subclass_id is not None:
            if class_id is None or subclass_id not in self.world.lookup("subclass",class_id):
                raise ValueError("Unknown subclass for chosen class")
            if level<self.factory.subclass_unlock(class_id,subclass_id):
                raise ValueError("Subclass not yet available at this level")
        if ancestry_id is not None and ancestry_id not in set(self.world.ids("people"))|set(self.world.ids("hybrid")):
            raise ValueError("Unknown ancestry")
        entries=[]
        add=entries.append
        if category=="region":
            for id in self.world.ids("region"):
                bible=self.world.region_bible(id)
                name=self._name("region",id)
                add(self._row(id,name,self.guidance["region"][id],bible["daily_life"],
                              current=id==region_id))
        elif category=="ancestry":
            hybrids=set(self.world.ids("hybrid"))
            for id in sorted(set(self.world.ids("people"))|hybrids):
                mythic=id in hybrids or id in MYTHIC_PEOPLES
                kind="hybrid" if id in hybrids else "people"
                languages=self.language_roster.languages_for_culture(id) if self.language_roster else []
                langtext=joined([f"{self._name('language',r['language_id'])} ({r['tier']})" for r in languages])
                mechanical=bonuses(self.allocator.get_racial_bonuses(id))+". "
                mechanical+=f"Starting languages: {langtext}." if langtext else "No starting language is automatically assigned for this choice; discuss language with the DM."
                mechanical+=" Other ancestry traits are roleplaying guidance unless explicitly supported by a game rule."
                add(self._row(id,self._name(kind,id),self.guidance["ancestry"][id],mechanical,
                              available=self.hybrids or id not in hybrids,
                              local=self._local(pack,"culture_ids",id) or self._local(pack,"hybrid_ids",id),
                              fictional=mythic,ability_bonuses=self.allocator.get_racial_bonuses(id),starting_languages=languages))
        elif category=="class":
            for id in self.world.ids("class"):
                cfg=self.factory.build_config(id)
                pri=joined([title(a) for a in cfg["ability_priority"][:2]])
                cast=cfg["casting"];slots=self.factory.slot_table(level,cast)
                text=f"Prioritize {pri}. Your first-level health is {cfg['hit_die']} plus your Constitution modifier. "
                text+=f"Automatic starting adjustments: {bonuses(self.allocator.get_class_bonuses(id))}. "
                text+=f"Your magic uses {title(cfg['spellcasting_ability'])}; " if cfg["spellcasting_ability"] else "No spellcasting in the base class; "
                text+=f"at level {level} you have "+(joined([f"{n} level-{i} spell slot{'s' if n!=1 else ''}" for i,(_,n) in slots.items()]) if slots else "no spell slots")+". "
                unlock=min(self.factory.subclass_unlock(id,s) for s in self.world.lookup("subclass",id))
                text+=f"Specialization begins at level {unlock}. Other listed class features may require DM adjudication."
                if id=="miles":text+=" Second Wind restores 1d10 plus your level hit points once per encounter."
                if id=="monachus":text+=" Without armor, Wisdom improves your defense and Dexterity powers unarmed strikes."
                if id=="auctor":text+=" Without armor, Constitution improves your defense."
                name=self._name("class",id);gloss=CLASS_GLOSSES[id]
                add(self._row(id,f"{name} ({gloss})" if name.casefold()!=gloss.casefold() else name,self.guidance["class"][id],text,
                              local=id in self.factory.generation["regions"].get(region_id,{}).get("class_pool",[]),
                              subclass_unlock=unlock,ability_bonuses=self.allocator.get_class_bonuses(id)))
        elif category=="subclass":
            for cid in [class_id] if class_id else self.world.ids("class"):
                for id,definition in sorted(self.world.lookup("subclass",cid).items()):
                    unlock=self.factory.subclass_unlock(cid,id)
                    cfg=self.factory.build_config(cid,id);base=self.factory.build_config(cid)
                    features=definition[f"level_{unlock}_features"]
                    text=f"{self._name('class',cid)} specialization, available at level {unlock}. Its named tradition begins with {joined(features)}. "
                    from dm_engine.class_systems import PATHS
                    techniques=[title(name) for name,r in PATHS.get(id,{}).items() if r["minimum_level"]<=max(level,unlock)]
                    if techniques:text+="Playable techniques include "+joined(techniques)+". "
                    if cfg["casting"]!=base["casting"] or cfg["spellcasting_ability"]!=base["spellcasting_ability"]:
                        slots=self.factory.slot_table(max(level,unlock),cfg["casting"])
                        text+=f"Magic uses {title(cfg['spellcasting_ability'])}; at level {max(level,unlock)} it grants "+(joined([f"{n} level-{i} slot{'s' if n!=1 else ''}" for i,(_,n) in slots.items()]) if slots else "no spell slots")+". "
                    if id=="champion":text+="Weapon attacks critically hit on 19–20, or 18–20 from level 15. "
                    elif id=="life_domain":text+="Healing spells gain 2 plus the spell's level in additional hit points. "
                    elif id=="battle_master":text+="Once per encounter, Sweeping Maneuver forces a Strength save within 5 feet, dealing 2d6 bludgeoning damage and knocking the target prone on failure. "
                    elif id=="path_of_the_open_hand":text+="Once per encounter, Open Hand Sweep forces a Dexterity save within 5 feet, dealing 1d6 bludgeoning damage and knocking the target prone on failure. "
                    elif id=="path_of_the_four_elements":text+="Once per encounter, Elemental Palm forces a Dexterity save within 15 feet for 2d6 thunder damage, half on success. "
                    text+="Other named features describe the tradition; do not assume those powers are automatically simulated."
                    add(self._row(id,definition["display_name"],self.guidance["subclass"][f"{cid}/{id}"],text,
                                  available=level>=unlock,class_id=cid,unlock_level=unlock))
        elif category=="patron":
            for id in self.world.ids("patron"):
                d=self.world.lookup("patron",id)
                # Older prose's promises are mythology, not automatically granted powers.
                lore=d["flavor"] if d.get("bargain") else d["flavor"].split(".")[0]
                if d.get("evidence_note"):lore=with_sentence(lore)+" "+d["evidence_note"]
                if d.get("bargain"):lore=with_sentence(lore)+" The game's pact asks you to "+d["bargain"][0].lower()+d["bargain"][1:]
                spellnames=[SPELL_GLOSSES.get(sid) or self._name("spell",sid) for sid in d["spells"]]
                text=PATRON_HOOKS.get(id,"A narrative pact, with no automatic combat bonus currently applied.")
                text+=" Associated magic includes "+joined(spellnames)+". These are themes, not automatically learned spells or level benefits."
                add(self._row(id,d["display_name"],lore,text,local=self._local(pack,"patron_ids",id)))
        elif category=="spell":
            cfg=self.factory.build_config(class_id,subclass_id) if class_id else None
            from dm_engine.player_spells import options
            eligible=options(self.factory,class_id,subclass_id,level)["eligible"] if cfg else None
            for id in self.world.ids("spell"):
                d=self.world.lookup("spell",id)
                lvl=d["level"]; action=self.factory.spell_actions([id],"wisdom").get(id)
                available=eligible is None or id in eligible
                if combat_only and (not available or not action):
                    continue
                name=d["display_name"]
                if id in SPELL_GLOSSES:name+=f" ({SPELL_GLOSSES[id]})"
                if d.get("combat"):
                    effect=d["effect"]+f" Range: {action['range_ft']} feet."
                    if action["resolution"]=="reaction":
                        effect+=" Declare as defense on the incoming action."
                elif action:
                    resolution=action["resolution"];dice=action["damage_dice"];reach=action["range_ft"]
                    if resolution=="healing":
                        effect=f"Restores {dice} plus the caster's magic ability modifier hit points to one {'beast' if action.get('target_filter')=='beast' else 'ally'}."
                    elif resolution=="temporary_hp":
                        effect=(f"Grants one ally {dice} temporary hit points that absorb damage rather than heal wounds. "
                                f"The protection lasts up to {action['duration_rounds']} combat rounds and ends when the encounter ends. "
                                "Temporary hit points do not stack; a new roll replaces the existing buffer only if it is larger.")
                    elif resolution=="automatic_damage":effect=f"Creates {action['missiles']} darts for {dice} {action['damage_type']} damage each, all directed at one foe without an attack roll."
                    else:effect=f"Deals {dice} {action['damage_type']} damage to one foe on a failed {title(action['save_ability'])} save"+(", half on success." if action["half_on_save"] else ".")
                    effect+=f" Range: {reach} feet. The encounter rules resolve this directly."
                else:
                    effect={"ritus_planetae":"Invoke the planetary intelligence associated with the current hour for a symbolic blessing lasting one hour."}.get(id) or d.get("effect") or {"scutum_aegis":"The intended ward grants +5 defense and shields against Invisible Darts.",
                        "contra_magiam":"The intended reaction interrupts a spell within range.",
                        "redditus_animae":"The intended rare rite restores life with costly diamonds."}.get(id)
                    if not effect:raise ValueError(f"Missing player effect for {id}")
                    effect=with_sentence(effect)+" Casting time: "+d["casting_time"]+"; range: "+d["range"]+"; duration: "+d["duration"]+"."
                    if d.get("regional"):
                        effect += " The scene is adjudicated by the DM. Regional casting tracks costs and duration."
                        if d["regional"]["material"]:
                            effect += " Requires "+d["regional"]["material"]+"."
                    else:
                        effect += " This effect is adjudicated by the DM, not resolved automatically in combat."
                if d.get("material_component"):
                    effect+=" The authored rite calls for "+with_sentence(d["material_component"])+ " Discuss materials with the DM."
                leveltext="Cantrip (no spell slot)" if lvl==0 else f"Level-{lvl} spell (uses a spell slot)"
                if not available:leveltext+="; unavailable to your current class and level"
                add(self._row(id,name,self.guidance["spell"][id],leveltext+". "+effect,available=available,
                              spell_level=lvl,automatic_combat=bool(action),local=self._local(pack,"spell_ids",id),
                              suggested=bool(available and class_id and (d.get("combat") or id in CLASS_SPELLS.get(class_id,[])))))
        elif category=="item":
            reg=self.factory.generation["regions"].get(region_id,{})
            for id in self.world.ids("item"):
                d=self.world.lookup("item",id);cat=d["category"];props=d.get("properties",[])
                lore=self.guidance["item"].get(id) or d.get("flavor") or d.get("description")
                if not lore:raise ValueError(f"Missing item description: {id}")
                text=[]
                if "damage_dice" in d:
                    action=self.factory.weapon_actions([id],dict.fromkeys(ABILITIES,10),1,None,2).get(id)
                    # The exact action chooses the better eligible ability for finesse weapons.
                    reach=action["range_ft"] if action else 5
                    ability="Dexterity" if cat.endswith("_ranged") and "thrown" not in props else "Strength or Dexterity" if "finesse" in props else "Strength"
                    text.append(f"Deals {d['damage_dice']} {d['damage_type']} damage plus {ability} modifier; current encounter range {reach} feet.")
                    if "ammunition" in props:text.append("Needs ammunition; newly equipped starting ranged weapons normally receive 20 shots.")
                    if action and action.get("consumes_weapon"):text.append("Throwing consumes the equipped weapon.")
                    if "two-handed" in props:text.append("Designed for two hands.")
                elif cat in {"light_armor","medium_armor","heavy_armor"}:
                    base=d["ac_bonus"];mod=" plus Dexterity modifier" if cat=="light_armor" else " plus Dexterity modifier (maximum +2)" if cat=="medium_armor" else ""
                    text.append(f"{title(cat)}: armor class {base}{mod}.")
                    if d.get("strength_requirement"):text.append(f"Authored Strength recommendation: {d['strength_requirement']}.")
                    if d.get("disadvantage_stealth"):text.append("Heavy and noisy; agree on Stealth adjudication with the DM.")
                elif d.get("base_id")=="shield":text.append(f"Adds {d['ac_bonus']} to armor class when equipped.")
                elif d.get("craft_only"):
                    text.append("Craft at a workshop. Costs one action and consumes the preparation.")
                elif "healing_dice" in d:text.append(f"Restore {d['healing_dice']} hit points outside combat by drinking one draught.")
                elif cat=="trade_good":text.append("Trade or provision, not a combat weapon.")
                else:text.append("Supplies, materials or loot; use according to the scene.")
                if d.get("exclusive_creature_id"):text.append("A creature-specific trophy, not ordinary starting equipment.")
                if class_id:
                    cfg=self.factory.build_config(class_id,subclass_id);style=cfg["weapon_style"];training=cfg["armor_training"]
                    recommended=(cat in {"simple_melee","simple_ranged","martial_melee","martial_ranged"} and (
                        style=="martial" or style=="simple" and cat.startswith("simple_") or style=="ranged" and cat.endswith("_ranged") or style=="finesse" and "finesse" in props)
                        or cat=="light_armor" and training!="none" or cat=="medium_armor" and training in {"medium","heavy"}
                        or cat=="heavy_armor" and training=="heavy" or d.get("base_id")=="shield" and cfg["shield_training"])
                else:recommended=False
                text.append(f"Typical game value: {coin_price(d['value_cp'])}; the actual shop price may differ.")
                add(self._row(id,self._name("item",id),lore," ".join(text),available=not bool(d.get("exclusive_creature_id") or d.get("craft_only")),
                              local=(bool(region_id) and d.get("workshop")==region_id) or id in reg.get("weapons",[]) or id in reg.get("armor",[]) or id==reg.get("shield") or self._local(pack,"trade_good_ids",id),
                              starter_candidate=not bool(d.get("exclusive_creature_id") or d.get("craft_only")),suggested=bool(recommended and (not region_id or d.get("workshop")==region_id))))
        elif category=="magic_item":
            for id in self.world.ids("magic_item"):
                d=self.world.lookup("magic_item",id)
                text=f"{title(d['rarity'])} magical treasure. Intended effect: {with_sentence(d['effect'])} "
                text+=("Requires attunement in the authored rules. " if d["attunement"] else "")
                if d.get("power"):
                    from dm_engine.workshops import alternative
                    text+=alternative(d,id)["description"]+" "
                    text+=f"Equip in the {d['slot']} slot for {d['charges']} charges. The encounter tracks each use."
                else:
                    from dm_engine.treasure_magic import description
                    if description(id):
                        text+="Combat rules. "+description(id)+" "
                    text+="The DM adjudicates its powers unless a supported rule explicitly applies them; not automatically granted at character creation."
                add(self._row(id,d["display_name"],self.guidance.get("magic_item",{}).get(id) or d["description"],text,available=False,local=bool(region_id and d.get("workshop")==region_id) or self._local(pack,"magic_item_ids",id)))
        elif category=="language":
            for id in self.world.ids("language"):
                d=self.world.lookup("language",id)
                starting=self.language_roster.languages_for_culture(ancestry_id) if ancestry_id and self.language_roster else []
                assigned=next((x["tier"] for x in starting if x["language_id"]==id),None)
                lore=self.guidance["language"].get(id) or d.get("flavor") or d["historical_context"]
                script=self.guidance["language_script"].get(id,d["script"])
                text=f"Writing and speech: {script}. Learning difficulty: {d['difficulty']}. "
                text+=f"Your chosen ancestry starts {assigned} in this language." if assigned else "Languages can be assigned by ancestry or learned through play; no free fluency is implied."
                add(self._row(id,self._name("language",id),lore,text,local=region_id in d["regions"],starting_tier=assigned))
        elif category=="allocation":
            def allocation_sample(method):
                # Standard array also costs exactly 27 in point buy.
                return {"ability_scores":{"method":method,"base_scores":dict(zip(
                    ("strength","dexterity","constitution","intelligence","wisdom","charisma"),STANDARD_ARRAY))}}
            add(self._row("standard_array","Standard array","Assign six fixed scores, 15, 14, 13, 12, 10 and 8, to your six abilities in any order.",
                          "Fast and balanced. The chosen ancestry and class adjustments are added afterward.",scores=STANDARD_ARRAY,build_example=allocation_sample("standard_array")))
            add(self._row("point_buy","Point buy","Customize six scores from 8 to 15, spending exactly 27 points.",
                          "Scores of 8–13 cost 0–5 points; 14 costs 7 and 15 costs 9. The chosen ancestry and class adjustments are added afterward.",costs=POINT_BUY_COSTS,budget=27,build_example=allocation_sample("point_buy")))
        else:
            advice={"ability":"Higher scores usually improve the corresponding rolls; the ability modifier is (score minus 10) divided by 2, rounded down.",
                    "skill":"A selected skill adds proficiency on its matching ability checks. The player and DM agree which specialties fit the character.",
                    "background":"A suggested backstory, not a fixed class or automatic feature. Invent your own if you wish.",
                    "alignment":"An optional roleplaying description, not required and not a restriction on player choices.",
                    "humor":"An optional ancient humoral roleplaying motif; not an automatic combat bonus.",
                    "affinity":"An optional personal elemental motif. Actual magical modifiers depend on the spell and region, not a promised personal bonus."}
            for id,lore in self.guidance[category].items():
                add(self._row(id,title(id),lore,advice[category]))
        if option_id is not None:
            entries=[e for e in entries if e["id"]==option_id]
            if not entries:raise ValueError("Unknown option for this category or class")
        entries.sort(key=lambda e:(not e["available"],not e.get("suggested",False),not e.get("local",False),e["name"].casefold()))
        if compact:
            entries = [{k: row[k] for k in ("id", "name", "available", "local", "suggested") if k in row}
                       for row in entries]
        return {"category":category,"region":self._name("region",region_id) if region_id else None,
                "level":level,"options":entries}
