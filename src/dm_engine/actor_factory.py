"""Data-driven player-equivalent named actors and bounded creature variants.

The campaign director stores the resulting CharacterState, including chosen
build and frozen actions. Generation is seeded by a stable caller key;
reloading a campaign never rerolls an existing person.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import blake2b
from pathlib import Path
from typing import Any
import json
import re

from dm_engine.rng import RNGService
from dm_engine.ability_allocation import AbilityScoreAllocator
from dm_engine.state import AbilityScores, CharacterState
from dm_engine.world_catalog import WorldCatalog

ABILITIES = ("strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma")
STANDARD_ARRAY = (15, 14, 13, 12, 10, 8)
# 5e-style slot progression; restricted to the spell roster actually present.
FULL_SLOTS = [
    [2], [3], [4,2], [4,3], [4,3,2], [4,3,3], [4,3,3,1], [4,3,3,2],
    [4,3,3,3,1], [4,3,3,3,2], [4,3,3,3,2,1], [4,3,3,3,2,1],
    [4,3,3,3,2,1,1], [4,3,3,3,2,1,1], [4,3,3,3,2,1,1,1],
    [4,3,3,3,2,1,1,1], [4,3,3,3,2,1,1,1,1], [4,3,3,3,3,1,1,1,1],
    [4,3,3,3,3,2,1,1,1], [4,3,3,3,3,2,2,1,1],
]
MARTIAL = {"martial_melee", "martial_ranged"}
SIMPLE = {"simple_melee", "simple_ranged"}
CLASS_SPELLS = {
    "rerum_investigator": ["ictus_invisibilia","scutum_aegis","lux_solis","frigus_salamandrae","ignis_orbis","lapis_ignis","contra_magiam"],
    "pontifex": ["salus_vulnerantis","lux_solis","humorum_restitutio","redditus_animae"],
    "sagittarius": ["cura_iumenti","signum_aquae","vestigia_secreta"],
    "artifex": ["ictus_invisibilia","lapis_magnetis","saxum_audit","scutum_aegis","lux_solis"],
    "augeo": ["cura_iumenti","salus_vulnerantis","vinculum_quercus","signum_tempestatis","frigus_salamandrae"],
    "auctor_bardus": ["salus_vulnerantis","cantus_leucrocottae","memoria_laminae","lux_solis"],
    "alchemist": ["lux_solis","salus_vulnerantis","frigus_salamandrae","amiculum_ambra","lapis_ignis"],
    "augur": ["divinare_venting","somnium_votivum","lux_solis","signum_tempestatis","salus_vulnerantis"],
}


def stable_id(prefix: str, *parts: str) -> str:
    payload = json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode()
    return f"{prefix}_{blake2b(payload, digest_size=12).hexdigest()}"


def modifier(score: int) -> int:
    return (score - 10) // 2


def proficiency(level: int) -> int:
    return 2 + (level - 1) // 4


class ActorFactory:
    def __init__(self, data_dir: Path | str | None = None):
        self.world = WorldCatalog(data_dir)
        self.data = self.world.data_dir
        self.generation = json.loads((self.data / "rules/npc_generation.json").read_text())
        self.progression = json.loads((self.data / "rules/progression.json").read_text())
        self.mastery = json.loads((self.data/"rules/mastery.json").read_text())
        self.player_spell_policy = json.loads((self.data / "rules/player_spell_policy.json").read_text())
        self.languages = json.loads((self.data / "rules/languages.json").read_text())["languages"]

    def slot_table(self, level: int, casting: str) -> dict[int, tuple[int, int]]:
        tier = level if casting == "full" else level // 2 if casting == "half" else level // 3 if casting=="third" else 0
        return {i: (n, n) for i, n in enumerate(FULL_SLOTS[tier - 1], 1)} if tier else {}

    def region_races(self, region_id: str, hybrids: bool = True) -> list[str]:
        pack = self.world.region_bible(region_id)
        # The source's imagined monstrous races are not human peoples. A
        # documented culture may still be selected freely by the narrator.
        cultures = [x for x in pack["culture_ids"] if x not in {"monopyres","sciapodes"}]
        return sorted(set(cultures + (pack["hybrid_ids"] if hybrids else [])))

    def _class_features(self, class_id: str, subclass_id: str | None, level: int) -> list[str]:
        result = []
        for key, value in self.progression["class_features"].get(class_id, {}).items():
            if key.startswith("level_") and int(key.split("_")[1]) <= level:
                result += [str(x) for x in value.get("features", [])]
        if subclass_id:
            sub = self.world.lookup("subclass", class_id)[subclass_id]
            for key, value in sub.items():
                match = re.fullmatch(r"level_(\d+)_features", key)
                if match and int(match[1]) <= level:
                    result.extend(str(x) for x in value if isinstance(value, list))
        return list(dict.fromkeys(result))

    def subclass_unlock(self,class_id,subclass_id):
        return min(int(k.split("_")[1]) for k in self.world.lookup("subclass",class_id)[subclass_id] if re.fullmatch(r"level_\d+_features",k))

    def build_config(self,class_id,subclass_id=None):
        cfg=deepcopy(self.generation["classes"][class_id])
        if subclass_id:
            override=deepcopy(self.generation["subclass_builds"][class_id][subclass_id])
            priority=override.pop("priority",[])
            cfg["ability_priority"]=list(dict.fromkeys(priority+cfg["ability_priority"]))
            cfg.update(override)
        return cfg

    def class_actions(self,class_id,subclass_id,level):
        actions={}
        if class_id=="miles":
            actions["second_wind"]={"name":"Second wind","source":"class","resolution":"healing","range_ft":0,"target_count":1,"damage_dice":"1d10","healing_bonus":level,"uses_per_encounter":1}
        if subclass_id=="battle_master":
            actions["sweeping_maneuver"]={"name":"Sweeping maneuver","source":"class","resolution":"saving_throw","save_ability":"strength","ability_dc":"strength","damage_dice":"2d6","damage_type":"bludgeoning","range_ft":5,"target_count":1,"condition_on_failure":"prone","condition_rounds":1,"uses_per_encounter":1,"half_on_save":False}
        if subclass_id=="path_of_the_open_hand":
            actions["open_hand_sweep"]={"name":"Open hand sweep","source":"class","resolution":"saving_throw","save_ability":"dexterity","ability_dc":"wisdom","damage_dice":"1d6","damage_type":"bludgeoning","range_ft":5,"target_count":1,"condition_on_failure":"prone","condition_rounds":1,"uses_per_encounter":1,"half_on_save":False}
        if subclass_id=="path_of_the_four_elements":
            actions["elemental_palm"]={"name":"Elemental palm","source":"class","resolution":"saving_throw","save_ability":"dexterity","ability_dc":"wisdom","damage_dice":"2d6","damage_type":"thunder","range_ft":15,"target_count":1,"uses_per_encounter":1,"half_on_save":True}
        return actions

    def _select_equipment(self, region_id: str, class_id: str, level: int, scores: dict, rng, config=None):
        config = config or self.generation["classes"][class_id]
        regional = self.generation["regions"][region_id]
        style = config["weapon_style"]
        # Use imports only where local crafts cannot meet training needs.
        pool = regional["weapons"]
        valid = []
        for item_id in pool:
            item = self.world.lookup("item", item_id)
            kind = item["category"]
            props = item.get("properties", [])
            if (style == "martial" and kind in SIMPLE | MARTIAL or
                style == "simple" and kind in SIMPLE or
                style == "ranged" and kind in {"simple_ranged","martial_ranged"} or
                style == "finesse" and "finesse" in props):
                valid.append(item_id)
        if not valid and style!="unarmed":
            valid=[{"finesse":"pugio","simple":"hasta","martial":"hasta","ranged":"arcus_simplex"}[style]]
        weapon = rng.choice(valid) if valid and style != "unarmed" else None
        equipment = [weapon] if weapon else []
        ac = 10 + modifier(scores["dexterity"])
        training = config["armor_training"]
        if class_id == "monachus":
            ac += modifier(scores["wisdom"])
        elif class_id == "auctor":
            ac += modifier(scores["constitution"])
        if training != "none":
            allowed = {"light_armor"}
            if training in {"medium","heavy"}:
                allowed.add("medium_armor")
            if training == "heavy":
                allowed.add("heavy_armor")
            choices = []
            for item_id in regional["armor"]:
                item = self.world.lookup("item", item_id)
                kind = item["category"]
                if kind not in allowed or scores["strength"] < item.get("strength_requirement", 0):
                    continue
                if level < 3 and kind != "light_armor":
                    continue
                bonus = item["ac_bonus"]
                if kind == "light_armor":
                    bonus += modifier(scores["dexterity"])
                elif kind == "medium_armor":
                    bonus += min(2, modifier(scores["dexterity"]))
                choices.append((bonus,item_id))
            if choices:
                candidate_ac, armor = max(choices)
                if candidate_ac > ac:
                    equipment.append(armor); ac = candidate_ac
        two_handed = weapon and ("two-handed" in self.world.lookup("item",weapon).get("properties",[]) or
                               self.world.lookup("item",weapon)["category"].endswith("_ranged"))
        if config["shield_training"] and not two_handed and level >= 3:
            shield = regional["shield"]
            equipment.append(shield); ac += self.world.lookup("item",shield)["ac_bonus"]
        return equipment, ac

    def weapon_actions(self, equipment: list[str], scores: dict, level: int, class_id: str | None, pb: int) -> dict:
        actions = {}
        for item_id in equipment:
            try:
                item = self.world.lookup("item",item_id)
            except KeyError:
                continue
            if item.get("category") not in SIMPLE | MARTIAL:
                continue
            ranged = item["category"].endswith("_ranged")
            props = item.get("properties",[])
            ability = ("dexterity" if ranged and "thrown" not in props else
                       "dexterity" if "finesse" in props and scores["dexterity"] >= scores["strength"] else "strength")
            reach = int(re.match(r"\d+", str(item.get("range","5"))).group()) if ranged else 5
            actions[item_id] = {"name":item.get("display_name",item_id),"resolution":"single_attack_roll",
                "attack_ability":ability,"damage_ability":ability,"proficiency_bonus":pb,
                "damage_dice":item["damage_dice"],"damage_type":item["damage_type"],"range_ft":reach,"target_count":1,
                "requires_equipped":item_id,"source":"weapon"}
            if ranged and "ammunition" in props:
                actions[item_id]["ammo_item_id"]="sling_stone_unit" if item.get("base_id")=="sling" or item_id=="sling" else "arrow_bundle_unit"
            if ranged and "thrown" in props:
                actions[item_id]["consumes_weapon"]=True
        # Every character retains a fallback when ammunition or a thrown
        # weapon is exhausted. No new inventory is created.
        die = "1d4" if class_id!="monachus" or level<5 else "1d6" if level<11 else "1d8" if level<17 else "1d10"
        actions["unarmed"]={"name":"Unarmed strike","resolution":"single_attack_roll","attack_ability":"dexterity" if class_id=="monachus" else "strength","damage_ability":"dexterity" if class_id=="monachus" else "strength","proficiency_bonus":pb,"damage_dice":die,"damage_type":"bludgeoning","range_ft":5,"target_count":1,"source":"weapon"}
        return actions

    def spell_actions(self, ids: list[str], casting_ability: str | None, level: int = 1) -> dict:
        actions={}
        if not casting_ability:
            return actions
        for spell_id in ids:
            spell=self.world.lookup("spell",spell_id)
            if "combat" in spell:
                action = dict(spell["combat"], name=spell["display_name"], source="spell",
                              slot_level=spell["level"], casting_ability=casting_ability)
                if not spell["level"] and action["resolution"] == "saving_throw":
                    dice = 1 + sum(level >= gate for gate in (5, 11, 17))
                    action["damage_dice"] = f"{dice}d8"
                actions[spell_id] = action
                continue
            # Older rules expose only typed instantaneous actions and buffers.
            if spell.get("duration")!="instantaneous" and not spell.get("temporary_hp_dice"):
                continue
            reach=5 if spell.get("range")=="touch" else None
            match=re.match(r"\d+",str(spell.get("range","")))
            if match: reach=int(match.group())
            if reach is None: continue
            common={"name":spell.get("display_name",spell_id),"source":"spell","slot_level":spell["level"],"range_ft":reach,"target_count":1,"casting_ability":casting_ability}
            if spell.get("healing_dice"):
                actions[spell_id]={**common,"resolution":"healing","damage_dice":re.match(r"\d+d\d+",spell["healing_dice"]).group()}
                if spell_id=="cura_iumenti": actions[spell_id]["target_filter"]="beast"
            elif spell.get("temporary_hp_dice"):
                actions[spell_id]={**common,"resolution":"temporary_hp","damage_dice":spell["temporary_hp_dice"],"duration_rounds":10}
            elif spell.get("damage_dice") and spell.get("saving_throw"):
                actions[spell_id]={**common,"resolution":"saving_throw","damage_dice":spell["damage_dice"],"damage_type":spell["damage_type"],"save_ability":spell["saving_throw"],"half_on_save":spell.get("half_on_save",False)}
            elif spell.get("missiles"):
                # Each missile rolls damage separately, one target in this MVP.
                actions[spell_id]={**common,"resolution":"automatic_damage","damage_dice":spell["damage_dice"].replace(" ",""),"missiles":spell["missiles"],"damage_type":spell["damage_type"]}
        return actions

    def generate_named(self, campaign_id: str, region_id: str, key: str, *, seed: int,
                       level: int, race_id: str | None = None, class_id: str | None = None,
                       subclass_id: str | None = None, name: str | None = None,
                       allow_hybrids: bool = True, facts=None) -> CharacterState:
        self.world.lookup("region",region_id)
        if not isinstance(key,str) or not key.strip() or type(level) is not int or not 1<=level<=20:
            raise ValueError("Stable key and level 1–20 required")
        config=self.generation["regions"][region_id]
        rand=RNGService(seed).get_stream(f"named:{region_id}:{key}")
        races=self.region_races(region_id,allow_hybrids)
        if race_id is None: race_id=rand.choice(races)
        if race_id not in races: raise ValueError("Ancestry is not in the region's enabled roster")
        if class_id is None: class_id=rand.choice(config["class_pool"])
        if class_id not in self.generation["classes"]: raise ValueError("Unknown class")
        subdefs=self.world.lookup("subclass",class_id)
        eligible=[sub for sub in sorted(subdefs) if level>=self.subclass_unlock(class_id,sub)]
        if subclass_id is not None and subclass_id not in eligible:
            raise ValueError("Subclass does not belong to class or is not yet unlocked")
        if eligible and subclass_id is None: subclass_id=rand.choice(eligible)
        class_cfg=self.build_config(class_id,subclass_id)
        priority=class_cfg["ability_priority"]
        base_scores=dict(zip(priority,STANDARD_ARRAY))
        scores=AbilityScoreAllocator(self.data/"rules/progression.json").calculate_final_scores(base_scores,race_id,class_id)
        scores={a:min(20,n) for a,n in scores.items()}
        traits=self.progression["racial_traits"].get(race_id,{})
        asi=[]
        for threshold in (4,8,12,16,19):
            if level>=threshold:
                for _ in range(2):
                    a=next((x for x in priority if scores[x]<20),None)
                    if a:
                        scores[a]+=1
                        asi.append({"level":threshold,"ability":a,"increase":1})
        if facts:
            from dm_engine.named_build import outfit
            equipment,ac=outfit(self,region_id,class_id,level,scores,rand,class_cfg,facts)
        else:
            equipment,ac=self._select_equipment(region_id,class_id,level,scores,rand,class_cfg)
        hp=max(1,class_cfg["hit_die"]+modifier(scores["constitution"])) + (level-1)*max(1,class_cfg["hit_die"]//2+1+modifier(scores["constitution"]))
        slots=self.slot_table(level,class_cfg["casting"])
        pack=self.world.region_bible(region_id)
        known=[]
        if class_cfg["casting"]!="none":
            for spell_id in dict.fromkeys(class_cfg.get("spells",[]) + CLASS_SPELLS.get(class_id,[]) + pack.get("spell_ids",[])):
                spell=self.world.lookup("spell",spell_id)
                if spell["level"]==0 or spell["level"] in slots: known.append(spell_id)
            # Generated casters retain the existing regional repertoire.
            # Add one legal at-will attack and a signature at the highest available rank.
            from dm_engine.player_spells import options
            eligible = options(self, class_id, subclass_id, level)["eligible"]
            by_tier = {}
            for sid in eligible:
                rite = self.world.lookup("spell", sid)
                if rite.get("combat", {}).get("resolution") == "saving_throw":
                    by_tier.setdefault(rite["level"], sid)
            for tier in sorted({0, max(by_tier, default=0)}):
                if tier in by_tier and by_tier[tier] not in known:
                    known.append(by_tier[tier])
        if facts:
            from dm_engine.player_spells import assess
            chosen=facts.get("spells")
            known=assess(self,class_id,subclass_id,level,known if chosen is None else chosen,
                         strict=chosen is not None)["known"]
        pb=proficiency(level)
        actions=self.weapon_actions(equipment,scores,level,class_id,pb)
        actions.update(self.spell_actions(known,class_cfg["spellcasting_ability"],level))
        actions.update(self.class_actions(class_id,subclass_id,level))
        # Choose a historically inspired name + stable fictional epithet rather
        # than identify the NPC with a known ancient historical figure.
        if name is not None and (not isinstance(name,str) or not name.strip()):
            raise ValueError("Name must be nonempty")
        char_name=name or f"{rand.choice(config['name_pool'])} of {self.world.lookup('region',region_id).get('name_en',region_id)} ({stable_id('n',key)[-4:]})"
        lang=[k for k,v in self.languages.items() if race_id in v.get("cultures",[])]
        if not lang:
            lang=[k for k,v in self.languages.items() if region_id in v.get("regions",[])][:1]
        feature_list=list(traits.get("traits",[]))+self._class_features(class_id,subclass_id,level)
        features=[f"{x}" for x in feature_list]
        inventory=[{"item_id":x,"quantity":1} for x in equipment]
        for action in actions.values():
            if action.get("ammo_item_id"):
                inventory.append({"item_id":action["ammo_item_id"],"quantity":20})
        if not facts and any(a.get("consumes_weapon") for a in actions.values()):
            equipment.append("pugio");inventory.append({"item_id":"pugio","quantity":1})
            actions.update(self.weapon_actions(["pugio"],scores,level,class_id,pb))
        return CharacterState(id=stable_id("npc",campaign_id,key),campaign_id=campaign_id,character_type="npc",
            name=char_name,ability_scores=AbilityScores(**scores),level=level,race_id=race_id,
            class_id=class_id,subclass_id=subclass_id,region_id=region_id,equipment=equipment,
            hp_current=hp,hp_max=hp,ac=ac,speed=30,proficiency_bonus=pb,
            hit_dice_current=level,hit_dice_max=level,hit_dice_size=class_cfg["hit_die"],
            spell_slots=slots,known_spells=known,languages=lang,features=features,actions=actions,
            attacks_per_turn=1+sum(level>=threshold for threshold in class_cfg["extra_attack"]),
            inventory=inventory,
            profile={"kind":"named","generation_key":key,"archetype":class_id,
                     "loot_tier": "0-4" if level<=4 else "5-10" if level<=10 else "11-16" if level<=16 else "17-20",
                     "estimated_xp":40*level+15*level*level,
                     "regional_patron_ids":pack.get("patron_ids",[]),
                     "base_scores":base_scores,"ability_priority":priority,"ability_increases":asi,
                     "experience_points":self.progression["xp_thresholds"][f"level_{level}"],
                     "possible_faction_ids":pack.get("faction_ids",[]),
                     "critical_threshold":18 if subclass_id=="champion" and level>=15 else 19 if subclass_id=="champion" else 20,
                     "healing_bonus":2 if subclass_id=="life_domain" else 0,
                     "features_status":"Listed class/subclass features are narrative unless an action or trait is explicitly typed."})

    def creature(self,campaign_id:str,region_id:str,creature_id:str,key:str,*,rank:str="typical",allow_nonhostile:bool=False) -> CharacterState:
        self.world.lookup("region",region_id)
        candidates={e["creature_id"]:e["definition"] for e in self.world.region_creatures(region_id,include_speculative=allow_nonhostile)}
        if creature_id not in candidates: raise ValueError("Creature is unavailable in the region")
        c=candidates[creature_id];profile=c["encounter_profile"]
        if not profile["default_hostile_candidate"] and not allow_nonhostile:
            raise ValueError("Sacred, peaceful or speculative creature requires explicit selection")
        if rank not in profile["variants"]: raise ValueError("Unknown creature rank")
        variant=profile["variants"][rank]
        actions=deepcopy(c["actions"])
        for action in actions.values():
            if action["resolution"]=="single_attack_roll":
                action["proficiency_bonus"]=variant["proficiency_bonus"]
                action["source"]="creature"
            elif action["resolution"]=="saving_throw":
                action["save_dc"]+= {"lesser":-1,"typical":0,"greater":1}[rank]
                action["source"]="creature"
        return CharacterState(id=stable_id("beast",campaign_id,key),campaign_id=campaign_id,character_type="npc",
            name=c["name_en"],region_id=region_id,level=variant["encounter_level"],ability_scores=AbilityScores(**variant["ability_scores"]),
            proficiency_bonus=variant["proficiency_bonus"],hp_current=variant["hp"],hp_max=variant["hp"],
            ac=variant["ac"],speed=variant["speed"],actions=actions,
            resistances=profile["defenses"]["resistances"], vulnerabilities=profile["defenses"]["vulnerabilities"],
            immunities=profile["defenses"]["immunities"],
            attacks_per_turn=profile.get("combat_traits",{}).get("attacks",1),
            profile={"combat_traits":deepcopy(profile.get("combat_traits",{})),"kind":"creature","creature_id":creature_id,"creature_type":c["type"],"rank":rank,"challenge_rating":variant["challenge_rating"],
                     "xp":variant["xp"],"loot_tier":variant["loot_tier"],"drop_chance_multiplier":variant["drop_chance_multiplier"],"loot":deepcopy(profile["loot"]),
                     "strength_rationale":profile["strength_rationale"],"recommended_party_level_range":profile["recommended_party_level_range"],
                     "encounter_level_range":profile["encounter_level_range"],"movement_modes":variant["movement_modes"],
                     "rebirth_fraction":profile["defenses"].get("rebirth_fraction"),
                     "narrator_only_abilities":profile["narrator_only_abilities"],"narrator_tactics":profile["narrator_tactics"]})

    def player(self,campaign_id:str,record:dict,region_id:str) -> CharacterState:
        """Project the actual roster sheet into the same combat actor contract.

        Keep prior current HP/slots from the saved combat state; no new gear or
        spells are invented for an existing player. A legacy sheet without an
        explicit HP maximum gets its class hit-die calculation once.
        """
        cid=record["character_id"]
        raw_class=record.get("character_class","miles").lower()
        class_id=raw_class if raw_class in self.generation["classes"] else next(
            (cid for cid in self.generation["classes"] if self.world.lookup("class",cid).get("base_id")==raw_class), None)
        if class_id is None:raise ValueError(f"No mechanical class adapter for {raw_class}")
        level=int(record.get("character_level",1))
        if not 1<=level<=20: raise ValueError("Player level must be 1–20")
        subclass_id=record.get("character_subclass")
        if subclass_id and (subclass_id not in self.world.lookup("subclass",class_id) or level<self.subclass_unlock(class_id,subclass_id)):
            raise ValueError("Invalid player subclass or unlock level")
        cfg=self.build_config(class_id,subclass_id)
        scores={a:int(record.get("ability_scores",{}).get(a,10)) for a in ABILITIES}
        equipped=[]
        for entry in record.get("equipment",[]):
            id=entry if isinstance(entry,str) else entry.get("item_id") if isinstance(entry,dict) else None
            if id in self.world.ids("item") and id not in equipped: equipped.append(id)
        ac=10+modifier(scores["dexterity"])
        if class_id=="monachus": ac+=modifier(scores["wisdom"])
        elif class_id=="auctor": ac+=modifier(scores["constitution"])
        armors=[];shield=0
        for item_id in equipped:
            item=self.world.lookup("item",item_id)
            cat=item["category"]
            if cat=="armor" and item.get("base_id")=="shield":
                shield=max(shield,item["ac_bonus"])
            if cat in {"heavy_armor","medium_armor","light_armor"}:
                armors.append(item["ac_bonus"]+(0 if cat=="heavy_armor" else min(2,modifier(scores["dexterity"])) if cat=="medium_armor" else modifier(scores["dexterity"])))
        for i in record.get("inventory",[]):
            if (i.get("attuned") and i.get("form")=="cuirass" and i.get("item_id") in record.get("equipment",[])
                    and str(i.get("item_id")).startswith("gift1__")):
                armors.append(14+min(2,modifier(scores["dexterity"])))
        if armors: ac=max(armors)
        ac+=shield
        hp=cfg["hit_die"]+modifier(scores["constitution"])+(level-1)*max(1,cfg["hit_die"]//2+1+modifier(scores["constitution"]))
        hp=max(1,hp)
        # Player actor is a transient projection of the authoritative roster.
        old={}
        # Existing top-level HP is authoritative if explicitly present; manager syncs it.
        hp_current=int(record.get("hp_current",old.get("hp_current",hp)))
        hp_max=int(record.get("hp_max",old.get("hp_max",hp)))
        if hp_max<1 or not 0<=hp_current<=hp_max: raise ValueError("Invalid saved player HP")
        slots=self.slot_table(level,cfg["casting"])
        prior_slots=record.get("spell_slots",old.get("spell_slots",{}))
        for k,(current,maximum) in slots.copy().items():
            prior=prior_slots.get(str(k),prior_slots.get(k))
            if prior is not None:
                remaining=prior[0] if isinstance(prior,(tuple,list)) else prior
                slots[k]=(max(0,min(maximum,int(remaining))),maximum)
        from dm_engine.player_spells import assess
        spell_review = assess(self, class_id, subclass_id, level, record.get("spells", []))
        known = spell_review["known"]
        pb=proficiency(level);actions=self.weapon_actions(equipped,scores,level,class_id,pb)
        actions.update(self.spell_actions(known,cfg["spellcasting_ability"],level))
        actions.update(self.class_actions(class_id,subclass_id,level))
        conditions=record.get("conditions",old.get("conditions",{}))
        if isinstance(conditions,list): conditions={c:{} for c in conditions if isinstance(c,str)}
        actor = CharacterState(id=cid,campaign_id=campaign_id,character_type="pc",
            name=record["character_name"],level=level,race_id=record.get("character_race"),
            class_id=class_id,subclass_id=record.get("character_subclass"),region_id=region_id,
            ability_scores=AbilityScores(**scores),proficiency_bonus=pb,
            hp_current=hp_current,hp_max=hp_max,temp_hp=int(record.get("temp_hp",old.get("temp_hp",0))),
            ac=int(record.get("ac",ac)),equipment=equipped,conditions=deepcopy(conditions),
            spell_slots=slots,known_spells=known,actions=actions,
            languages=[x if isinstance(x,str) else x.get("language_id") for x in record.get("languages",[]) if isinstance(x,str) or isinstance(x,dict) and x.get("language_id")],
            wealth=deepcopy(record.get("wealth",{"coins":{},"gems":[],"trade_goods":[]})),
            inventory=deepcopy(record.get("inventory",[])),hit_dice_size=cfg["hit_die"],
            hit_dice_max=level,hit_dice_current=record.get("hit_dice_current",level),
            location_id=record.get("location_id"),death_save_successes=record.get("death_save_successes",0),death_save_failures=record.get("death_save_failures",0),
            is_dead=record.get("is_dead",False),is_stable=record.get("is_stable",False),
            created_at=record.get("created_date") or "",updated_at=record.get("last_played_date") or "",
            attacks_per_turn=1+sum(level>=t for t in cfg["extra_attack"]),
            features=self._class_features(class_id,subclass_id,level),
            profile={**deepcopy(record.get("combat_runtime",{})),"spell_conflicts":spell_review["conflicts"],"patron_id":record.get("patron_id"),"kind":"player","critical_threshold":18 if subclass_id=="champion" and level>=15 else 19 if subclass_id=="champion" else 20,
                     "healing_bonus":2 if subclass_id=="life_domain" else 0})
        if record.get("captured_by"):
            actor.profile["captured_by"] = record["captured_by"]
        from dm_engine.workshops import project as apply_gear
        for entry in record.get("equipment",[]):
            uid=entry if isinstance(entry,str) else entry.get("item_id")
            if uid not in equipped and (uid in self.world._entries("magic_item") or isinstance(uid,str) and uid.startswith("gift1__")):
                actor.equipment.append(uid)
        apply_gear(self.world,actor)
        from dm_engine.mastery import project as apply_mastery
        apply_mastery(self,actor,record,shield,armors)
        from dm_engine.treasure_magic import project as apply_charms
        apply_charms(actor)
        from dm_engine.wild_shape import project
        return project(self, actor, record)
