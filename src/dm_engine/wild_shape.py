"""One roster identity, with a temporary beast HP pool and physical profile."""
from copy import deepcopy
import json


ASPECTS={"fire":"fire","air":"lightning","earth":"acid","water":"cold"}

def policy(factory):
    return json.loads((factory.data/"rules/wild_shape.json").read_text())


def category(rules, cid, definition):
    if definition["type"] != "beast":
        return "excluded"
    if cid in rules["sacred"]:
        return "sacred"
    return "ordinary" if cid in rules["ordinary"] else "marvel"


def forms(factory, actor, row, region, *, include_excluded=False, min_cr=0, max_cr=None, movement=None):
    from dm_engine.encounter_director import STOP_CONDITIONS

    if type(include_excluded) is not bool:
        raise ValueError("include_excluded must be a boolean")
    factory.world.validate_filters(min_cr,max_cr,movement)
    rules = policy(factory)
    base = rules["classes"].get(actor.class_id, {})
    subclass_ok = "subclass" not in base or actor.subclass_id == base["subclass"]
    unlock_level = base.get("level") if subclass_ok else None
    available = unlock_level is not None and actor.level >= unlock_level
    cfg = base.get(actor.subclass_id,base)
    cap = max((cr for level,cr in cfg.get("cr",{}).items() if int(level)<=actor.level),default=0)
    remaining = rules["uses"] - row.get("shape_uses_spent", 0) if available else 0
    blocks = []
    if not base:
        blocks.append("class does not grant Wild Shape")
    elif not subclass_ok:
        blocks.append(f"requires subclass {base['subclass']}")
    elif not available:
        blocks.append(f"requires level {unlock_level}")
    if (actor.profile.get("captured_by") or actor.hp_current <= 0 or actor.is_dead
            or STOP_CONDITIONS.intersection(actor.conditions)):
        blocks.append("actor unavailable")
    can_revert = bool(row.get("wild_shape")) and not blocks
    if row.get("wild_shape"):
        blocks.append("already transformed")
    if available and remaining <= 0:
        blocks.append("uses exhausted")
    moon=actor.subclass_id=="circle_of_the_moon"
    choices = []
    for entry in factory.world.region_creatures(region,include_speculative=True):
        cid, creature = entry["creature_id"], entry["definition"]
        tag = category(rules, cid, creature)
        profile = creature["encounter_profile"]["variants"]["typical"]
        modes = profile["movement_modes"]
        reasons = blocks.copy()
        if movement and not modes.get(movement):
            reasons.append("missing "+movement+" movement")
        if entry["cr"]<min_cr or (max_cr is not None and entry["cr"]>max_cr):
            reasons.append("outside requested CR interval")
        if not creature.get("actions"):
            reasons.append("no typed actions")
        if tag != "ordinary":
            reasons.append(tag)
        if available and entry["cr"] > cap:
            reasons.append("CR exceeds limit")
        for mode in ("swim","fly"):
            if mode in modes and actor.level < rules[mode+"_level"]:
                reasons.append(mode+" locked")
        if include_excluded or not reasons:
            choices.append(dict(creature_id=cid,**factory.world.traits(cid,creature),
                                actions=sorted(creature["actions"]),hp=profile["hp"]+(actor.proficiency_bonus if moon and actor.level>=14 else 0),ac=profile["ac"]+int(moon and actor.level>=10),
                                reasons=reasons))
    return dict(aspects=ASPECTS.copy() if moon and actor.level>=10 else {},version=rules["version"], unlocked=available, max_cr=cap if available else 0,
                unlock_level=unlock_level, required_subclass=base.get("subclass"),
                effective_cr_limit=cap if available else None,
                cr_at_unlock=cfg["cr"][str(unlock_level)] if unlock_level is not None else None,
                movement_levels={mode: rules[mode + "_level"] for mode in ("swim", "fly")},
                form_restrictions=["no spellcasting", "revert before character export"]
                if row.get("wild_shape") else [],
                uses_remaining=remaining, activation_blocks=blocks, can_revert=can_revert,
                duration_rounds=max(1,actor.level//2)*600 if available else None,
                cost=cfg.get("cost") if available else None,
                features={k:v for lvl,features in cfg.get("features",{}).items()
                          if available and int(lvl)<=actor.level for k,v in features.items()},
                active=deepcopy(row.get("wild_shape")), forms=choices)


def project(factory, actor, row):
    form = row.get("wild_shape")
    if not form:
        return actor
    beast = factory.creature(actor.campaign_id,form["region"],form["creature_id"],"form",allow_nonhostile=True)
    actor.profile.update(wild_shape=deepcopy(form), creature_type="beast", base_hp=actor.hp_current,
                         base_max=actor.hp_max, movement_modes=beast.profile["movement_modes"])
    for field in ("strength","dexterity","constitution"):
        setattr(actor.ability_scores,field,getattr(beast.ability_scores,field))
    actor.profile["combat_traits"] = beast.profile["combat_traits"]
    actor.equipment = []
    actor.hp_current = form["hp"]
    actor.hp_max = beast.hp_max
    for field in ("ac","speed","actions","resistances","immunities","vulnerabilities","attacks_per_turn"):
        setattr(actor,field,getattr(beast,field))
    if actor.subclass_id=="circle_of_the_moon" and actor.level>=10:
        actor.ac+=1
        if actor.level>=14:actor.hp_max+=actor.proficiency_bonus
        if form.get("aspect") in ASPECTS:
            kind=ASPECTS[form["aspect"]]
            actor.resistances=list(dict.fromkeys([*actor.resistances,kind]))
            actor.profile["creature_type"]="elemental"
            for action in actor.actions.values():
                if action.get("damage_dice"):
                    action["damage_type"]=kind
                    if actor.level>=14:action["aspect_damage"]=2
    return actor


def tick(campaign, rounds, resting=()):
    """One combat round is six seconds. Resting PCs revert before recovery."""
    from dm_engine.regional_magic import elapse
    elapse(campaign["game_state"], rounds, resting)
    ended = []
    for row in campaign["characters"]["roster"]:
        shape = row.get("wild_shape")
        cid = row["character_id"]
        if shape:
            shape["remaining_rounds"] -= rounds
            if shape["remaining_rounds"] <= 0 or cid in resting:
                row.pop("wild_shape")
                ended.append(cid)
        if cid in resting and row.get("hp_current",0)>0 and not row.get("is_dead") and not row.get("captured_by"):
            row.pop("shape_uses_spent",None)
    from dm_engine.class_systems import elapse as tick_features
    tick_features(campaign["game_state"],rounds,{r["character_id"] for r in campaign["characters"]["roster"] if r["character_id"] in resting and r.get("hp_current",0)>0 and not r.get("is_dead") and not r.get("captured_by")})
    return ended


def transform(director, event_key, character_id, creature_id, encounter_key, aspect=None):
    from dm_engine.combat import EncounterState
    if not isinstance(event_key,str) or not event_key.strip():
        raise ValueError("Stable transformation key required")
    receipts = director.gs.setdefault("shape_receipts",{})
    request = dict(character_id=character_id,creature_id=creature_id,encounter_key=encounter_key)
    if aspect is not None:request["aspect"]=aspect
    if event_key in receipts:
        saved = receipts[event_key]
        if saved["request"]!=request:
            raise ValueError("Transformation key already used")
        return {**deepcopy(saved),"already_applied":True}
    row = director._pc(character_id)
    actor = director.actor(character_id)
    info = forms(director.factory,actor,row,director.region)
    if not info["unlocked"] or "actor unavailable" in info["activation_blocks"]:
        raise ValueError("Wild Shape unavailable to this actor")
    if aspect is not None and (not isinstance(aspect,str) or aspect not in info["aspects"] or creature_id is None):
        raise ValueError("Choose a listed elemental aspect at Moon level 10 or later")
    if creature_id is None:
        if not info["can_revert"]:
            raise ValueError("Not transformed")
        cost = "bonus"
    else:
        if info["activation_blocks"]:
            raise ValueError("Already transformed or uses exhausted")
        chosen = next((c for c in info["forms"] if c["creature_id"]==creature_id),None)
        if not chosen:
            raise ValueError("Not a legal known regional beast. Read wild_shape_forms.")
        cost = info["cost"]
    active = [k for k,e in director.encounters.items() if e["state"]["status"]=="active"]
    if active != ([] if encounter_key is None else [encounter_key]):
        raise ValueError("Supply the active encounter key")
    if director.gs.get("active_dungeon"):
        d,_,_ = director.dungeon()._current()
        if character_id not in d["party_ids"]:
            raise ValueError("Actor is not in this dungeon")
    if active:
        e = director.encounters[encounter_key]
        state = EncounterState.from_dict(e["state"])
        if state.current_combatant.character_id != character_id:
            raise ValueError("Only transform on your turn")
        key = f"{state.current_round}:{character_id}"
        usage = e.setdefault("bonus_usage",{}) if cost=="bonus" else e["turn_usage"]
        if usage.get(key,{}).get("count"):
            raise ValueError("Transformation action already spent")
        usage[key] = {"count":1,"mode":"single"}
    if creature_id is None:
        row.pop("wild_shape")
    else:
        row["shape_uses_spent"] = row.get("shape_uses_spent",0)+1
        from dm_engine.regional_magic import release
        release(director.gs, character_id)
        row["wild_shape"] = dict(version=info["version"],creature_id=creature_id,region=director.region,
                                 remaining_rounds=info["duration_rounds"],hp=chosen["hp"])
        if aspect:row["wild_shape"]["aspect"]=aspect
    after = director.actor(character_id)
    result = dict(event_key=event_key,request=request,already_applied=False,cost=cost,
                  hp_before=actor.hp_current,hp_after=after.hp_current,base_hp=row["hp_current"],
                  form=deepcopy(row.get("wild_shape")),actions=sorted(after.actions),
                  uses_remaining=info["uses_remaining"]-int(creature_id is not None))
    receipts[event_key] = deepcopy(result)
    return result
