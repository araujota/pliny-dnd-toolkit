"""Canonical roster-backed XP and explicit level-up decisions.

Existing tracker histories and XP totals are preserved. Earned level and
applied class level are intentionally distinct until the player accepts the
level-up choices. Automatic victory awards use a durable encounter receipt.
"""
from copy import deepcopy
from dm_engine.progression import XPTracker, XPAward, load_progression_data


def initialize_xp(row):
    table=load_progression_data()["xp_thresholds"]
    level=row.get("character_level",1)
    tracker=row.get("xp_tracker")
    if tracker is None:
        # Preserve historical top-level XP when present; otherwise a prebuilt
        # level-N character begins at the threshold, not zero XP.
        total=next((row[k] for k in ("xp_total","experience_points","xp") if type(row.get(k)) is int and row[k]>=0),table[f"level_{level}"])
        tracker={"character_id":row["character_id"],"xp_total":total,"level":level,"history":[]}
    elif not isinstance(tracker,dict):raise ValueError("Invalid existing XP tracker")
    tracker=deepcopy(tracker);tracker.setdefault("character_id",row["character_id"]);tracker.setdefault("history",[])
    if tracker["character_id"]!=row["character_id"]:raise ValueError("XP tracker belongs to another character")
    total=tracker.get("xp_total",0)
    if type(total)is not int or total<0:raise ValueError("Invalid existing XP total")
    earned=max(level,*[int(k.split('_')[1]) for k,v in table.items() if v<=total])
    # No invented XP or level downgrade in an inconsistent old save. Preserve
    # its history and applied level; the mismatch is inspectable.
    tracker.update(xp_total=total,level=earned,pending_level_up=earned>level,
                   pending_level_up_from=level if earned>level else 0)
    tracker.setdefault("subclass_selected",row.get("character_subclass"))
    row["xp_tracker"]=tracker
    return tracker


def award_record(row, amount, source, reason, key, *, outcome_key=None):
    if type(amount)is not int or amount<0:raise ValueError("XP must be a nonnegative integer")
    if not isinstance(reason,str) or not reason.strip():raise ValueError("XP reason required")
    tracker=initialize_xp(row)
    origin=key if outcome_key is None else outcome_key
    if not isinstance(origin,str) or not origin.strip():
        raise ValueError("Stable outcome ID required")
    for history in tracker["history"]:
        prior=history.get("outcome_key",history.get("award_key"))
        if prior in {origin,key} or history.get("award_key") in {origin,key}:
            raise ValueError("Outcome already rewarded for this character")
    before=tracker["xp_total"];tracker["xp_total"]+=amount
    tracker["history"].append({"source":source,"category":source,"xp_gained":amount,"description":reason,"total_xp":tracker["xp_total"],"award_key":key,"outcome_key":origin})
    tracker=initialize_xp(row)
    return {"character_id":row["character_id"],"xp_before":before,"xp_total":tracker["xp_total"],"xp_gained":amount,
            "applied_level":row.get("character_level",1),"earned_level":tracker["level"],"pending_level_up":tracker["pending_level_up"]}


def victory_xp(campaign, encounter, actors):
    if "xp_award" in encounter:return encounter["xp_award"]
    if encounter["state"]["status"]!="completed":
        return None
    exits=encounter.get("exits",{})
    if not any(c["side"]=="pc" and not c["is_defeated"] for c in encounter["state"]["combatants"]):
        return None
    opponents=[i for i in encounter["enemy_ids"] if exits.get(i)!="retreat"]
    if not opponents or any(actors(i).hp_current and exits.get(i)!="surrender" for i in opponents):
        return None
    ids=[i for i in encounter["party_ids"] if exits.get(i)!="retreat"]
    total=encounter["estimated_total_xp"]
    for i in encounter["enemy_ids"]:
        if exits.get(i)=="retreat":
            profile=actors(i).profile
            total-=profile.get("xp",profile.get("estimated_xp",0))
    # Equal participation award, including downed PCs who were members of
    # this encounter; no XP awarded on party defeat or disengagement.
    q,r=divmod(total,len(ids));rows={c["character_id"]:c for c in campaign["characters"]["roster"]}
    award={"encounter_key":encounter["key"],"total_xp":total,"party":[]}
    for j,id in enumerate(ids):
        award["party"].append(award_record(rows[id],q+(j<r),"combat",f"Victory: {encounter['key']}",f"combat:{encounter['key']}",outcome_key=encounter["key"]))
    encounter["xp_award"]=award
    return award


