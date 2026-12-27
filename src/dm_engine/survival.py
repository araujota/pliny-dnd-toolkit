"""Health and custody are independent. Every rescue, save and intervention is keyed."""
from copy import deepcopy

from dm_engine.campaign_checks import roll_check
from dm_engine.combat import EncounterState
from dm_engine.rng import RNGService
from dm_engine.rules import Outcome, check_death_save_threshold, roll_death_save


def rest_participants(active_id, player_ids=None, kind="long", hit_dice=None):
    """Validate request shape before receipt lookup or any rest effects."""
    ids = [active_id] if player_ids is None else player_ids
    if (not isinstance(ids, list) or not ids
            or not all(isinstance(cid, str) and cid.strip() for cid in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Supply a nonempty party list of unique character IDs")
    if hit_dice is not None and (kind != "short" or not isinstance(hit_dice, dict)
            or set(hit_dice) - set(ids)
            or any(type(count) is not int or count < 0 for count in hit_dice.values())):
        raise ValueError("Invalid hit dice allocation")
    return ids


def rest_skip(row):
    if row.get("is_dead"):
        return "dead"
    if row.get("captured_by"):
        return "captured"
    if row.get("hp_current") == 0:
        return "stable at zero HP" if row.get("is_stable") else "downed and unstable"
    return None


def health(actor):
    if actor.is_dead:
        return "dead"
    if actor.hp_current:
        return "conscious"
    return "stable" if actor.is_stable else "downed"


def status(actor):
    return {"health":health(actor),"hp":actor.hp_current,"captured_by":actor.profile.get("captured_by"),
            "successes":actor.death_save_successes,"failures":actor.death_save_failures}


def reset(actor):
    actor.is_stable=False
    actor.death_save_successes=actor.death_save_failures=0


def check_threshold(actor):
    result = check_death_save_threshold(actor.death_save_successes,actor.death_save_failures)
    if result == Outcome.DEAD:
        actor.is_dead=True
        actor.death_save_failures=3
    elif result == Outcome.STABLE:
        reset(actor)
        actor.is_stable=True


def resolve(d, event_key, target_id, action, *, reason, helper_id=None, encounter_key=None,
            amount=None, captor_id=None):
    from dm_engine.encounter_director import STOP_CONDITIONS
    if not all(isinstance(s,str) and s.strip() for s in (event_key,target_id,reason,action)):
        raise ValueError("Event key, target, action and reason required")
    req=dict(target_id=target_id,action=action,reason=reason,helper_id=helper_id,
             encounter_key=encounter_key,amount=amount,captor_id=captor_id)
    receipts=d.gs.setdefault("survival_receipts",{})
    if event_key in receipts:
        saved=receipts[event_key]
        if saved["request"]!=req:
            raise ValueError("Survival key already used")
        return {**deepcopy(saved),"already_applied":True}
    if action not in {"death_save","stabilize","heal","injury","capture","rescue"}:
        raise ValueError("Unknown survival transition")
    active=[k for k,e in d.encounters.items() if e["state"]["status"]=="active"]
    if active != ([] if encounter_key is None else [encounter_key]):
        raise ValueError("Use the active encounter key")
    e=d.encounters.get(encounter_key)
    state=EncounterState.from_dict(e["state"]) if e else None
    participants={c.character_id:c for c in state.combatants} if state else {}
    def reachable(aid):
        actor=d.actor(aid)
        if state and aid not in participants:
            raise ValueError("Not in this encounter")
        if d.gs.get("active_dungeon"):
            dungeon,_,cell=d.dungeon()._current()
            if aid not in dungeon["party_ids"]+cell["enemy_ids"]:
                raise ValueError("Outside this room")
        elif actor.region_id!=d.region or actor.profile.get("dungeon_key"):
            raise ValueError("Outside the current scene")
        return actor
    def require_reach(other_id):
        from dm_engine.battlefield import distance
        field = e.get("battlefield") if e else None
        if field and distance(field, other_id, target_id) > 5:
            raise ValueError("Move within five feet before direct aid, rescue or capture")

    actor=reachable(target_id)
    if actor.is_dead or (actor.character_type=="npc" and actor.profile.get("kind")!="named"):
        raise ValueError("Requires a living PC or named actor")
    if (action=="heal") != (amount is not None) or (action=="capture") != (captor_id is not None):
        raise ValueError("Only healing takes an amount and only capture takes a captor")
    if (action in {"stabilize","rescue","heal"}) != (helper_id is not None):
        raise ValueError("Supply a helper only for stabilization, rescue or healing")
    receipt=dict(event_key=event_key,request=req,before=status(actor),already_applied=False)
    if helper_id:
        helper=reachable(helper_id)
        if helper_id==target_id or health(helper)!="conscious" or helper.profile.get("captured_by") or STOP_CONDITIONS.intersection(helper.conditions):
            raise ValueError("Requires a different conscious, free helper")
        if state:
            if state.current_combatant.character_id!=helper_id or participants[helper_id].side!=participants[target_id].side:
                raise ValueError("Requires the acting ally")
            require_reach(helper_id)
            key=f"{state.current_round}:{helper_id}"
            if e["turn_usage"].get(key,{}).get("count"):
                raise ValueError("Action already spent")
            e["turn_usage"][key]={"count":1,"mode":"single"}
    elif helper_id is not None:
        raise ValueError("Invalid helper")
    if action in {"stabilize","death_save","injury","heal"} and actor.hp_current!=0:
        raise ValueError("Target must be at zero HP")
    if action in {"stabilize","death_save"} and actor.is_stable:
        raise ValueError("Already stable")
    if action in {"stabilize","death_save"}:
        serial=d.gs.setdefault("survival_rolls",{})
        scope=f"{action}:{target_id}"
        index=serial.get(scope,0)
        stream=f"survival:{scope}:{index}"
        serial[scope]=index+1
        receipt["roll_index"]=index
    if action=="death_save":
        roll=RNGService(d.seed).roll_d20(stream)
        receipt["roll"]=roll
        if state:
            last=e.setdefault("death_save_rounds",{})
            if last.get(target_id)==state.current_round:
                raise ValueError("Death save already resolved this round")
            last[target_id]=state.current_round
        outcome,successes,failures=roll_death_save(roll)
        from dm_engine.dice_locks import mark
        mark(target_id,total=roll,modifiers={},dc=10,outcome=outcome,purpose="death save")
        actor.death_save_successes+=successes
        actor.death_save_failures+=failures
        if outcome==Outcome.CRITICAL_SUCCESS:
            actor.hp_current=1
            reset(actor)
        check_threshold(actor)
    elif action=="injury":
        if actor.is_stable:
            reset(actor)
        actor.death_save_failures+=1
        check_threshold(actor)
    elif action=="stabilize":
        result=roll_check(d, RNGService(d.seed), event_key, helper, "wisdom", "medicine",
                          False, False, False, 10, stream=stream)
        receipt.update(dc=10, total=result["total"], roll=result["kept"], rolls=result["rolls"],
                       modifier=result["modifier"], proficient=result["proficient"])
        if result["success"]:
            reset(actor)
            actor.is_stable=True
    elif action=="heal":
        if type(amount) is not int or not 1<=amount<=400:
            raise ValueError("Positive established recovery amount required")
        actor.hp_current=min(actor.hp_max,amount)
        reset(actor)
    elif action=="capture":
        if not isinstance(captor_id,str) or not captor_id.strip() or actor.profile.get("captured_by"):
            raise ValueError("Distinct available captor required")
        captor=reachable(captor_id)
        require_reach(captor_id)
        if (captor_id==target_id or health(captor)!="conscious" or captor.profile.get("captured_by")
                or STOP_CONDITIONS.intersection(captor.conditions)
                or state and participants[captor_id].is_defeated):
            raise ValueError("Captor must be conscious and free")
        if actor.hp_current and not {"restrained","unconscious"}.intersection(actor.conditions):
            raise ValueError("Capture requires a subdued target")
        if state and actor.hp_current:
            raise ValueError("Resolve nonlethal defeat before combat capture")
        actor.profile["captured_by"]=captor_id
    elif action=="rescue":
        if not actor.profile.get("captured_by") or actor.profile["captured_by"]==helper_id:
            raise ValueError("A different rescuer must free a captive")
        actor.profile.pop("captured_by")
        if e and e.get("exits",{}).get(target_id)=="capture":
            del e["exits"][target_id]
    if state and actor.hp_current and not actor.profile.get("captured_by"):
        participants[target_id].is_defeated=False
        e["state"]=state.to_dict()
    d._save_actor(actor)
    receipt["after"]=status(actor)
    if e:
        e["events"].append({"event_type":"survival","payload":deepcopy(receipt)})
    receipts[event_key]=deepcopy(receipt)
    return receipt
