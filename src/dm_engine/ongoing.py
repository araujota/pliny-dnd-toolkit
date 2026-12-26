"""End-of-turn effects and concentration use the encounter's durable receipts."""
from dm_engine.actor_effects import damage, change_slot, DAMAGE_TYPES
from dm_engine.campaign_checks import roll_check
from dm_engine.rng import RNGService


def schedule(d,e,state,actor,event_key,request):
    from dm_engine.encounter_director import STOP_CONDITIONS
    live={c.character_id:c.side for c in state.combatants if not c.is_defeated}
    target=request["target_id"]
    amount=request["amount"]
    rounds=request["rounds"]
    kind=request["damage_type"]
    tier=request["slot_level"]
    if (actor.id not in live or target not in live or type(amount)!=int or not 1<=amount<=400
            or type(rounds)!=int or not 1<=rounds<=10 or kind not in DAMAGE_TYPES):
        raise ValueError("Require live participants, typed damage 1–400 and 1–10 rounds")
    effects=e.setdefault("ongoing",{})
    caster=None
    if request["action"]=="concentrate":
        key=f"{state.current_round}:{actor.id}"
        if (state.current_combatant.character_id!=actor.id or live[actor.id]==live[target]
                or actor.profile.get("wild_shape") or STOP_CONDITIONS.intersection(actor.conditions)
                or e["turn_usage"].get(key,{}).get("count") or type(tier)!=int or tier<1):
            raise ValueError("Use a free action and spell slot against an opponent")
        from dm_engine.battlefield import defenses, distance
        if e.get("battlefield"):
            defenses(e,actor.id,target,distance(e["battlefield"],actor.id,target),False)
        change_slot(actor,tier,-1)
        d._save_actor(actor)
        e["turn_usage"][key]=dict(count=1,mode="single")
        from dm_engine.regional_magic import release
        release(d.gs, actor.id)
        caster=actor.id
        for k in list(effects):
            if effects[k]["caster"]==caster:
                del effects[k]
    elif tier is not None or actor.id!=target:
        raise ValueError("A recurring hazard names the affected actor and spends no slot")
    effects[event_key]=dict(target=target,caster=caster,amount=amount,damage_type=kind,
                            remaining=rounds,boundary="target_turn_end")
    return dict(effects[event_key])


def check(d,e,actor,adjusted,key):
    links=[k for k,v in e.get("ongoing",{}).items() if v["caster"]==actor.id]
    regional = [k for k,v in d.gs.get("regional_effects", {}).items()
                if v["caster"] == actor.id and v["concentration"]]
    if not (links or regional) or not adjusted:
        return None
    result=roll_check(d,RNGService(d.seed),f"concentration:{e['key']}:{key}",actor,
                      "constitution",None,True,False,False,max(10,adjusted//2))
    if not actor.hp_current or not result["success"]:
        result["expired"]=links + regional
        for key in regional:
            del d.gs["regional_effects"][key]
        for k in links:
            del e["ongoing"][k]
    return result


def prune(d,e,state):
    from dm_engine.encounter_director import STOP_CONDITIONS
    live={c.character_id for c in state.combatants if not c.is_defeated}
    effects=e.get("ongoing",{})
    for k,v in list(effects.items()):
        caster=v["caster"]
        if (state.status!="active" or v["target"] not in live or
                caster and (caster not in live or STOP_CONDITIONS.intersection(d.actor(caster).conditions))):
            del effects[k]


def tick(d,e,engine,state,actor_id):
    effects=e.get("ongoing",{})
    results=[]
    for key in sorted(list(effects)):
        v=effects.get(key)
        if not v or v["target"]!=actor_id:
            continue
        actor=d.actor(actor_id)
        adjusted=damage(actor,v["amount"],v["damage_type"])
        save=check(d,e,actor,adjusted,f"tick:{state.current_round}:{key}")
        v["remaining"]-=1
        results.append(dict(effect_key=key,damage=adjusted,remaining=v["remaining"],concentration=save))
        if not v["remaining"]:
            effects.pop(key,None)
        d.resolve_defeat(actor,engine,state)
        d._save_actor(actor)
        if not actor.hp_current:
            break
    return results


def envenom(d,e,target,spec,stream):
    """One poison track per victim. Re-exposure refreshes without extra ticks."""
    if "poison" in target.immunities:
        return {"status":"immune"}
    save=roll_check(d,RNGService(d.seed),stream+":venom",target,"constitution",None,
                    True,False,False,spec["dc"])
    if save["success"]:
        return {"status":"saved","save":save}
    effects=e.setdefault("ongoing",{})
    key="venom:"+target.id
    prior=effects.get(key,{})
    effects[key]=dict(target=target.id,caster=None,damage_type="poison",boundary="target_turn_end",
                      amount=max(prior.get("amount",0),spec["damage"]),
                      remaining=max(prior.get("remaining",0),spec["rounds"]),kind="venom")
    return dict(status="refreshed" if prior else "applied",save=save,effect_key=key,
                remaining=effects[key]["remaining"],amount=effects[key]["amount"])


def treat(d,e,state,actor,target_id,accessible):
    from dm_engine.battlefield import distance
    from dm_engine.encounter_director import STOP_CONDITIONS
    member=state.current_combatant
    key=f"{state.current_round}:{actor.id}"
    victim=next((c for c in state.combatants if c.character_id==target_id),None)
    if (actor.id!=member.character_id or not victim or victim.side!=member.side or victim.is_defeated
            or actor.hp_current<=0 or STOP_CONDITIONS.intersection(actor.conditions)
            or e["turn_usage"].get(key,{}).get("count") or accessible is not True
            or e.get("battlefield") and distance(e["battlefield"],actor.id,target_id)>5):
        raise ValueError("A free action and an accessible nearby ally or self are required")
    effect="venom:"+target_id
    if effect not in e.get("ongoing",{}):
        raise ValueError("No active venom")
    result=roll_check(d,RNGService(d.seed),f"treat:{state.id}:{key}",actor,"wisdom","medicine",
                      False,False,False,10)
    e["turn_usage"][key]=dict(count=1,mode="single")
    if result["success"]:
        del e["ongoing"][effect]
    return result
