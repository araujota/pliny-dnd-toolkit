"""Headless deterministic full fights, using the same campaign director as CLI.

Smoke/stress, not an optimization or proof of game balance: a deliberately
simple strategy and caller-adjudicated 5-foot range are held constant.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from dm_engine.actor_factory import ActorFactory
from dm_engine.encounter_director import EncounterDirector

FACTORY=ActorFactory(ROOT/"data")


def fight(region, level, difficulty, seed):
    cid=f"stress:{region}:{level}:{difficulty}:{seed}"
    heroes=[]
    for i,cls in enumerate(("miles","pontifex","sagittarius")):
        a=FACTORY.generate_named(cid,region,f"pc-{i}",seed=seed,level=level,class_id=cls)
        heroes.append({"character_id":a.id,"character_name":a.name,"character_level":a.level,
                       "character_class":a.class_id,"character_race":a.race_id,"character_subclass":a.subclass_id,
                       "ability_scores":a.ability_scores.to_dict(),"equipment":a.equipment,"inventory":a.inventory,
                       "spells":a.known_spells,"hp_max":a.hp_max,"hp_current":a.hp_current,"ac":a.ac})
    c={"campaign_id":cid,"settings":{"rules_version":"2.0.0-pliny","starting_region":region},
       "game_state":{"master_seed":seed,"current_region":region},
       "characters":{"roster":heroes,"active_character_id":heroes[0]["character_id"]}}
    d=EncounterDirector(c,ROOT/"data")
    if difficulty=="boss":
        e=d.boss("fight",player_ids=[p["character_id"] for p in heroes])
    else:
        e=d.start("fight",player_ids=[p["character_id"] for p in heroes],difficulty=difficulty)
    for step in range(600):
        row=d.encounters["fight"];state=row["state"]
        if state["status"]=="completed":
            return ("party_win" if all(d.actor(id).hp_current==0 for id in row["enemy_ids"]) else "party_loss",
                    state["current_round"],row["estimated_total_xp"]/row["budget"])
        cur=state["combatants"][state["current_turn_index"]]["character_id"]
        actor=d.actor(cur);side=row["party_ids"] if cur in row["party_ids"] else row["enemy_ids"]
        opposing=row["enemy_ids"] if cur in row["party_ids"] else row["party_ids"]
        # Prefer legal direct damage; if low HP, try an available self-heal;
        # use typed actions only, no hand-written HP changes or fudged rolls.
        for j in range(actor.attacks_per_turn):
            alive=[d.actor(id) for id in opposing if d.actor(id).hp_current>0]
            if not alive:break
            target=min(alive,key=lambda a:a.hp_current)
            options=[]
            for aid,spec in actor.actions.items():
                if spec.get("source")!="weapon" and j:continue
                if spec["resolution"] in ("healing","temporary_hp"):
                    if j or actor.hp_current>actor.hp_max/3 or spec.get("target_filter"):continue
                    target_id=actor.id
                else:target_id=target.id
                if spec.get("slot_level") and actor.spell_slots.get(spec["slot_level"],(0,0))[0]<=0:continue
                weight=2 if spec.get("source")=="spell" and spec["resolution"] not in ("healing","temporary_hp") else 3 if target_id==actor.id else 1
                options.append((weight,aid,spec,target_id))
            for _,aid,spec,target_id in sorted(options, key=lambda x:(-x[0],x[1])):
                try:
                    d.action("fight",f"{step}:{j}",cur,target_id,aid,distance_ft=0 if target_id==actor.id else min(5,spec["range_ft"]))
                    break
                except ValueError:
                    # Out-of-ammo, limited-use or blocked action is normal; pass
                    # if no other legal action. The invariants are tested separately.
                    continue
            actor=d.actor(cur)
            if d.encounters["fight"]["state"]["status"]=="completed":break
        s=d.encounters["fight"]["state"]
        if s["status"]=="active":
            d.advance("fight",f"turn-{step}",actor_id=cur,round_no=s["current_round"])
    return ("timeout",state["current_round"],row["estimated_total_xp"]/row["budget"])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--seeds",type=int,default=2)
    parser.add_argument("--all-levels",action="store_true")
    parser.add_argument("--boss-only",action="store_true")
    args=parser.parse_args()
    results=defaultdict(list)
    for region in FACTORY.world.ids("region"):
        for level in range(1,21) if args.all_levels else ((5,10,15) if args.boss_only else (1,5,10,15)):
            for diff in (("boss",) if args.boss_only else ("easy","hard")):
                for seed in range(args.seeds):
                    results[(level,diff)].append(fight(region,level,diff,seed+79))
    total=0
    for key,vals in sorted(results.items()):
        total+=len(vals)
        print(key,len(vals),dict(Counter(x[0] for x in vals)),"median_rounds",statistics.median(x[1] for x in vals),"median_budget_used",round(statistics.median(x[2] for x in vals),3))
    print("TOTAL",total)
    return 1 if any(x[0]=="timeout" for vals in results.values() for x in vals) else 0

if __name__=="__main__":
    raise SystemExit(main())
