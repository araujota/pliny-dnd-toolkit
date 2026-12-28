"""Bounded rulings for hazards and unmodelled abilities on live actors."""
from copy import deepcopy
from dm_engine.rules_data import RulesData

DAMAGE_TYPES = frozenset("acid bludgeoning chaos cold fire force lightning necrotic piercing poison psychic radiant slashing thunder".split())
SOURCES = {"hazard":{"damage","condition"}, "recovery":{"healing","restore_slot"},
           "ritual":{"spend_slot"}, "ability":{"damage","healing","condition"}}


def snapshot(actor):
    return {"hp":actor.hp_current, "temp_hp":actor.temp_hp,
            "slots":{str(k):list(v) for k,v in actor.spell_slots.items()},
            "conditions":deepcopy(actor.conditions)}


def damage(actor, amount, kind):
    adjusted = 0 if kind in actor.immunities else amount
    if kind in actor.resistances and kind not in actor.vulnerabilities:
        adjusted //= 2
    if kind in actor.vulnerabilities and kind not in actor.resistances:
        adjusted *= 2
    absorbed = min(adjusted,actor.temp_hp)
    actor.temp_hp -= absorbed
    if not actor.temp_hp:
        actor.profile.pop("temp_hp_effect",None)
    remaining = actor.hp_current - (adjusted-absorbed)
    if remaining <= 0 and actor.profile.get("wild_shape"):
        actor.profile["form_ended"] = {"creature_id":actor.profile.pop("wild_shape")["creature_id"],
                                       "excess":-remaining}
        actor.hp_max = actor.profile["base_max"]
        actor.hp_current = max(0, actor.profile["base_hp"] + remaining)
    else:
        actor.hp_current = max(0,remaining)
    return adjusted


def change_slot(actor, tier, delta):
    if type(tier) is not int or tier not in actor.spell_slots:
        raise ValueError("Unknown slot tier")
    current,maximum = actor.spell_slots[tier]
    if not 0 <= current + delta <= maximum:
        raise ValueError("Slot change exceeds available capacity")
    actor.spell_slots[tier] = (current+delta,maximum)