def _newly_allowed_conflicts(factory, actor, entries, subclass_id, level):
    """Compare original positions, including legacy aliases and repeated entries."""
    from dm_engine.player_spells import assess

    current = assess(factory, actor.class_id, actor.subclass_id, actor.level, entries)
    if not current["conflicts"]:
        return []
    proposed = assess(factory, actor.class_id, subclass_id, level, entries)
    withheld = {item["index"] for item in proposed["conflicts"]}
    return [item["spell"] for item in current["conflicts"] if item["index"] not in withheld]


def apply_choices(row,factory,region,campaign_id,*,ability_increases=None,subclass_id=None,learn_spells=None):
    tracker=initialize_xp(row);old_level=row.get("character_level",1);new_level=min(old_level+1,tracker["level"])
    if new_level<=old_level:raise ValueError("No pending level-up")
    old=factory.player(campaign_id,row,region)
    class_id=old.class_id
    stats=deepcopy(row["ability_scores"])
    changes=ability_increases if ability_increases is not None else {}
    unlocks=factory.progression["leveling_rules"]["stat_increase_levels"]
    required=2*sum(old_level<i<=new_level for i in unlocks)
    if not isinstance(changes,dict) or set(changes)-set(stats) or any(type(v)is not int or v<0 for v in changes.values()) or sum(changes.values())!=required:
        raise ValueError(f"Allocate exactly {required} ability-score increase points")
    for k,v in changes.items():
        if stats[k]+v>20:raise ValueError("Ability score cannot exceed 20")
        stats[k]+=v
    subs=factory.world.lookup("subclass",class_id)
    eligible=[s for s in subs if factory.subclass_unlock(class_id,s)<=new_level]
    chosen=row.get("character_subclass")
    if chosen and subclass_id is not None and chosen!=subclass_id:raise ValueError("Cannot replace existing subclass during level-up")
    if not chosen and eligible:
        if subclass_id not in eligible:raise ValueError(f"Choose an eligible subclass: {eligible}")
        chosen=subclass_id
    elif subclass_id is not None and subclass_id not in eligible:raise ValueError("Subclass not unlocked")
    disputed = _newly_allowed_conflicts(factory, old, row.get("spells", []), chosen, new_level)
    if disputed:
        raise ValueError(f"Level-up would activate disputed spells {disputed}. "
                         "Review character_review and confirm correct_spells before advancing.")
    row["character_level"]=new_level;row["ability_scores"]=stats
    if chosen:row["character_subclass"]=chosen
    new=factory.player(campaign_id,row,region)
    from dm_engine.actor_factory import modifier
    delta_levels=new_level-old_level
    hp_gain=delta_levels*max(1,new.hit_dice_size//2+1+modifier(stats["constitution"])) + old_level*(modifier(stats["constitution"])-modifier(old.ability_scores.constitution))
    row["hp_max"]=max(1,old.hp_max+hp_gain)
    row["hp_current"]=0 if old.hp_current==0 else min(row["hp_max"],max(1,old.hp_current+hp_gain))
    row["hit_dice_max"]=new_level;row["hit_dice_current"]=min(new_level,old.hit_dice_current+delta_levels)
    # Preserve already-spent slots, adding only new capacity.
    caps=factory.slot_table(new_level,factory.build_config(class_id,chosen)["casting"])
    row["spell_slots"]={str(k):[max(0,m-(old.spell_slots.get(k,(0,0))[1]-old.spell_slots.get(k,(0,0))[0])),m] for k,(_,m) in caps.items()}
    if learn_spells is not None:
        if not isinstance(learn_spells,list) or any(not isinstance(s,str) for s in learn_spells):raise ValueError("Spell choices must be IDs")
        from dm_engine.player_spells import assess
        review = assess(factory, class_id, chosen, new_level, row.get("spells", []) + learn_spells, strict=True)
        row["spells"] = review["known"]
    tracker=initialize_xp(row)
    tracker.update(subclass_selected=chosen,stat_increases_available=0,subclass_selection_available=False)
    return {"character_id":row["character_id"],"old_level":old_level,"new_level":new_level,"hp_gain":hp_gain,"hp_current":row["hp_current"],"pending_level_up":tracker["pending_level_up"],"hp_max":row["hp_max"],"ability_increases":changes,"subclass_id":chosen,"xp_total":tracker["xp_total"],"spell_slots":deepcopy(row["spell_slots"])}


def advancement(row, factory, region, campaign_id):
    """Read one pending decision without materializing XP on the persisted sheet."""
    from dm_engine.player_spells import assess
    actor=factory.player(campaign_id,row,region)
    tracker=initialize_xp(deepcopy(row))
    next_level=min(20,actor.level+1)
    rules=load_progression_data()
    needed=max(0,rules["xp_thresholds"][f"level_{next_level}"]-tracker["xp_total"])
    eligible=list(range(actor.level+1,tracker["level"]+1))
    result=dict(character_id=actor.id,level=actor.level,xp=tracker["xp_total"],
                remaining_xp=needed,eligible_levels=eligible,next_level=eligible[0] if eligible else None,
                required=[],choices=[],ability_points=0)
    from dm_engine.mastery import decisions,records
    result["training_choices"]=decisions(factory,actor.class_id,actor.subclass_id,actor.level)
    for key in row.get("training",{}):result["training_choices"].pop(key,None)
    if not eligible:
        return result
    if next_level in rules["leveling_rules"]["stat_increase_levels"]:
        result["ability_points"]=2
        result["required"].append("ability_increases")
    available=[s for s in factory.world.lookup("subclass",actor.class_id)
               if factory.subclass_unlock(actor.class_id,s)<=next_level]
    if available and not actor.subclass_id:
        result["required"].append("subclass_id")
    for sub in ([actor.subclass_id] if actor.subclass_id else available or [None]):
        entries = row.get("spells", [])
        proposed = assess(factory, actor.class_id, sub, next_level, entries)
        spells = {key: proposed[key] for key in ("version", "eligible", "granted", "cantrips", "leveled")}
        disputed = _newly_allowed_conflicts(factory, actor, entries, sub, next_level)
        if disputed:
            spells["requires_correction"] = disputed
        spells["known"] = actor.known_spells

        def bucket(spell):
            return "leveled" if factory.world.lookup("spell", spell)["level"] else "cantrips"

        remaining = {kind: proposed[kind] for kind in ("cantrips", "leveled")}
        for spell in set(proposed["known"]) - set(proposed["granted"]):
            remaining[bucket(spell)] -= 1
        spells["remaining"] = remaining
        spells["optional_new"] = [spell for spell in proposed["eligible"]
                                  if spell not in proposed["known"] and remaining[bucket(spell)] > 0]
        features=factory._class_features(actor.class_id,sub,next_level)
        result["choices"].append(dict(subclass_id=sub,spells=spells,
            milestones=[x for x in records(factory,actor.class_id,sub,next_level) if x["level"]==next_level],
            new_features=[x for x in features if x not in actor.features]))
    return result


def scene_award(campaign,row,outcome_key,category,reason):
    from dm_engine.progression import NarrativeAward, MilestoneAward
    if not isinstance(outcome_key,str) or not outcome_key.strip():
        raise ValueError("Stable scene outcome required")
    tables=load_progression_data()["xp_awards"]
    if category in tables["narrative"]["scaling"]:
        award=NarrativeAward(category).calculate()
    elif category in tables["milestones"]["scaling"]:
        award=MilestoneAward(category).calculate()
    else:
        raise ValueError("Unknown narrative or milestone category")
    receipts=campaign.setdefault("scene_receipts",{}).setdefault(outcome_key,{})
    cid=row["character_id"]
    if cid in receipts:
        saved=receipts[cid]
        if saved["category"]!=category or saved["reason"]!=reason:
            raise ValueError("Scene already rewarded differently")
        return {**deepcopy(saved),"already_applied":True}
    result=award_record(row,award.total_xp,award.source,reason,outcome_key)
    result.update(category=category,reason=reason,outcome_key=outcome_key,already_applied=False)
    receipts[cid]=deepcopy(result)
    return result
