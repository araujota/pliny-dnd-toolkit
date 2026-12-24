"""Regional campaign encounters, named NPC registry, and idempotent reward claims.

Uses the existing CombatEngine for initiative/turns and shared pure rules for
both player and NPC actions. The campaign manager commits the entire JSON
snapshot in one write. No external state database is created by this service.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, replace
from fractions import Fraction
from hashlib import blake2b
from pathlib import Path
import json
import re
import math

from dm_engine.actor_factory import ActorFactory, modifier, stable_id
from dm_engine.combat import CombatEngine, EncounterState
from dm_engine.loot import LootGenerator, LootResult
from dm_engine.loot_integration import add_loot_to_character
from dm_engine.rng import RNGService
from dm_engine.rules import Outcome, resolve_attack, resolve_saving_throw
from dm_engine.state import CharacterState

# Approximate encounter XP budgets per PC, not a guarantee of tactical balance.
BUDGETS = (50,100,150,250,500,600,750,900,1100,1200,1600,2000,2200,2500,2800,3200,3900,4200,4900,5700)
DIFFICULTY = {"easy":.5,"standard":1,"hard":1.5,"boss":2}
STOP_CONDITIONS = {"incapacitated","stunned","paralyzed","petrified","unconscious"}


class _SnapshotEvents:
    """Record CombatEngine's lifecycle events with the transaction snapshot."""
    def __init__(self, events: list):
        self.events = events
    def append(self, **event):
        self.events.append(event)


