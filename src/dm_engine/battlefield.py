"""Optional 120-foot pursuit lane. Coordinates and costs are in feet."""
from dm_engine.actor_factory import modifier
from dm_engine.rng import RNGService


def coordinate(value):
    return type(value) is int and 0 <= value <= 120 and value % 5 == 0


def deploy(e, state, actor_id, positions, difficult, cover, surprised):
    ids = {c.character_id for c in state.combatants}
    if (state.current_round != 1 or state.current_combatant.character_id != actor_id
            or e["turn_usage"] or e.get("bonus_usage") or e["turn_receipts"] or e.get("battlefield") or e.get("exits")):
        raise ValueError("Deploy once before the first action")
    if not isinstance(positions,dict) or set(positions)!=ids or not all(map(coordinate, positions.values())):
        raise ValueError("Assign all participants positions from 0 to 120 in five-foot steps")
    if not isinstance(surprised,list) or not all(isinstance(i,str) and i in ids for i in surprised):
        raise ValueError("Unknown surprised participant")
    if not isinstance(difficult,list) or not all(map(coordinate,difficult)):
        raise ValueError("Difficult terrain needs valid coordinates")
    if not isinstance(cover,dict) or any(str(i) not in {str(x) for x in range(0,121,5)}
                                         or grade not in ("half","three_quarters","total")
                                         for i,grade in cover.items()):
        raise ValueError("Invalid cover coordinate or grade")
    e["battlefield"]=dict(positions=dict(positions),difficult=list(difficult),cover={str(i):v for i,v in cover.items()},
                          surprised=list(surprised),movement={},reactions={},grapples={},dodge=[],help={})
    for i in surprised:
        for ledger in ("turn_usage","bonus_usage"):
            e.setdefault(ledger,{})[f"1:{i}"]={"mode":"surprise","count":1}


def distance(field,a,b):
    return abs(field["positions"][a]-field["positions"][b])


def defenses(e,actor,target,feet,attack):
    field=e.get("battlefield")
    if not field:
        return 0,False,False
    if distance(field,actor,target)!=feet:
        raise ValueError("Distance differs from committed positions")
    grade=field["cover"].get(str(field["positions"][target])) if feet else None
    if grade=="total":
        raise ValueError("Target behind total cover")
    helped=attack and field["help"].pop(actor,None) is not None
    return {None:0,"half":2,"three_quarters":5}[grade],target in field["dodge"],helped


def end_turn(e,state,departing):
    f=e.get("battlefield")
    if not f:
        return
    if departing in f["surprised"]:
        f["surprised"].remove(departing)
    if state.status=="active":
        current=state.current_combatant.character_id
        if current in f["dodge"]:
            f["dodge"].remove(current)
        f["help"]={a:b for a,b in f["help"].items() if b!=current}


def cleanup(e,state,director,stop_conditions):
    f=e.get("battlefield")
    if not f:
        return
    live={c.character_id for c in state.combatants if not c.is_defeated}
    f["grapples"]={a:b for a,b in f["grapples"].items() if a in live and b in live and distance(f,a,b)<=5}
    # A defeated helper has no future initiative slot to expire the benefit.
    f["help"] = {ally: helper for ally, helper in f["help"].items()
                 if ally in live and helper in live and state.status == "active"}
    # Losing speed or becoming incapacitated ends Dodge for the rest of its duration.
    f["dodge"] = [a for a in f["dodge"] if a in live and a not in f["grapples"]
                  and not (stop_conditions | {"restrained"}).intersection(director.actor(a).conditions)]



def opportunity_candidates(d,e,state,actor,dest):
    """Read-only candidates in the same order as the original reaction resolver."""
    from dm_engine.encounter_director import STOP_CONDITIONS
    f=e["battlefield"]
    turn=f"{state.current_round}:{actor.id}"
    if e["turn_usage"].get(turn,{}).get("mode")=="disengage":
        return []
    side=state.current_combatant.side
    candidates=[]
    for member in state.combatants:
        i=member.character_id
        if member.is_defeated or member.side==side or i in f["surprised"] or f["reactions"].get(i)==state.current_round:
            continue
        feet=distance(f,i,actor.id)
        if feet>5 or abs(f["positions"][i]-dest)<=5:
            continue
        guard=d.actor(i)
        if (STOP_CONDITIONS | {"blinded"}).intersection(guard.conditions) or guard.hp_current<=0:
            continue
        if feet and f["cover"].get(str(f["positions"][actor.id]))=="total":
            continue
        choices=[k for k,v in guard.actions.items() if v["resolution"]=="single_attack_roll"
                 and v["range_ft"]==5 and v.get("source")!="spell" and not v.get("slot_level")
                 and not v.get("uses_per_encounter") and not v.get("ammo_item_id")]
        if choices:
            candidates.append(dict(actor_id=i, side=member.side, distance_ft=feet,
                                   action_id=min(choices,key=lambda k:(k=="unarmed",k))))
    return candidates


