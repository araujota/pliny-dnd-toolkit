"""Transactional ability checks and pursuits using the shared rules and named streams."""
from copy import deepcopy

from dm_engine.actor_factory import ABILITIES, modifier
from dm_engine.campaign_progression import award_record
from dm_engine.progression import CheckAward, load_progression_data
from dm_engine.rng import RNGService
from dm_engine.rules import apply_advantage, resolve_ability_check, resolve_saving_throw

SKILLS = {
    "strength": {"athletics"},
    "dexterity": {"acrobatics","sleight_of_hand","stealth"},
    "constitution": set(),
    "intelligence": {"arcana","history","investigation","nature","religion"},
    "wisdom": {"animal_handling","insight","medicine","perception","survival"},
    "charisma": {"deception","intimidation","performance","persuasion"},
}
SAVES = {
    "miles": ("strength","constitution"), "auctor": ("strength","constitution"),
    "monachus": ("strength","dexterity"), "sagittarius": ("strength","dexterity"),
    "custos": ("dexterity","intelligence"), "auctor_bardus": ("dexterity","charisma"),
    "pontifex": ("wisdom","charisma"), "augur": ("wisdom","charisma"),
    "rerum_investigator": ("intelligence","wisdom"), "augeo": ("intelligence","wisdom"),
    "alchemist": ("constitution","intelligence"), "artifex": ("constitution","intelligence"),
    "mercator": ("intelligence","charisma"), "colonus": ("constitution","wisdom"),
}


def participant(d, actor_id):
    from dm_engine.encounter_director import STOP_CONDITIONS
    actor = d.actor(actor_id)
    if actor.hp_current<=0 or actor.is_dead or actor.profile.get("captured_by") or STOP_CONDITIONS.intersection(actor.conditions):
        raise ValueError("Unavailable participant")
    if actor.region_id != d.region:
        raise ValueError("Participant outside the region")
    if d.gs.get("active_dungeon"):
        site,_,cell = d.dungeon()._current()
        if actor_id not in site["party_ids"] + cell["enemy_ids"]:
            raise ValueError("Participant outside current room")
    elif actor.profile.get("dungeon_key"):
        raise ValueError("Dungeon participant outside current room")
    return actor


def roll_check(d, rng, key, actor, ability, skill, save, adv, disadv, dc, context=None, *, stream=None):
    if ability not in ABILITIES or (skill is not None and (save or skill not in SKILLS[ability])):
        raise ValueError("Select the skill's governing ability or use an unskilled save")
    skills = d._pc(actor.id).get("skills",[]) if actor.character_type=="pc" else actor.profile.get("skills",[])
    proficient = ability in SAVES.get(actor.class_id,()) if save else bool(skill and skill in skills)
    if not save and {"poisoned","frightened"}.intersection(actor.conditions):
        disadv=True
    bonded={i["item_id"] for i in actor.inventory if i.get("attuned")} if not actor.profile.get("wild_shape") else set()
    if "emerald_of_vitality" in bonded and ((save and ability=="constitution") or skill=="medicine"):
        adv=True
    ring="ring_of_avidius_cursed" in bonded
    if ring and save and ability=="wisdom" and context=="part_with_gold":
        disadv=True
    item_bonus=2 if ring and context=="acquire_wealth" and skill=="persuasion" else 0
    if skill and not save and not actor.profile.get("wild_shape"):
        for item in actor.inventory:
            key_id=item.get("item_id")
            if (item.get("attuned") and item.get("charges",0)>0 and key_id in actor.equipment
                    and key_id in d.world.ids("magic_item") and d.world.lookup("magic_item",key_id).get("skill")==skill):
                item_bonus+=1
                break
    if stream is None:
        stream=f"check:{key}:{actor.id}"
    draw_count=2 if adv!=disadv else 1
    rolls=tuple(rng.roll_d20(stream) for _ in range(draw_count))
    from dm_engine.class_systems import check_bonus
    rolls,extra,used=check_bonus(d.gs,actor.id,skill,save,rolls)
    kept=apply_advantage(rolls,adv)
    training=actor.profile.get("training",{})
    if skill and skill==training.get("discipline"):
        used["discipline"]=1+(actor.level-1)//8
        extra+=used["discipline"]
    if training.get("specialty")=="vigilance" and skill in ("insight","perception"):
        extra+=2
        used["vigilance"]=2
    if training.get("specialty")=="endurance" and save and ability=="constitution":
        extra+=2
        used["endurance"]=2
    bonus=modifier(getattr(actor.ability_scores,ability))
    result=(resolve_saving_throw if save else resolve_ability_check)(
        rolls,bonus+item_bonus+extra,dc,proficient,actor.proficiency_bonus,adv)
    from dm_engine.dice_locks import mark
    mark(actor.id,count=draw_count,effective_faces=rolls,total=result.total,dc=dc,outcome=result.outcome,
         advantage=("advantage" if adv else "disadvantage") if draw_count>1 else "normal",
         modifiers=dict(ability=bonus,item=item_bonus,proficiency=actor.proficiency_bonus if proficient else 0,techniques=extra),
         purpose=skill or ability)
    return dict(actor_id=actor.id,ability=ability,skill=skill,proficient=proficient,
                proficiency_bonus=actor.proficiency_bonus if proficient else 0,ability_modifier=bonus,
                modifier=result.modifier,item_bonus=item_bonus,rolls=list(rolls),kept=kept,total=result.total,dc=dc,
                success=result.total>=dc,stream=stream,**({"techniques":used} if used else {}))


