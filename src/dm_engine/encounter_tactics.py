"""Reinforcements retain actor identity and enter at their next initiative slot."""
from copy import deepcopy

from dm_engine.actor_factory import modifier
from dm_engine.combat import CombatantState
from dm_engine.rng import RNGService


def reinforce(d, e, state, actor, adjacent_to, accessible):
    members = {c.character_id: c for c in state.combatants}
    anchor = members.get(adjacent_to)
    if accessible is not True or not anchor or anchor.is_defeated:
        raise ValueError("Establish an accessible approach beside a live participant")
    if actor.id in members or len(e["enemy_ids"]) >= 12:
        raise ValueError("Duplicate participant or encounter at capacity")
    if (actor.character_type != "npc" or actor.region_id != e["region_id"] or actor.hp_current <= 0
            or actor.is_dead or actor.profile.get("surrendered") or actor.profile.get("captured_by") or actor.id in d.claims):
        raise ValueError("Unavailable reinforcement")
    if e.get("dungeon_key"):
        site, _, cell = d.dungeon()._current(e["dungeon_key"])
        source_id = actor.profile.get("dungeon_cell")
        if (actor.profile.get("dungeon_key") != site["key"] or source_id not in cell["links"]
                or cell["id"] != e["dungeon_cell"] or actor.profile.get("dungeon_boss")):
            raise ValueError("Reinforcements must come from an adjacent room in this dungeon")
        source = site["cells"][source_id]
        if source["status"] != "unresolved" or actor.id not in source["enemy_ids"]:
            raise ValueError("Reinforcement already engaged or inaccessible")
        plan = next(x for x in source["planned_enemies"] if x["id"] == actor.id)
        source["planned_enemies"].remove(plan)
        cell["planned_enemies"].append(plan)
        source["estimated_xp"] -= plan["xp"]
        cell["estimated_xp"] += plan["xp"]
        source["enemy_ids"].remove(actor.id)
        if not source["enemy_ids"]:
            source.update(status="cleared", encounter_key=None)
        cell["enemy_ids"].append(actor.id)
        actor.profile["dungeon_cell"] = cell["id"]
        d._save_actor(actor)
    elif (actor.profile.get("dungeon_key") or actor.profile.get("kind") != "named"
          or actor.profile.get("location_id") not in (None, e.get("location_id"))):
        raise ValueError("Use a local named opponent")
    current = state.current_combatant
    roll = RNGService(d.seed).roll_initiative(f"join:{state.id}:{actor.id}", 1)[0]
    slot = CombatantState(actor.id, roll, modifier(actor.ability_scores.dexterity), actor.hp_current, side="npc")
    state.combatants.append(slot)
    state.combatants.sort(key=lambda c: (c.initiative+c.dex_modifier, c.initiative), reverse=True)
    state.current_turn_index = state.combatants.index(current)
    e["enemy_ids"].append(actor.id)
    xp = actor.profile.get("xp", actor.profile.get("estimated_xp", 0))
    e["estimated_total_xp"] += xp
    e["estimated_named_xp" if actor.profile.get("kind") == "named" else "creature_xp"] += xp
    return dict(initiative=roll, first_round=state.current_round + int(state.combatants.index(slot) < state.current_turn_index))


