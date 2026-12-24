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


def award_record(row, amount, source, reason, key):
    if type(amount)is not int or amount<0:raise ValueError("XP must be a nonnegative integer")
    if not isinstance(reason,str) or not reason.strip():raise ValueError("XP reason required")
    tracker=initialize_xp(row)
    before=tracker["xp_total"];tracker["xp_total"]+=amount
    tracker["history"].append({"source":source,"category":source,"xp_gained":amount,"description":reason,"total_xp":tracker["xp_total"],"award_key":key})
    tracker=initialize_xp(row)
    return {"character_id":row["character_id"],"xp_before":before,"xp_total":tracker["xp_total"],"xp_gained":amount,
            "applied_level":row.get("character_level",1),"earned_level":tracker["level"],"pending_level_up":tracker["pending_level_up"]}


def victory_xp(campaign, encounter, actors):
    if "xp_award" in encounter:return encounter["xp_award"]
    if encounter["state"]["status"]!="completed" or not all(actors(i).hp_current==0 for i in encounter["enemy_ids"]):return None
    ids=encounter["party_ids"]
    total=encounter["estimated_total_xp"]
    # Equal participation award, including downed PCs who were members of
    # this encounter; no XP awarded on party defeat or disengagement.
    q,r=divmod(total,len(ids));rows={c["character_id"]:c for c in campaign["characters"]["roster"]}
    award={"encounter_key":encounter["key"],"total_xp":total,"party":[]}
    for j,id in enumerate(ids):
        award["party"].append(award_record(rows[id],q+(j<r),"combat",f"Victory: {encounter['key']}",f"combat:{encounter['key']}"))
    encounter["xp_award"]=award
    return award


def apply_choices(row,factory,region,campaign_id,*,ability_increases=None,subclass_id=None,learn_spells=None):
    tracker=initialize_xp(row);old_level=row.get("character_level",1);new_level=tracker["level"]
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
        for sid in learn_spells:
            spell=factory.world.lookup("spell",sid)
            if spell["level"] not in caps and spell["level"]!=0:raise ValueError("Spell level unavailable")
        existing=deepcopy(row.get("spells",[]));existing_ids={s if isinstance(s,str) else s.get("spell_id") if isinstance(s,dict) else None for s in existing}
        row["spells"]=existing+[s for s in dict.fromkeys(learn_spells) if s not in existing_ids]
    tracker=initialize_xp(row);tracker.update(pending_level_up=False,pending_level_up_from=0,subclass_selected=chosen,stat_increases_available=0,subclass_selection_available=False)
    return {"character_id":row["character_id"],"old_level":old_level,"new_level":new_level,"hp_gain":hp_gain,"hp_max":row["hp_max"],"ability_increases":changes,"subclass_id":chosen,"xp_total":tracker["xp_total"],"spell_slots":deepcopy(row["spell_slots"])}