def resolve(d, check_key, actor_ids, ability, *, reason, dc=None, skill=None, save=False,
            advantage=False, disadvantage=False, opponent_ids=None, opposing_ability=None,
            opposing_skill=None, impact=None, consequences=None, chase_key=None, context=None, capture_on_loss=False):
    if context not in (None,"part_with_gold","acquire_wealth"):
        raise ValueError("Unknown check context")
    if not all(isinstance(k,str) and k.strip() for k in (check_key,reason)):
        raise ValueError("Check key and reason required")
    if not all(type(v) is bool for v in (save,advantage,disadvantage)):
        raise ValueError("Use boolean advantage, disadvantage and save")
    if opponent_ids is None:
        opponent_ids=[]
    if not isinstance(actor_ids,list) or not actor_ids or not isinstance(opponent_ids,list):
        raise ValueError("Provide ordered lists of actor IDs")
    ids=actor_ids+opponent_ids
    if not all(isinstance(i,str) and i for i in ids) or len(set(ids))!=len(ids) or len(ids)>24:
        raise ValueError("Use 1–24 distinct participants")
    if opponent_ids:
        if dc is not None or save or not opposing_ability:
            raise ValueError("Opposed checks use the opposing ability instead of a fixed DC")
    elif type(dc) is not int or not 1<=dc<=40 or opposing_ability or opposing_skill:
        raise ValueError("Choose DC 1–40 or an opposed check")
    if impact is not None and impact not in load_progression_data()["xp_awards"]["checks"]["scaling"]:
        raise ValueError("Unknown check impact")
    if consequences is None:
        consequences={}
    if not isinstance(consequences,dict) or set(consequences)-{"success","failure","tie"}:
        raise ValueError("Use success, failure or tie flag maps")
    for branch in consequences.values():
        if not isinstance(branch,dict) or any(not isinstance(k,str) or not k.strip() or type(v) is not bool for k,v in branch.items()):
            raise ValueError("Only named boolean story flags are supported")
    req=dict(actor_ids=actor_ids,ability=ability,reason=reason,dc=dc,skill=skill,save=save,
             advantage=advantage,disadvantage=disadvantage,opponent_ids=opponent_ids,
             opposing_ability=opposing_ability,opposing_skill=opposing_skill,impact=impact,
             consequences=consequences,chase_key=chase_key,context=context)
    if type(capture_on_loss)!=bool or capture_on_loss and not chase_key:
        raise ValueError("Capture stakes require a chase")
    if capture_on_loss:
        req["capture_on_loss"]=True
    receipts=d.gs.setdefault("check_receipts",{})
    if check_key in receipts:
        saved=receipts[check_key]
        if saved["request"]!=req:
            raise ValueError("Check key already used for another decision")
        return {**deepcopy(saved),"already_applied":True}
    if any(e["state"]["status"]=="active" for e in d.encounters.values()):
        raise ValueError("Use a combat action during active combat")
    if chase_key is not None:
        if not isinstance(chase_key,str) or not chase_key.strip() or not opponent_ids:
            raise ValueError("A chase requires a stable key and opposing participants")
        from dm_engine.custody import scene
        chase=d.gs.setdefault("chases",{}).setdefault(chase_key,dict(
            scene=scene(d),capture_on_loss=capture_on_loss,max_steps=12,tie_policy="escape",
            fugitives=actor_ids,pursuers=opponent_ids,progress=0,steps=0,status="active"))
        if chase["status"]!="active" or (chase["fugitives"],chase["pursuers"])!=(actor_ids,opponent_ids):
            raise ValueError("Chase finished or participants changed")
        if chase.get("scene",scene(d))!=scene(d) or chase.get("capture_on_loss",False)!=capture_on_loss:
            raise ValueError("Chase scene or stakes changed")
    actors={i:participant(d,i) for i in ids}
    if capture_on_loss and (any(actors[i].character_type!="pc" for i in actor_ids)
                            or actors[opponent_ids[0]].profile.get("kind")!="named"):
        raise ValueError("Capture requires PC fugitives and a named lead pursuer")
    rng=RNGService(d.seed)
    opposing=[roll_check(d,rng,check_key,actors[i],opposing_ability,opposing_skill,False,False,False,0)
              for i in opponent_ids]
    required=(len(actor_ids)+1)//2
    if opposing:
        # Each side needs at least half its participants. Compare the weakest
        # qualifying total, so both sides use the same threshold for a draw.
        defense=sorted((r["total"] for r in opposing),reverse=True)[(len(opposing)-1)//2]
        dc=defense+1
    rolls=[roll_check(d,rng,check_key,actors[i],ability,skill,save,advantage,disadvantage,dc,context)
           for i in actor_ids]
    score=sorted((r["total"] for r in rolls),reverse=True)[required-1]
    for r in opposing:
        r.update(dc=score+1,success=r["total"]>score)
    outcome="success" if score>=dc else "tie" if opposing and score==defense else "failure"
    flags=consequences.get(outcome,{})
    d.gs.setdefault("world_flags",{}).update(flags)
    results=dict(request=deepcopy(req),check_key=check_key,required=required,rolls=rolls,
                 opposition=opposing,outcome=outcome,flags=flags,awards=[],already_applied=False)
    if impact and outcome=="success":
        for i,r in enumerate(rolls):
            if not r["success"] or actors[r["actor_id"]].character_type!="pc":
                continue
            xp=CheckAward(dc,r["kept"],r["modifier"],r["kept"]==20,r["kept"]==1,
                          len(rolls)>1,i==0,impact).calculate()
            results["awards"].append(award_record(d._pc(r["actor_id"]),xp.total_xp,"check",reason,"check:"+check_key,outcome_key=check_key))
    if chase_key is not None:
        chase["progress"]+={"success":1,"tie":0,"failure":-1}[outcome]
        chase["steps"]+=1
        if abs(chase["progress"])>=3 or chase["steps"]>=chase.get("max_steps",12):
            chase["status"]="escaped" if chase["progress"]>=0 else "intercepted"
            if capture_on_loss and chase["status"]=="intercepted":
                chase.update(status="captured",captured_by=opponent_ids[0])
                for i in actor_ids:
                    actors[i].profile["captured_by"]=opponent_ids[0]
                    d._save_actor(actors[i])
        results["chase"]=deepcopy(chase)
    receipts[check_key]=deepcopy(results)
    return results


def _check_times(campaign, selected):
    """Recover original commit order without projecting surrounding turn data."""
    times = {}
    if not selected:
        return times
    for turn in campaign.get("turn_receipts", {}).values():
        revision = turn.get("revision")
        if type(revision) is not int or not 0 < revision <= campaign.get("revision", 0):
            continue
        for index, (op, result) in enumerate(zip(turn.get("operations", ()), turn.get("results", ()))):
            if op.get("method") != "resolve_check" or not isinstance(result, dict):
                continue
            args = op.get("args", [])
            key = args[0] if args else op.get("kwargs", {}).get("check_key")
            if (not isinstance(key, str) or key not in selected or result.get("already_applied")
                    or result != selected[key]):
                continue
            stamp = revision, index
            times[key] = min(stamp, times.get(key, stamp))
    return times


def history(campaign, character_id, query, *, cursor=None):
    """Project one PC's committed rolls without sibling operations or hidden branches."""
    from dm_engine.campaign_recall import words, _position, _continuation

    if not any(pc["character_id"] == character_id for pc in campaign["characters"]["roster"]):
        raise ValueError("Specify a roster character")
    if not isinstance(query, str) or len(query) > 512 or not (terms := words(query)):
        raise ValueError("Supply check terms up to 512 characters")
    scope = terms | {f"check-history-v2:{character_id}"}
    offset = _position(campaign, scope, cursor)
    matches = []
    sealed = {
        r["check_key"] for r in campaign.get("continuity", {}).get("rolls", {}).values()
        if r["visibility"] == "host_until_reveal" or r["hide_dc"]
    }
    for key, receipt in campaign["game_state"].get("check_receipts", {}).items():
        if key in sealed:
            continue
        request = receipt["request"]
        roll = next((r for r in receipt["rolls"] if r["actor_id"] == character_id), None)
        if roll is None:
            continue
        text = " ".join((key, request["reason"], roll["ability"], roll["skill"] or "",
                         "save" if request["save"] else "check", request.get("chase_key") or ""))
        hits = terms & words(text)
        if hits:
            matches.append((len(hits), key, receipt, roll))
    times = _check_times(campaign, {key: receipt for _, key, receipt, _ in matches})

    def rank(match):
        hits, key, _, _ = match
        revision, index = times.get(key, (0, 0))
        return -hits, -revision, -index, key

    matches.sort(key=rank)
    result = dict(character_id=character_id, checks=[])
    for _, key, receipt, roll in matches[offset:offset + 5]:
        entry = dict(check_key=key, reason=receipt["request"]["reason"],
                     save=receipt["request"]["save"], outcome=receipt["outcome"],
                     roll={k: deepcopy(v) for k, v in roll.items() if k != "stream"},
                     xp_gained=sum(a["xp_gained"] for a in receipt["awards"]
                                   if a["character_id"] == character_id))
        if key in times:
            entry["committed_revision"] = times[key][0]
        if "chase" in receipt:
            entry["chase"] = {k: receipt["chase"][k] for k in ("status", "steps", "progress")}
        result["checks"].append(entry)
    if offset + 5 < len(matches):
        result["next_cursor"] = _continuation(campaign, scope, offset + 5)
    return result