def tactic(d, key, event_key, actor_id, action, *, reason, adjacent_to=None, accessible=False,
           target_id=None, destination=None, positions=None, difficult=None, cover=None, surprised=None,
           amount=None, damage_type=None, rounds=None, slot_level=None, opportunity_policy=None):
    e = d.encounters[key]
    if not all(isinstance(x,str) and x.strip() for x in (event_key, actor_id, reason)):
        raise ValueError("Stable event key, actor and reason required")
    request = dict(actor_id=actor_id, action=action, reason=reason, adjacent_to=adjacent_to, accessible=accessible,
                   target_id=target_id,destination=destination,positions=positions,difficult=difficult,cover=cover,surprised=surprised,
                   amount=amount,damage_type=damage_type,rounds=rounds,slot_level=slot_level)
    if opportunity_policy is not None:
        if (action not in ("move", "retreat") or not isinstance(opportunity_policy, dict)
                or any(i not in e["party_ids"] or type(v) is not bool for i,v in opportunity_policy.items())):
            raise ValueError("Opportunity policy must identify player decisions for the movement")
        request["opportunity_policy"] = deepcopy(opportunity_policy)
    ledger = e.setdefault("tactic_receipts", {})
    if event_key in ledger:
        if ledger[event_key]["request"] != request:
            raise ValueError("Conflicting tactical event")
        return {**deepcopy(ledger[event_key]), "already_applied":True}
    engine = d._engine(e)
    state = engine.load_encounter(e["state"]["id"])
    if state.status != "active" or d.region != e["region_id"]:
        raise ValueError("Active local encounter required")
    from dm_engine.action_profiles import close_windows
    close_windows(state)
    actor = d.actor(actor_id)
    receipt = dict(request=request, already_applied=False)
    from dm_engine.battlefield import deploy, maneuver, react
    field=e.get("battlefield")
    if event_key.startswith(("venom:", "impact:")):
        raise ValueError("Reserved venom or impact effect key")
    if action == "counter_marvel":
        from dm_engine.campaign_checks import participant
        participant(d, actor_id)
        key_for_turn = f"{state.current_round}:{actor_id}"
        live = {c.character_id for c in state.combatants if not c.is_defeated}
        if (actor_id not in e["party_ids"] or actor_id != state.current_combatant.character_id
                or target_id not in e["enemy_ids"] or target_id not in live or accessible is not True
                or e["turn_usage"].get(key_for_turn, {}).get("count")
                or actor_id in (field or {}).get("surprised", [])):
            raise ValueError("Establish the counter, a live opponent and a free turn action")
        opponent = d.actor(target_id)
        counter = opponent.profile.get("narrator_only_abilities", {}).get("counterplay")
        traits = opponent.profile.get("combat_traits", {})
        counter = traits.get("counter") or counter
        if not counter:
            raise ValueError("No authored counter for this opponent")
        signatures = [k for k, v in opponent.actions.items() if v.get("uses_per_encounter")==1]
        if traits.get("signature"):
            signatures = [traits["signature"]]
        if len(signatures) != 1:
            raise ValueError("No unique signature")
        use_key = f"{target_id}:{signatures[0]}"
        if traits.get("part"):
            if target_id in e.get("broken_parts",{}):
                raise ValueError("Part already broken")
            if field and abs(field["positions"][actor_id]-field["positions"][target_id])>5:
                raise ValueError("Reach the part first")
            e.setdefault("broken_parts",{})[target_id]=receipt["broken_part"]=traits["part"]
            e.setdefault("part_hp",{})[target_id]=0
            receipt["survives"]=traits.get("survives",[])
            for k,v in list(e.get("ongoing",{}).items()):
                if v.get("owner")==target_id:
                    del e["ongoing"][k]
        elif e["action_uses"].get(use_key):
            raise ValueError("Signature already spent or prevented")
        e["action_uses"][use_key] = 1
        e["turn_usage"][key_for_turn] = dict(count=1, mode="single")
        receipt.update(prevented=signatures[0], counterplay=counter)
    elif action=="treat_venom":
        from dm_engine.ongoing import treat
        receipt["medicine"]=treat(d,e,state,actor,target_id,accessible)
    elif action in {"concentrate","recurring_hazard"}:
        from dm_engine.ongoing import schedule
        receipt["effect"]=schedule(d,e,state,actor,event_key,request)
    elif action=="deploy":
        deploy(e,state,actor_id,positions,[] if difficult is None else difficult,
               {} if cover is None else cover,[] if surprised is None else surprised)
    elif action == "join":
        receipt.update(reinforce(d, e, state, actor, adjacent_to, accessible))
        if field:
            field["positions"][actor_id]=field["positions"][adjacent_to]
    elif action in {"morale","surrender"}:
        from dm_engine.encounter_director import STOP_CONDITIONS
        if (state.current_combatant.character_id != actor_id or state.current_combatant.side!="npc"
                or state.current_combatant.is_defeated or STOP_CONDITIONS.intersection(actor.conditions)
                or actor_id in e.get("battlefield",{}).get("surprised",[])):
            raise ValueError("Only a conscious opponent may yield on its turn")
        yielding=True
        if action=="morale":
            from dm_engine.campaign_checks import roll_check
            morale=e.setdefault("morale",{})
            if actor_id in morale or actor.hp_current*2>actor.hp_max:
                raise ValueError("Check morale once when at or below half health")
            result=roll_check(d,RNGService(d.seed),f"morale:{state.id}",actor,"wisdom",None,True,False,False,10)
            morale[actor_id]=receipt["morale"]=result
            yielding=not result["success"]
        if yielding:
            actor.profile["surrendered"]=key
            d._save_actor(actor)
            e.setdefault("exits",{})[actor_id]="surrender"
            receipt["outcome"]="surrender"
            engine.mark_defeated(state.id,actor_id)
            if state.status=="active":
                d.advance_after_exit(e,engine,state)
    elif action == "retreat":
        if state.current_combatant.character_id != actor_id or state.current_combatant.is_defeated:
            raise ValueError("Retreat on the actor's turn")
        if e.get("dungeon_key") and actor_id in e["party_ids"]:
            raise ValueError("Use party retreat in a dungeon")
        if field:
            from dm_engine.encounter_director import STOP_CONDITIONS
            if (actor_id in field["surprised"] or actor_id in field["grapples"]
                    or (STOP_CONDITIONS | {"restrained"}).intersection(actor.conditions)
                    or field["positions"][actor_id] not in (0,120)):
                raise ValueError("Reach a boundary free of restraints before retreating")
            react(d,e,state,actor,-10 if field["positions"][actor_id]==0 else 130,receipt,opportunity_policy)
            if receipt.get("reaction",{}).get("defeated"):
                receipt.update(interrupted=True,encounter_status=e["state"]["status"])
                ledger[event_key]=deepcopy(receipt)
                return receipt
        e.setdefault("exits", {})[actor_id] = action
        engine.mark_defeated(state.id, actor_id)
        if state.status == "active":
            d.advance_after_exit(e, engine, state)
    else:
        maneuver(d,e,state,actor,action,target_id,destination,receipt,opportunity_policy)
        if receipt.get("interrupted"):
            receipt["encounter_status"]=e["state"]["status"]
            ledger[event_key]=deepcopy(receipt)
            return receipt
    d.settle(e, state, receipt)
    ledger[event_key] = deepcopy(receipt)
    return receipt