def react(d,e,state,actor,dest,receipt, opportunity_policy=None):
    f=e["battlefield"]
    for candidate in opportunity_candidates(d,e,state,actor,dest):
        i=candidate["actor_id"]
        if opportunity_policy is not None and candidate["side"]=="pc":
            if i not in opportunity_policy:
                raise ValueError("Player opportunity attack requires an explicit decision")
            if not opportunity_policy[i]:
                continue
        f["reactions"][i]=state.current_round
        receipt["reaction"]=d.action(e["key"],f"opportunity:{state.current_round}:{i}",i,actor.id,candidate["action_id"],
                                     distance_ft=candidate["distance_ft"],_reaction=True)
        return

def maneuver(d,e,state,actor,action,target_id,destination,receipt,opportunity_policy=None):
    from dm_engine.encounter_director import STOP_CONDITIONS
    f=e.get("battlefield")
    if not f:
        raise ValueError("Deploy the battlefield first")
    a=actor.id
    if (state.current_combatant.character_id!=a or state.current_combatant.is_defeated or a in f["surprised"]
            or actor.hp_current<=0 or STOP_CONDITIONS.intersection(actor.conditions)):
        raise ValueError("Actor cannot maneuver now")
    key=f"{state.current_round}:{a}"
    usage=e["turn_usage"].get(key,{})
    if action=="move":
        start=f["positions"][a]
        if (not coordinate(destination) or destination==start or a in f["grapples"]
                or "restrained" in actor.conditions):
            raise ValueError("Invalid destination or immobilized actor")
        step=5 if destination>start else -5
        cost=sum(5+5*(x in f["difficult"])+5*("prone" in actor.conditions)
                 for x in range(start+step,destination+step,step))
        limit=actor.speed*(2 if usage.get("mode")=="dash" else 1)
        spent=f["movement"].get(key,0)+cost
        if spent>limit:
            raise ValueError("Movement budget exhausted")
        react(d,e,state,actor,destination,receipt,opportunity_policy)
        if receipt.get("reaction",{}).get("defeated"):
            receipt["interrupted"]=True
            return
        f["positions"][a]=destination
        f["movement"][key]=spent
        receipt.update(cost_ft=cost,remaining_ft=limit-spent,position=destination)
        return
    if usage.get("count"):
        raise ValueError("Action economy exhausted")
    if action in {"grapple","shove","escape","help","disarm_relic"}:
        target=next((c for c in state.combatants if c.character_id==target_id and not c.is_defeated),None)
        if (not target or target_id==a or (target.side==state.current_combatant.side)!=(action=="help")
                or distance(f,a,target_id)>5):
            raise ValueError("Reachable legal target required")
        if action=="help":
            f["help"][target_id]=a
        else:
            if action=="escape" and f["grapples"].get(a)!=target_id:
                raise ValueError("Not grappled by this target")
            if action=="grapple" and (target_id in f["grapples"] or a in f["grapples"].values()):
                raise ValueError("Grapple already occupied")
            foe=d.actor(target_id)
            if action=="disarm_relic":
                relic=foe.profile.get("relic_id")
                if not relic or relic not in foe.equipment or d.world.lookup("magic_item",relic).get("slot")!="hand":
                    relic=foe.profile.get("arm_id")
                if (actor.character_type!="pc" or not relic or relic not in foe.equipment
                        or d.world.lookup("magic_item",relic).get("slot")!="hand"):
                    raise ValueError("Choose a boss wielding a hand relic")
            rng=RNGService(d.seed)
            def contest(x,flex):
                scores=x.ability_scores
                stat=max(scores.strength,scores.dexterity) if flex else scores.strength
                return rng.roll_d20(f"contest:{state.id}:{key}:{x.id}"),modifier(stat)
            from dm_engine.dice_locks import mark
            left,right=contest(actor,action=="escape"),contest(foe,action!="escape")
            own,other=sum(left),sum(right)
            mark(actor.id,offset=1,total=own,dc=other+1,modifiers={"ability":left[1]},outcome="success" if own>other else "failure",purpose=action)
            mark(foe.id,total=other,dc=own,modifiers={"ability":right[1]},outcome="success" if other>=own else "failure",purpose=action)
            receipt.update(roll=own,opposed=other,success=own>other)
            if own>other:
                if action=="disarm_relic":
                    from dm_engine.workshops import disarm
                    receipt["recovered"]=disarm(d,actor,foe,relic)
                elif action=="escape":
                    del f["grapples"][a]
                elif action=="grapple":
                    f["grapples"][target_id]=a
                else:
                    pos=f["positions"][target_id]
                    f["positions"][target_id]=min(120,max(0,pos+(5 if pos>=f["positions"][a] else -5)))
                    receipt["position"]=f["positions"][target_id]
    elif action=="dodge":
        if a in f["grapples"] or "restrained" in actor.conditions:
            raise ValueError("Cannot dodge while immobilized")
        f["dodge"].append(a)
    elif action not in {"dash","disengage"}:
        raise ValueError("Unknown encounter tactic")
    e["turn_usage"][key]={"count":1,"mode":action}