class EncounterDirector:
    def __init__(self, campaign: dict, data_dir: Path | str):
        if campaign["settings"].get("rules_version","2.0.0-pliny")!="2.0.0-pliny":
            raise ValueError("Regional encounter director requires Pliny rules")
        self.campaign=campaign;self.cid=campaign["campaign_id"]
        self.gs=campaign["game_state"]
        self.seed=self.gs.setdefault("master_seed",int.from_bytes(blake2b(self.cid.encode(),digest_size=4).digest(),"big"))
        self.factory=ActorFactory(data_dir);self.world=self.factory.world
        self.region=self.gs.get("current_region") or campaign["settings"]["starting_region"]
        self.world.lookup("region",self.region)
        self.actors=self.gs.setdefault("mechanical_npcs",{})
        self.encounters=self.gs.setdefault("mechanical_encounters",{})
        self.dungeons=self.gs.setdefault("mechanical_dungeons",{})
        self.claims=self.gs.setdefault("enemy_loot_claims",{})
        self.loot=LootGenerator(RNGService(self.seed),self.factory.data/"world/loot_tables.json",self.factory.data/"rules/magic_items_pliny.json")

    def _pc(self,actor_id:str)->dict:
        for row in self.campaign["characters"]["roster"]:
            if row["character_id"]==actor_id: return row
        raise ValueError(f"Unknown player {actor_id}")

    def actor(self,actor_id:str)->CharacterState:
        if actor_id in self.actors: return CharacterState.from_dict(self.actors[actor_id])
        row=self._pc(actor_id)
        return self.factory.player(self.cid,row,self.region)

    def _save_actor(self, actor:CharacterState):
        if actor.character_type=="npc":
            self.actors[actor.id]=actor.to_dict()
        else:
            row=self._pc(actor.id)
            row["hp_current"]=actor.hp_current
            row["hp_max"]=actor.hp_max
            row["temp_hp"]=actor.temp_hp
            row["spell_slots"]={str(k):list(v) for k,v in actor.spell_slots.items()}
            row["conditions"]=deepcopy(actor.conditions)
            row["inventory"]=deepcopy(actor.inventory)
            row["hit_dice_current"]=actor.hit_dice_current
            row["hit_dice_max"]=actor.hit_dice_max
            row["combat_runtime"]={k:deepcopy(actor.profile[k]) for k in ("temp_hp_effect",) if k in actor.profile}
            # For legacy player equipment preserve other unparsed entries. Remove
            # only an item whose actual thrown attack consumed its last copy.
            if actor.actions:
                thrown={a["requires_equipped"] for a in actor.actions.values() if a.get("consumes_weapon") and a["requires_equipped"] not in actor.equipment}
                row["equipment"]=[entry for entry in row.get("equipment",[]) if (entry if isinstance(entry,str) else entry.get("item_id") if isinstance(entry,dict) else None) not in thrown]

    def named(self,key:str,*,level:int,race_id=None,class_id=None,subclass_id=None,name=None)->dict:
        request={"region_id":self.region,"level":level,"race_id":race_id,"class_id":class_id,"subclass_id":subclass_id,"name":name}
        id=stable_id("npc",self.cid,key)
        if id in self.actors:
            existing=self.actors[id]
            if existing["profile"].get("generation_request")!=request:
                raise ValueError("Named character key already used for another build")
            return deepcopy(existing)
        npc=self.factory.generate_named(self.cid,self.region,key,seed=self.seed,level=level,
            race_id=race_id,class_id=class_id,subclass_id=subclass_id,name=name,
            allow_hybrids=self.campaign["settings"].get("hybrid_species_enabled",True))
        # Freeze the actual purse, regional gems and possible magic rewards at
        # generation, rather than generating unrelated equipment on defeat.
        treasure=self.loot.roll_enemy_loot(level,self.region,"named-purse",npc.id,strict_region=True)
        treasure.items=[]
        npc.profile["carried_treasure"]=treasure.to_dict()
        npc.profile["generation_request"]=request
        self._save_actor(npc)
        return npc.to_dict()

    def _budget(self, players:list[CharacterState], difficulty:str) -> int:
        if difficulty not in DIFFICULTY: raise ValueError("Unknown difficulty")
        return max(25,int(sum(BUDGETS[p.level-1] for p in players)*DIFFICULTY[difficulty]))

    def _regional_group(self,key:str,count:int,budget:int,location_id:str|None=None)->list[tuple[str,str]]:
        options=[]
        site_ids=set(self.world.lookup("location",location_id).get("creature_ids",[])) if location_id else set()
        for e in self.world.region_creatures(self.region):
            c=e["definition"];profile=c["encounter_profile"]
            if not profile["default_hostile_candidate"]: continue
            for rank,v in profile["variants"].items():
                if v["xp"]<=budget:
                    options.append((e["creature_id"],rank,v["xp"],"all" not in c["region_ids"],e["creature_id"] in site_ids))
        if not options: raise ValueError("No regional threats within the encounter budget")
        minimum=min(x[2] for x in options)
        if minimum*count>budget: raise ValueError("No group of that size within the encounter budget")
        rem=budget;group=[]
        rng=RNGService(self.seed).get_stream(f"encounter-selection:{self.region}:{key}")
        for idx in range(count):
            valid=[v for v in options if v[2]<=rem-minimum*(count-idx-1)]
            target=rem/(count-idx)
            # Select a meaningfully sized threat from the feasible pool, then
            # weigh region/site affinity. Do not fill high-level encounters
            # with trivial wildlife merely because several weak rolls exist.
            distance=lambda v: abs(v[2]-target)
            best=min(valid,key=distance)
            floor=max(minimum,best[2]*0.65)
            stronger=[v for v in valid if v[2]>=floor and distance(v)<=distance(best)+max(25,target*0.5)]
            valid=stronger or [best]
            # Prefer actual native threats and useful threat bands, no global
            # resampling into an inappropriate region. Native candidates get a
            # strong weight even where a low-budget ordinary wolf is possible.
            weights=[(5 if v[3] else 1)*(4 if v[4] else 1)*(2 if v[1]=="typical" else 1)/(1+abs(v[2]-target)/max(target,1)) for v in valid]
            winner=rng.choices(valid,weights=weights,k=1)[0]
            group.append(winner[:2]);rem-=winner[2]
        return group

    def _engine(self, entry:dict, restore:bool=True)->CombatEngine:
        # Fresh named initiative stream for each stable encounter ID.
        seeded=RNGService(self.seed)._derive_seed("initiative:"+entry["key"])
        engine=CombatEngine(RNGService(seeded),_SnapshotEvents(entry["events"]))
        if restore: engine.save_encounter(EncounterState.from_dict(entry["state"]))
        return engine

    def start(self,key:str,*,player_ids:list[str]|None=None,count:int|None=None,difficulty:str="standard",
              creature_specs:list[dict]|None=None,named_ids:list[str]|None=None,
              location_id:str|None=None,allow_nonhostile:bool=False,
              _prepared_ids:list[str]|None=None,_dungeon_key:str|None=None,_dungeon_cell:str|None=None,
              _budget_override:int|None=None)->dict:
        if not isinstance(key,str) or not key.strip(): raise ValueError("Stable encounter key required")
        if count is not None and (type(count) is not int or not 1<=count<=12): raise ValueError("Count must be 1–12 or omitted")
        named_ids=named_ids or []
        cursor=self.gs.get("active_dungeon")
        if cursor:
            dungeon=self.dungeons[cursor["key"]];cell=dungeon["cells"][cursor["cell_id"]]
            if (_dungeon_key!=cursor["key"] or _dungeon_cell!=cursor["cell_id"] or
                not _prepared_ids or _prepared_ids!=cell["enemy_ids"] or key!=cell["encounter_key"] or
                player_ids!=dungeon["party_ids"] or _budget_override!=cell["budget"] or
                named_ids or creature_specs is not None or count is not None or allow_nonhostile or location_id or
                difficulty!=("boss" if cell["kind"]=="boss" else "standard")):
                raise ValueError("Use the active dungeon cell's fixed encounter")
        elif _prepared_ids is not None or _dungeon_key is not None or _dungeon_cell is not None or _budget_override is not None:
            raise ValueError("Prepared enemies belong to the active dungeon")
        if player_ids is None:
            active=self.campaign["characters"].get("active_character_id")
            player_ids=[active] if active else []
        if not player_ids or len(set(player_ids))!=len(player_ids): raise ValueError("Unique player IDs required")
        if location_id:
            location=self.world.lookup("location",location_id)
            if self.region not in location["region_ids"]: raise ValueError("Location not in current region")
        request={"region":self.region,"player_ids":player_ids,"count":count,"difficulty":difficulty,"creature_specs":creature_specs,"named_ids":named_ids,"location_id":location_id,"allow_nonhostile":allow_nonhostile}
        if key in self.encounters:
            if self.encounters[key]["request"]!=request: raise ValueError("Encounter key already used for another setup")
            return deepcopy(self.encounters[key])
        # Prevent conflicting HP/turn authorities even if the same NPC is reused.
        if any(e["state"]["status"]=="active" for e in self.encounters.values()):
            raise ValueError("Finish the active encounter before starting another")
        players=[self.factory.player(self.cid,self._pc(pid),self.region) for pid in player_ids]
        if (_prepared_ids is None and any(p.hp_current<=0 for p in players)) or all(p.hp_current<=0 for p in players):
            raise ValueError("No eligible party for new combat")
        budget=self._budget(players,difficulty) if _budget_override is None else _budget_override
        selected_count=count
        if selected_count is None and _prepared_ids is None:
            values=[v["xp"] for x in self.world.region_creatures(self.region)
                    if x["definition"]["encounter_profile"]["default_hostile_candidate"]
                    for v in x["definition"]["encounter_profile"]["variants"].values() if v["xp"]<=budget]
            if not values: raise ValueError("No regional threat fits the party budget")
            # Use several plausible individuals if a single local monster
            # cannot approach the budget. Hard cap avoids tedious mob fights.
            selected_count=max(1,min(6,budget//min(values),math.ceil(budget/max(values))))
        enemies=[]
        for id in named_ids:
            npc=self.actor(id)
            if npc.character_type!="npc" or npc.profile.get("kind")!="named" or npc.region_id!=self.region or npc.hp_current<=0 or npc.profile.get("dungeon_key"):
                raise ValueError("Named opponent is not an available living NPC in this region")
            enemies.append(npc)
        if _prepared_ids is not None:
            enemies.extend(self.actor(i) for i in _prepared_ids)
            specs=[]
        elif creature_specs is None:
            # A pure named encounter should not unexpectedly add random beasts.
            specs=[] if named_ids else [{"creature_id":cid,"rank":rank} for cid,rank in self._regional_group(key,selected_count,budget,location_id)]
        else:
            if len(creature_specs)>12: raise ValueError("Too many creatures")
            specs=creature_specs
        for index,spec in enumerate(specs):
            enemies.append(self.factory.creature(self.cid,self.region,spec["creature_id"],f"{key}:{index}",rank=spec.get("rank","typical"),allow_nonhostile=allow_nonhostile))
        if not enemies or len(enemies)>12 or len({x.id for x in enemies})!=len(enemies):
            raise ValueError("Encounter requires 1–12 unique opponents")
        all_actors=players+enemies
        entry={"key":key,"request":request,"region_id":self.region,"location_id":location_id,
               "budget":budget,"creature_xp":sum(a.profile.get("xp",0) for a in enemies),
               "estimated_named_xp":sum(a.profile.get("estimated_xp",0) for a in enemies),
               "estimated_total_xp":sum(a.profile.get("xp",a.profile.get("estimated_xp",0)) for a in enemies),
               "manual_composition":creature_specs is not None or bool(named_ids),"events":[],
               "action_receipts":{},"turn_receipts":{},"turn_usage":{},"action_uses":{},
               "party_ids":player_ids,"enemy_ids":[a.id for a in enemies]}
        if _prepared_ids is not None:
            entry.update(dungeon_key=_dungeon_key,dungeon_cell=_dungeon_cell)
        if entry["estimated_total_xp"] < budget*0.65:
            entry["difficulty_warning"]="Available local threats are substantially below the requested budget; consider a named boss, more combatants, or a different setting."
        elif entry["estimated_total_xp"] > budget:
            entry["difficulty_warning"]="Explicit composition exceeds estimated budget; named-character XP is heuristic; adjudicate difficulty."
        else:
            entry["difficulty_warning"]=None
        engine=self._engine(entry,False)
        state=engine.start_combat(stable_id("enc",self.cid,key),self.cid,[
            {"character_id":a.id,"side":"pc" if a.character_type=="pc" else "npc","dex_modifier":modifier(a.ability_scores.dexterity),"hp_at_start":a.hp_current} for a in all_actors])
        # A dungeon's original party stays fixed even when some members are
        # downed in a previous room. Never let a zero-HP actor take a turn.
        for a in all_actors:
            if a.hp_current<=0: engine.mark_defeated(state.id,a.id)
        if state.status=="active" and state.current_combatant.is_defeated:
            engine.advance_turn(state.id)
        entry["state"]=state.to_dict()
        for a in all_actors: self._save_actor(a)
        self.encounters[key]=entry
        return deepcopy(entry)

    def boss(self,key:str,*,level:int|None=None,player_ids:list[str]|None=None,
             race_id:str|None=None,class_id:str|None=None,subclass_id:str|None=None,
             name:str|None=None,bodyguards:int=0,location_id:str|None=None)->dict:
        if type(bodyguards) is not int or not 0<=bodyguards<=4:
            raise ValueError("Boss bodyguard count must be 0–4")
        if player_ids is None:
            id=self.campaign["characters"].get("active_character_id")
            player_ids=[id] if id else []
        if not player_ids: raise ValueError("A party is required")
        players=[self.factory.player(self.cid,self._pc(id),self.region) for id in player_ids]
        if level is None:
            level=min(20,max(3,round(sum(p.level for p in players)/len(players))+2))
        npc=self.named(f"{key}:boss",level=level,race_id=race_id,class_id=class_id,subclass_id=subclass_id,name=name)
        specs=[]
        if bodyguards:
            # Authored boss may exceed party budget; avoid pretending additional
            # free bodyguards are balanced. Minimum 25 XP per requested guard.
            rem=max(25*bodyguards,self._budget(players,"boss")-npc["profile"]["estimated_xp"])
            specs=[{"creature_id":cid,"rank":rank} for cid,rank in self._regional_group(key,bodyguards,rem,location_id)]
        return self.start(key,player_ids=player_ids,difficulty="boss",named_ids=[npc["id"]],creature_specs=specs,location_id=location_id)

    def dungeon_encounter(self,dungeon_key:str,room:int,*,player_ids:list[str]|None=None,count:int|None=None)->dict:
        dungeon=self.dungeons[dungeon_key]
        if dungeon.get("schema_version")==2:
            return self.dungeon().fight(dungeon_key,room,player_ids=player_ids,count=count)
        if self.gs.get("active_dungeon"): raise ValueError("Leave active procedural dungeon first")
        count=1 if count is None else count
        if self.region!=dungeon["request"]["region_id"]: raise ValueError("Dungeon outside current region")
        cell=next((x for x in dungeon["containers"].values() if x["room"]==room),None)
        if not cell: raise ValueError("Unknown dungeon room")
        if cell["receipt"] is not None: raise ValueError("Room's cache already claimed")
        key=f"dungeon:{dungeon_key}:room:{room}"
        entry=self.start(key,player_ids=player_ids,count=count,difficulty=("easy","standard","hard","boss")[dungeon["request"]["tier"]-1],location_id=dungeon["request"]["location_id"])
        cell["encounter_key"]=key
        return entry

    def inspect(self,key:str)->dict:
        e=self.encounters[key]
        # Departed PCs remain inspectable in completed historical encounters,
        # but actor() deliberately never makes them playable again.
        archived = {r["character_id"]: r for r in self.campaign["characters"].get("retired_characters", [])
                    if isinstance(r, dict) and r.get("status") == "transferred"}
        def historical(id):
            if id in archived and e["state"]["status"] not in {"active", "suspended"}:
                return {**self.factory.player(self.cid, archived[id], e["region_id"]).to_dict(), "retired": True}
            return self.actor(id).to_dict()
        return {**deepcopy(e),"actors":{id:historical(id) for id in e["party_ids"]+e["enemy_ids"]}}

    @staticmethod
    def _roll_dice(rng,stream,dice,bonus=0,critical=False):
        match=re.fullmatch(r"(\d+)d(\d+)([+-]\d+)?",dice.replace(" ",""))
        if not match: raise ValueError(f"Invalid action dice: {dice}")
        n,sides=int(match[1]),int(match[2])
        if n>40 or sides not in {4,6,8,10,12,20,100}: raise ValueError("Unsupported action dice")
        return rng.roll(stream,f"{n*(2 if critical else 1)}d{sides}{int(match[3] or 0)+bonus:+d}")

    def _condition_cleanup(self,actor:CharacterState,round_no:int,encounter_id:str):
        actor.conditions={id:v for id,v in actor.conditions.items()
                          if not (v.get("encounter_id")==encounter_id and v.get("expiry_round",round_no+1)<=round_no)}
        effect=actor.profile.get("temp_hp_effect")
        if effect and effect["encounter_id"]==encounter_id and effect["expiry_round"]<=round_no:
            actor.temp_hp=0;actor.profile.pop("temp_hp_effect",None)

    def action(self,key:str,action_key:str,actor_id:str,target_id:str,action_id:str,*,distance_ft:int)->dict:
        e=self.encounters[key]
        fingerprint={"actor_id":actor_id,"target_id":target_id,"action_id":action_id,"distance_ft":distance_ft}
        if not isinstance(action_key,str) or not action_key.strip(): raise ValueError("Stable action key required")
        if action_key in e["action_receipts"]:
            saved=e["action_receipts"][action_key]
            if saved["request"]!=fingerprint: raise ValueError("Action key already used for another action")
            return {**deepcopy(saved),"already_applied":True}
        engine=self._engine(e);state=engine.load_encounter(e["state"]["id"])
        assert state is not None
        if state.status!="active" or state.current_combatant is None or state.current_combatant.character_id!=actor_id:
            raise ValueError("It is not that actor's live turn")
        participants={c.character_id:c for c in state.combatants}
        if target_id not in participants: raise ValueError("Target not in encounter")
        actor=self.actor(actor_id);target=actor if target_id==actor_id else self.actor(target_id)
        self._condition_cleanup(actor,state.current_round,state.id)
        self._condition_cleanup(target,state.current_round,state.id)
        if actor.hp_current<=0 or participants[actor_id].is_defeated or STOP_CONDITIONS.intersection(actor.conditions):
            raise ValueError("Actor cannot take combat actions")
        spec=actor.actions.get(action_id)
        if spec is None: raise ValueError("Action is not implemented or available to actor")
        if spec.get("requires_equipped") and (spec["requires_equipped"] not in actor.equipment or
                actor.character_type=="npc" and not any(x.get("item_id")==spec["requires_equipped"] and x.get("quantity",0)>0 for x in actor.inventory)):
            raise ValueError("Weapon not equipped")
        if type(distance_ft) is not int or not 0<=distance_ft<=spec["range_ft"]: raise ValueError("Target outside action range")
        healing=spec["resolution"] in {"healing","temporary_hp"}
        if spec.get("target_filter")=="beast" and target.profile.get("creature_type")!="beast":
            raise ValueError("This spell heals a willing beast only")
        consumes=spec.get("ammo_item_id") or (spec.get("requires_equipped") if spec.get("consumes_weapon") else None)
        stock=next((entry for entry in actor.inventory if entry.get("item_id")==consumes and entry.get("quantity",0)>0),None) if consumes else None
        if consumes and stock is None:
            raise ValueError("Required ammunition or thrown weapon not available")
        same_side=participants[actor_id].side==participants[target_id].side
        if same_side!=healing: raise ValueError("Attack must target opposing side; healing targets allies")
        if target.hp_current<=0 or participants[target_id].is_defeated: raise ValueError("Defeated target; revival is not part of this action")
        turn_key=f"{state.current_round}:{actor_id}"
        usage=e["turn_usage"].get(turn_key,{"count":0,"mode":None})
        weapon=spec.get("source")=="weapon"
        allowance=actor.attacks_per_turn if weapon else 1
        if usage["count"]>=allowance or usage["count"] and (usage["mode"]!="weapon" or not weapon):
            raise ValueError("Action economy exhausted")
        use_key=f"{actor_id}:{action_id}"
        if spec.get("uses_per_encounter") is not None and e["action_uses"].get(use_key,0)>=spec["uses_per_encounter"]:
            raise ValueError("Signature ability uses exhausted")
        level=spec.get("slot_level")
        if level and actor.spell_slots.get(level,(0,0))[0]<=0: raise ValueError("No spell slot remaining")
        rng=RNGService(self.seed);stream=f"action:{state.id}:{state.current_round}:{actor_id}:{action_id}:{usage['count']}"
        scores=actor.ability_scores.to_dict();tscores=target.ability_scores.to_dict()
        raw=0;effect=False;roll_info={};resolution=spec["resolution"]
        # World effects are part of the action receipt, not separate narrative
        # mutations. Resolve region/patron against the same committed snapshot.
        affinity=None; spell_element=None; settings=self.campaign["settings"]
        if spec.get("source")=="spell":
            spell=self.world.lookup("spell",action_id);spell_element=spell.get("elemental_descriptor","balanced")
            if settings.get("elemental_magic_enabled",True) and spell_element in {"fire","water","earth","air","balanced"} and not healing:
                from dm_engine.elemental_affinity import resolve_elemental_affinity,get_region_affinity
                affinity=resolve_elemental_affinity(spell_element,get_region_affinity(self.region),spec.get("slot_level",0),0)
        def world_damage(amount):
            value=amount;changes={}
            if affinity:
                value=max(0,value+affinity.damage_bonus-affinity.damage_penalty)
                changes["elemental_delta"]=value-amount
                changes["elemental_dc_modifier"]=affinity.dc_modifier
            patron=actor.profile.get("patron_id");gt=self.gs.get("game_time",{})
            if settings.get("astrology_enabled",True) and patron and gt.get("day_of_week") in ("Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday") and type(gt.get("hour"))is int and 1<=gt["hour"]<=24:
                if (patron=="sol" and spec.get("damage_type")=="fire") or (patron=="mars" and spec.get("source")=="weapon") or (patron=="notus" and spell_element=="air"):
                    from dm_engine.patron_hooks import apply_patron_hour_bonus
                    from dm_engine.wind_selection import select_wind
                    result=apply_patron_hour_bonus(patron,gt["day_of_week"],gt["hour"],value,active_wind=select_wind(self.region,gt.get("season")).wind_id)
                    changes["patron_id"]=patron;changes["patron_delta"]=result.final_damage-value;value=result.final_damage
            if changes:roll_info["world_modifiers"]=changes
            return value
        if resolution=="single_attack_roll":
            roll=rng.roll_d20(stream+":hit")
            # Basic deterministic condition rules; mutually cancelling adv/disadv.
            disadv=bool({"poisoned","blinded","frightened","prone","restrained"}&actor.conditions.keys()) or ("prone" in target.conditions and distance_ft>5)
            adv=bool({"blinded","restrained","stunned","paralyzed"}&target.conditions.keys()) or ("prone" in target.conditions and distance_ft<=5)
            if disadv!=adv:
                other=rng.roll_d20(stream+":adv");roll=max(roll,other) if adv else min(roll,other)
            attack=resolve_attack(roll,modifier(scores[spec["attack_ability"]])+spec.get("proficiency_bonus",actor.proficiency_bonus),target.ac)
            if roll>=actor.profile.get("critical_threshold",20) and roll!=1 and spec.get("source")=="weapon":
                attack=replace(attack,outcome=Outcome.CRITICAL_SUCCESS,narrative_hooks=("improved critical",))
            roll_info["attack"]=asdict(attack)
            effect=attack.outcome in (Outcome.HIT,Outcome.CRITICAL_SUCCESS)
            if effect:
                die=self._roll_dice(rng,stream+":damage",spec["damage_dice"],modifier(scores[spec["damage_ability"]]),attack.outcome==Outcome.CRITICAL_SUCCESS)
                roll_info["damage"]=asdict(die);raw=world_damage(max(0,die.total))
        elif resolution=="saving_throw":
            dc=spec.get("save_dc") or 8+actor.proficiency_bonus+modifier(scores[spec.get("ability_dc") or spec["casting_ability"]])
            if affinity:dc+=affinity.dc_modifier
            save=resolve_saving_throw((rng.roll_d20(stream+":save"),),modifier(tscores[spec["save_ability"]]),dc)
            effect=save.outcome==Outcome.FAILURE
            roll_info["save"]=asdict(save)
            if effect or spec.get("half_on_save"):
                die=self._roll_dice(rng,stream+":damage",spec["damage_dice"])
                adjusted_roll=world_damage(max(0,die.total));raw=adjusted_roll if effect else adjusted_roll//2;roll_info["damage"]=asdict(die)
        elif resolution=="automatic_damage":
            rolls=[self._roll_dice(rng,stream+f":missile:{i}",spec["damage_dice"]) for i in range(spec.get("missiles",1))]
            raw=world_damage(sum(max(0,x.total) for x in rolls));effect=True;roll_info["missiles"]=[asdict(x) for x in rolls]
        elif healing:
            bonus=spec.get("healing_bonus",0)
            if resolution=="temporary_hp": bonus=0
            if spec.get("casting_ability") and resolution!="temporary_hp":
                bonus+=modifier(scores[spec["casting_ability"]])+actor.profile.get("healing_bonus",0)
                if actor.profile.get("healing_bonus"):bonus+=spec.get("slot_level",0)
            if spec.get("range_ft")==0 and actor_id!=target_id: raise ValueError("Self-only ability")
            die=self._roll_dice(rng,stream+":heal",spec["damage_dice"],bonus)
            raw=max(0,die.total);roll_info["healing"]=asdict(die);effect=True
        else: raise ValueError("Unsupported action resolution")
        before=target.hp_current;temp_before=target.temp_hp
        if resolution=="temporary_hp":
            if raw>target.temp_hp:
                target.temp_hp=raw
                target.profile["temp_hp_effect"]={"encounter_id":state.id,"expiry_round":state.current_round+spec["duration_rounds"]}
        elif healing:
            target.hp_current=min(target.hp_max,target.hp_current+raw)
        else:
            typ=spec.get("damage_type")
            adjusted=0 if typ in target.immunities else raw
            if typ in target.resistances and typ not in target.vulnerabilities: adjusted//=2
            if typ in target.vulnerabilities and typ not in target.resistances: adjusted*=2
            absorbed=min(target.temp_hp,adjusted)
            target.temp_hp-=absorbed;target.hp_current=max(0,target.hp_current-adjusted+absorbed)
            if target.temp_hp==0: target.profile.pop("temp_hp_effect",None)
            if effect and spec.get("condition_on_failure") and target.hp_current>0:
                condition=spec["condition_on_failure"]
                # Conditions last through one complete round after application.
                if condition not in target.conditions or target.conditions[condition].get("encounter_id")==state.id:
                    target.conditions[condition]={"encounter_id":state.id,"expiry_round":state.current_round+spec.get("condition_rounds",1)+1,"source":action_id}
        if level:
            current,maximum=actor.spell_slots[level];actor.spell_slots[level]=(current-1,maximum)
        if consumes:
            stock["quantity"]-=1
            if stock["quantity"]==0:
                actor.inventory.remove(stock)
                if spec.get("consumes_weapon") and consumes in actor.equipment:
                    actor.equipment.remove(consumes)
        e["turn_usage"][turn_key]={"count":usage["count"]+1,"mode":"weapon" if weapon else "single"}
        e["action_uses"][use_key]=e["action_uses"].get(use_key,0)+1
        reborn=False
        if target.hp_current==0 and target.profile.get("rebirth_fraction") and not target.profile.get("rebirth_used"):
            target.hp_current=max(1,int(target.hp_max*target.profile["rebirth_fraction"]))
            target.profile["rebirth_used"]=True
            reborn=True
        if target.hp_current==0:
            # Defeat is a combat state, not a forced declaration of historical
            # death. The narrator determines surrender/dispersal/death.
            engine.mark_defeated(state.id,target.id)
        self._save_actor(actor)
        if target is not actor:self._save_actor(target)
        e["state"]=state.to_dict()
        if state.status=="completed":
            for member in state.combatants:
                combatant=self.actor(member.character_id)
                combatant.conditions={k:v for k,v in combatant.conditions.items() if v.get("encounter_id")!=state.id}
                if combatant.profile.get("temp_hp_effect",{}).get("encounter_id")==state.id:
                    combatant.temp_hp=0;combatant.profile.pop("temp_hp_effect",None)
                self._save_actor(combatant)
        receipt={"request":fingerprint,"round":state.current_round,"raw":raw,"hp_before":before,"hp_after":target.hp_current,
                 "temp_hp_before":temp_before,"temp_hp_after":target.temp_hp,"rolls":roll_info,"defeated":target.hp_current==0,
                 "encounter_status":state.status,"reborn":reborn,"already_applied":False}
        if state.status=="completed":
            from dm_engine.campaign_progression import victory_xp
            xp= victory_xp(self.campaign,e,self.actor)
            if xp:receipt["xp_award"]=deepcopy(xp)
        e["action_receipts"][action_key]=receipt
        if e.get("dungeon_key"):
            self.dungeon().sync(self.dungeons[e["dungeon_key"]]["cells"][e["dungeon_cell"]])
        e["events"].append({"event_type":"action_resolved","payload":deepcopy(receipt)})
        # Normalize enum values so identical receipt is returned after reload.
        return json.loads(json.dumps(receipt))

    def advance(self,key:str,turn_key:str,*,actor_id:str,round_no:int)->dict:
        e=self.encounters[key]
        if not isinstance(turn_key,str) or not turn_key.strip(): raise ValueError("Stable turn key required")
        req={"actor_id":actor_id,"round_no":round_no}
        if turn_key in e["turn_receipts"]:
            receipt=e["turn_receipts"][turn_key]
            if receipt["request"]!=req: raise ValueError("Turn key already used")
            return {**deepcopy(receipt),"already_applied":True}
        engine=self._engine(e);state=engine.load_encounter(e["state"]["id"])
        if state.status!="active" or state.current_combatant.character_id!=actor_id or state.current_round!=round_no:
            raise ValueError("Stale or invalid turn")
        engine.advance_turn(state.id);e["state"]=state.to_dict()
        receipt={"request":req,"state":state.to_dict(),"already_applied":False}
        e["turn_receipts"][turn_key]=receipt
        return deepcopy(receipt)

    def finish(self,key:str)->dict:
        """Explicit disengagement; does not grant victory or synthesize loot."""
        e=self.encounters[key]
        if e.get("dungeon_key"):
            return self.dungeon().retreat(e)
        engine=self._engine(e);state=engine.end_combat(e["state"]["id"])
        e["state"]=state.to_dict()
        # Remove only temporary encounter conditions after disengagement.
        for id in e["party_ids"]+e["enemy_ids"]:
            actor=self.actor(id);actor.conditions={k:v for k,v in actor.conditions.items() if v.get("encounter_id")!=state.id}
            if actor.profile.get("temp_hp_effect",{}).get("encounter_id")==state.id:
                actor.temp_hp=0;actor.profile.pop("temp_hp_effect",None)
            self._save_actor(actor)
        return deepcopy(e)

    def enemy_loot(self,key:str,enemy_id:str,recipient_id:str,*,accessible_remains:bool)->dict:
        e=self.encounters[key]
        if enemy_id not in e["enemy_ids"] or recipient_id not in e["party_ids"]:
            raise ValueError("Opponent and recipient must belong to encounter")
        if enemy_id in self.claims: return {**deepcopy(self.claims[enemy_id]),"already_claimed":True}
        if e.get("dungeon_key"):
            dungeon,cursor,cell=self.dungeon()._current(e["dungeon_key"])
            if cell["id"]!=e["dungeon_cell"]: raise ValueError("Return to the defeated enemy's cell")
        elif self.gs.get("active_dungeon"): raise ValueError("Leave the current dungeon before outdoor loot")
        if self.region!=e["region_id"]: raise ValueError("Return to encounter region to recover loot")
        if e["state"]["status"]!="completed": raise ValueError("Finish encounter before recovering loot")
        if not accessible_remains: raise ValueError("Narrator must establish access to the remnant or possessions")
        actor=self.actor(enemy_id)
        defeated=next(c["is_defeated"] for c in e["state"]["combatants"] if c["character_id"]==enemy_id)
        if actor.hp_current!=0 or not defeated: raise ValueError("Enemy is not defeated")
        if self.actor(recipient_id).hp_current<=0: raise ValueError("Recipient must be able to recover loot")
        if actor.profile.get("kind")=="creature":
            loot=self.loot.roll_creature_loot(actor,e["state"]["id"],accessible_remains=True)
        else:
            loot=LootResult.from_dict(deepcopy(actor.profile.get("carried_treasure",{})))
            loot.items=deepcopy(actor.inventory)
            actor.inventory=[];actor.equipment=[];actor.profile["carried_treasure"]={}
            self._save_actor(actor)
        recipient=self._pc(recipient_id)
        summary=add_loot_to_character(recipient,loot)
        receipt={"encounter_key":key,"enemy_id":enemy_id,"recipient_id":recipient_id,"region_id":e["region_id"],"loot":loot.to_dict(),"summary":summary,"already_claimed":False}
        self.claims[enemy_id]=receipt
        return deepcopy(receipt)

    def create_dungeon(self,key:str,location_id:str,*,tier:int=1,rooms:int=3)->dict:
        if self.gs.get("active_dungeon"): raise ValueError("Leave active procedural dungeon first")
        if not isinstance(key,str) or not key.strip() or type(tier) is not int or not 1<=tier<=4 or type(rooms) is not int or not 1<=rooms<=12:
            raise ValueError("Dungeon needs a stable key, tier 1–4, and 1–12 rooms")
        site=self.world.lookup("location",location_id)
        if self.region not in site["region_ids"]: raise ValueError("Dungeon site not in region")
        request={"location_id":location_id,"region_id":self.region,"tier":tier,"rooms":rooms}
        if key in self.dungeons:
            if self.dungeons[key]["request"]!=request: raise ValueError("Dungeon key already used")
            return deepcopy(self.dungeons[key])
        kinds=["small_chest","ruin_cache"] if tier==1 else ["small_chest","large_chest","ruin_cache"] if tier==2 else ["large_chest","ruin_cache"] if tier==3 else ["large_chest","ruin_cache","hoard_dragon_lair"]
        rng=RNGService(self.seed).get_stream(f"dungeon:{self.region}:{location_id}:{key}")
        d={"key":key,"request":request,"site_name":site["name"],"site_evidence":site.get("evidence_status"),"containers":{}}
        for n in range(rooms):
            id=stable_id("cache",self.cid,key,str(n))
            d["containers"][id]={"room":n+1,"type":rng.choice(kinds),"receipt":None}
        self.dungeons[key]=d
        return deepcopy(d)

    def dungeon_loot(self,key:str,container_id:str,recipient_id:str,*,accessible:bool)->dict:
        d=self.dungeons[key]
        if d.get("schema_version")==2:
            return self.dungeon().claim(key,container_id,recipient_id,accessible=accessible)
        if self.gs.get("active_dungeon"): raise ValueError("Leave active procedural dungeon first")
        cell=d["containers"][container_id]
        if cell["receipt"] is not None: return {**deepcopy(cell["receipt"]),"already_claimed":True}
        if cell.get("encounter_key"):
            encounter=self.encounters[cell["encounter_key"]]
            if encounter["state"]["status"]=="active":
                raise ValueError("Resolve or disengage the room encounter before recovering treasure")
        if any(e["state"]["status"]=="active" for e in self.encounters.values()):
            raise ValueError("Finish active combat before recovering dungeon loot")
        if self.region!=d["request"]["region_id"] or not accessible:
            raise ValueError("Dungeon location and access must be established")
        if self.actor(recipient_id).hp_current<=0: raise ValueError("Recipient is defeated")
        loot=self.loot.roll_container_loot(cell["type"],d["request"]["region_id"],"dungeon:"+key,container_id,strict_region=True)
        recipient=self._pc(recipient_id)
        summary=add_loot_to_character(recipient,loot)
        receipt={"dungeon_key":key,"container_id":container_id,"region_id":d["request"]["region_id"],"recipient_id":recipient_id,"loot":loot.to_dict(),"summary":summary,"already_claimed":False}
        cell["receipt"]=receipt
        return deepcopy(receipt)


    def dungeon(self):
        from dm_engine.dungeon import DungeonDirector
        return DungeonDirector(self)

    def discover_dungeon(self,key,**options):
        return self.dungeon().discover(key,**options)

    def generate_dungeon(self,key,**options):
        return self.dungeon().generate(key,**options)

    def enter_dungeon(self,key):
        return self.dungeon().enter(key)

    def move_dungeon(self,key,destination):
        return self.dungeon().move(key,destination)

    def leave_dungeon(self):
        return self.dungeon().exit()

    def note_dungeon(self,key,text):
        return self.dungeon().note(key,text)


    def rest_dungeon(self,dungeon_key,rest_key,**options):
        return self.dungeon().rest(dungeon_key,rest_key,**options)