def adjudicate(director, event_key, target_id, effect, *, source, reason, encounter_key=None,
               amount=None, damage_type=None, slot_level=None, condition=None, rounds=None,
               source_actor_id=None):
    from dm_engine.encounter_director import STOP_CONDITIONS
    request = dict(target_id=target_id,effect=effect,source=source,reason=reason,encounter_key=encounter_key,
                   amount=amount,damage_type=damage_type,slot_level=slot_level,condition=condition,
                   rounds=rounds,source_actor_id=source_actor_id)
    if not all(isinstance(s,str) and s.strip() for s in (event_key,target_id,source,reason,effect)):
        raise ValueError("Stable event, source, reason, effect and target required")
    receipts = director.gs.setdefault("effect_receipts",{})
    if event_key in receipts:
        if receipts[event_key]["request"] != request:
            raise ValueError("Effect key already used for a different ruling")
        return {**deepcopy(receipts[event_key]),"already_applied":True}
    if effect not in SOURCES.get(source,()):
        raise ValueError("Unsupported effect or source")
    active = [k for k,e in director.encounters.items() if e["state"]["status"]=="active"]
    if active != ([] if encounter_key is None else [encounter_key]):
        raise ValueError("Supply the current active encounter only")
    target = director.actor(target_id)
    if target.is_dead or target.hp_current <= 0:
        raise ValueError("Use the recovery procedure for defeated or dead actors")
    encounter = director.encounters.get(encounter_key)
    state = None
    if encounter:
        engine = director._engine(encounter)
        state = engine.load_encounter(encounter["state"]["id"])
        participants = {c.character_id:c for c in state.combatants}
        if target_id not in participants or participants[target_id].is_defeated:
            raise ValueError("Target outside active participants")
        if source == "ritual":
            raise ValueError("Use an ability with its slot cost during combat")
    else:
        if director.gs.get("active_dungeon") or target.region_id != director.region or (
                target.character_type == "npc" and (target.profile.get("kind")!="named" or target.profile.get("dungeon_key"))):
            raise ValueError("Target outside accessible scene")
        if source == "ability" or effect == "condition":
            raise ValueError("Combat ability or timed condition requires active encounter")
    if source == "ritual" and target.profile.get("wild_shape"):
        raise ValueError("Cannot cast in beast form")
    if source != "ability" and source_actor_id is not None:
        raise ValueError("Unexpected acting character")
    if effect not in ("spend_slot","restore_slot") and source!="ability" and slot_level is not None:
        raise ValueError("Unexpected slot")
    if effect != "damage" and damage_type is not None:
        raise ValueError("Unexpected damage type")
    if effect != "condition" and (condition is not None or rounds is not None):
        raise ValueError("Unexpected condition fields")
    if effect in ("damage","healing"):
        if type(amount) is not int or not 1 <= amount <= 400:
            raise ValueError("Ruling magnitude must be 1–400")
    elif amount is not None:
        raise ValueError("Slot events change exactly one slot. Conditions require rounds.")
    from dm_engine.custody import scene
    receipt = {"scene":scene(director),"event_key":event_key,"request":request,"before":snapshot(target),"already_applied":False}
    if source=="ability":
        if source_actor_id != state.current_combatant.character_id:
            raise ValueError("Ability must consume the current actor's action")
        actor = target if source_actor_id == target_id else director.actor(source_actor_id)
        if actor.profile.get("wild_shape") and slot_level is not None:
            raise ValueError("Cannot cast in beast form")
        if actor.hp_current <= 0 or STOP_CONDITIONS.intersection(actor.conditions):
            raise ValueError("Incapacitated source")
        if (participants[target_id].side==participants[source_actor_id].side) != (effect=="healing"):
            raise ValueError("Invalid side for ability")
        key = f"{state.current_round}:{source_actor_id}"
        if encounter["turn_usage"].get(key,{}).get("count"):
            raise ValueError("Action economy exhausted")
        receipt["source_before"] = snapshot(actor)
        if slot_level is not None:
            change_slot(actor,slot_level,-1)
        encounter["turn_usage"][key] = {"count":1,"mode":"single"}
        director._save_actor(actor)
        receipt["source_after"] = snapshot(actor)
    if effect == "damage":
        if damage_type not in DAMAGE_TYPES:
            raise ValueError("Specify a recognized damage type")
        adjusted=damage(target,amount,damage_type)
        if encounter:
            from dm_engine.ongoing import check
            receipt["concentration"]=check(director,encounter,target,adjusted,"effect:"+event_key)
        elif adjusted:
            from dm_engine.ongoing import check
            receipt["concentration"] = check(director, {"key":"field"}, target, adjusted, event_key)
        director.resolve_defeat(target,engine if state else None,state)
        if target.profile.get("form_ended"):
            receipt["form_ended"] = target.profile["form_ended"]
    elif effect == "healing":
        target.hp_current = min(target.hp_max,target.hp_current+amount)
    elif effect == "condition":
        rules = RulesData(director.factory.data/"rules",rules_version="2.0.0-pliny")
        if not rules.get_condition(condition) or type(rounds) is not int or not 1<=rounds<=10:
            raise ValueError("Known condition and 1–10 rounds required")
        if condition in target.immunities or condition in target.conditions:
            raise ValueError("Immune or condition already present")
        target.conditions[condition] = dict(encounter_id=state.id,expiry_round=state.current_round+rounds,source=event_key)
    else:
        change_slot(target,slot_level,1 if effect=="restore_slot" else -1)
    director._save_actor(target)
    if state:
        director.settle(encounter,state,receipt)
    receipt["after"] = snapshot(director.actor(target_id))
    if encounter:
        encounter["events"].append({"event_type":"adjudicated_effect","payload":deepcopy(receipt)})
    receipts[event_key] = deepcopy(receipt)
    return receipt
