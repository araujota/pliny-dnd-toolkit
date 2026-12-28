"""Exercise real actions on procedurally generated connected maps.

Deliberately simple combat strategy, 5-ft assumed range, finite short rests
when the party is injured, longer rests by physically exiting when depleted,
no manual HP adjustment. Party losses are measured outcomes, not errors. Reload the JSON
snapshot after every cleared room. Not a D&D balance proof.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from dm_engine.actor_factory import ActorFactory
from dm_engine.encounter_director import EncounterDirector

FACTORY=ActorFactory(ROOT/"data")

def sample_campaign(region,level,seed,party_size=3):
    cid=f"dungeon-stress:{region}:{level}:{seed}"
    heroes=[]
    for i in range(party_size):
        cls=("miles","pontifex","sagittarius")[i%3]
        a=FACTORY.generate_named(cid,region,f"pc-{i}",seed=seed,level=level,class_id=cls)
        heroes.append({"character_id":a.id,"character_name":a.name,"character_level":a.level,
            "character_class":a.class_id,"character_race":a.race_id,"character_subclass":a.subclass_id,
            "ability_scores":a.ability_scores.to_dict(),"equipment":a.equipment,"inventory":a.inventory,
            "spells":a.known_spells,"hp_max":a.hp_max,"hp_current":a.hp_current,"ac":a.ac})
    return {"campaign_id":cid,"settings":{"rules_version":"2.0.0-pliny","starting_region":region},
        "game_state":{"master_seed":seed,"current_region":region},
        "characters":{"roster":heroes,"active_character_id":heroes[0]["character_id"]}},[p["character_id"] for p in heroes]

def fight(d,key,*,counter=False):
    from dm_engine.creature_combat import attacks, broken, traits, enabled
    for step in range(600):
        row=d.encounters[key];state=row["state"]
        if state["status"]=="completed":
            return "win" if all(d.actor(id).hp_current==0 for id in row["enemy_ids"]) else "loss"
        for owner,profile in state["profiles"].items():
            monster=d.actor(owner)
            if not traits(monster).get("interrupts"):
                continue
            for kind in ("legendary","lair"):
                window=profile.get(kind+"_window")
                if not window or not enabled(row,monster,kind):continue
                if kind=="legendary" and window["after"] not in row["party_ids"]:continue
                try:
                    d.profile_option(key,f"{kind}-{owner}-{step}",owner,kind,0)
                except ValueError as exc:
                    if not any(x in str(exc) for x in ("Insufficient","Incapacitated","living departing")): raise
        cur=state["combatants"][state["current_turn_index"]]["character_id"]
        actor=d.actor(cur)
        opposing=row["enemy_ids"] if cur in row["party_ids"] else row["party_ids"]
        if counter and cur in row["party_ids"]:
            for enemy in row["enemy_ids"]:
                foe=d.actor(enemy)
                if traits(foe).get("part") and not broken(row,foe) and foe.hp_current:
                    try:
                        d.tactic(key,f"break-{step}",cur,"counter_marvel",target_id=enemy,
                                 accessible=True,reason=traits(foe)["counter"])
                    except ValueError:
                        pass
                    break
        for j in range(attacks(row,actor)):
            alive=[d.actor(id) for id in opposing if d.actor(id).hp_current>0]
            if not alive:break
            target=min(alive,key=lambda a:a.hp_current)
            options=[]
            for aid,spec in actor.actions.items():
                if j and spec.get("source")!="weapon" and not (spec.get("source")=="creature" and spec["resolution"]=="single_attack_roll"):continue
                if spec["resolution"] in ("healing","temporary_hp"):
                    if j or spec.get("target_filter"):continue
                    allies=[d.actor(i) for i in (row["party_ids"] if cur in row["party_ids"] else row["enemy_ids"])]
                    allies=[a for a in allies if 0<a.hp_current<a.hp_max*.45]
                    if spec.get("range_ft")==0 or spec["resolution"]=="temporary_hp":
                        allies=[a for a in allies if a.id==actor.id]
                    if not allies:continue
                    target_id=min(allies,key=lambda a:a.hp_current/a.hp_max).id
                else:target_id=target.id
                if spec.get("slot_level") and actor.spell_slots.get(spec["slot_level"],(0,0))[0]<=0:continue
                weight=3 if spec["resolution"] in ("healing","temporary_hp") else 2 if spec.get("source")=="spell" else 1
                if aid==traits(actor).get("signature"):weight=4
                options.append((weight,aid,spec,target_id))
            for _,aid,spec,target_id in sorted(options,key=lambda x:(-x[0],x[1])):
                try:
                    kwargs={}
                    if spec.get("source")=="creature" and spec.get("target_count",1)>1:
                        others=[a.id for a in alive if a.id!=target_id]
                        kwargs["additional_targets"]={uid:5 for uid in others[:spec["target_count"]-1]}
                    d.action(key,f"{step}:{j}",cur,target_id,aid,distance_ft=0 if target_id==actor.id else min(5,spec["range_ft"]),**kwargs)
                    break
                except ValueError:continue
            actor=d.actor(cur)
            if d.encounters[key]["state"]["status"]=="completed":break
        s=d.encounters[key]["state"]
        if s["status"]=="active":d.advance(key,f"turn-{step}",actor_id=cur,round_no=s["current_round"])
    return "timeout"

def run(region,size,level,seed):
    c,ids=sample_campaign(region,level,seed)
    d=EncounterDirector(c,ROOT/"data")
    a=d.dungeon().generate("test",type_id=region+"_dungeon",size=size,player_ids=ids)
    d.dungeon().enter("test")
    graph={k:v["links"] for k,v in a["cells"].items()}
    visited=set();fights=0;claims=0;moves=0;outcome="complete";expeditions=1;last_long_rest=0
    def path(source,target):
        queue=[(source,[])];seen={source}
        for node,steps in queue:
            if node==target:return steps
            for n in graph[node]:
                if n not in seen and n in visited:
                    seen.add(n);queue.append((n,steps+[n]))
        raise AssertionError("no explored path")
    def visit(cell):
        nonlocal d,fights,claims,moves,outcome,expeditions,last_long_rest
        visited.add(cell)
        here=d.dungeon().look()["current_cell"]
        assert here["id"]==cell
        if here["enemy_ids"] and here["status"]!="cleared":
            e=d.dungeon().fight("test",int(cell));fights+=1
            result=fight(d,e["key"])
            if result!="win":
                outcome=result
                return False
            assert d.dungeon().look()["current_cell"]["status"]=="cleared"
            member=next(i for i in ids if d.actor(i).hp_current>0)
            for enemy in e["enemy_ids"]:
                d.enemy_loot(e["key"],enemy,member,accessible_remains=True)
        for bid in here["container_ids"]:
            member=next(i for i in ids if d.actor(i).hp_current>0)
            r=d.dungeon().claim("test",bid,member,accessible=True)
            assert r["rarity"]==a["containers"][bid]["rarity"]
            assert d.dungeon().claim("test",bid,member,accessible=True)["already_claimed"]
            claims+=1
        if any(0<d.actor(i).hp_current<d.actor(i).hp_max*.7 and d.actor(i).hit_dice_current for i in ids):
            d.dungeon().rest("test",f"rest:{cell}")
        # Long maps are expeditions, not necessarily a one-sitting gauntlet.
        # Return by real links if the living party is depleted or after two
        # fights. Nothing in the dungeon is respawned or re-rolled.
        if size=="large" and cell!="1" and fights>last_long_rest and (
            fights-last_long_rest>=2 or any(0<d.actor(i).hp_current<d.actor(i).hp_max*.7 for i in ids)):
            for n in path(cell,"1"):
                moves+=1;d.dungeon().move(f"move-{moves}",n)
            d.dungeon().exit()
            d.dungeon().rest("test",f"camp:{expeditions}",kind="long")
            expeditions+=1;last_long_rest=fights
            d.dungeon().enter("test")
            for n in path("1",cell):
                moves+=1;d.dungeon().move(f"move-{moves}",n)
        # Reload after every entered room, not just after combat.
        d=EncounterDirector(json.loads(json.dumps(d.campaign)),ROOT/"data")
        assert d.dungeon().look()["current_cell"]["id"]==cell
        for neighbor in graph[cell]:
            if neighbor not in visited:
                moves+=1;d.dungeon().move(f"move-{moves}",neighbor)
                if not visit(neighbor):return False
                moves+=1;d.dungeon().move(f"move-{moves}",cell)
        return True
    if visit("1"):
        assert len(visited)==a["cell_count"] and fights==sum(bool(c["enemy_ids"]) for c in a["cells"].values())
        assert claims==len(a["containers"])
        d.dungeon().exit()
    return {"outcome":outcome,"visited":len(visited),"size":a["cell_count"],"fights":fights,"claims":claims,"moves":moves,"expeditions":expeditions}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--seeds",type=int,default=1)
    parser.add_argument("--world-danger", action="store_true", help="Rotate levels 1–20 through all sizes in every region")
    args=parser.parse_args();results=defaultdict(list)
    for i,region in enumerate(FACTORY.world.ids("region")):
        trials=(("small",5),("large",10))
        if args.world_danger:
            trials=[(size,1+(i+7*j)%20) for j,size in enumerate(("small","medium","large"))]
        for size,level in trials:
            for seed in range(79,79+args.seeds):
                result=run(region,size,level,seed)
                results[(size,level)].append(result)
                print(region,size,level,result,flush=True)
    for pair,rows in results.items():
        print("SUMMARY",pair,len(rows),dict(Counter(r["outcome"] for r in rows)),
              "fights",sum(r["fights"] for r in rows),"opened",sum(r["claims"] for r in rows),
              "moves",sum(r["moves"] for r in rows),"expeditions",sum(r["expeditions"] for r in rows),"median explored",round(statistics.median(r["visited"]/r["size"] for r in rows),3))
    return 1 if any(r["outcome"]=="timeout" for rows in results.values() for r in rows) else 0
if __name__=="__main__": raise SystemExit(main())
