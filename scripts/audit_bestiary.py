"""Deterministic diversity gate and per-creature evidence ledger. No campaign access."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from dm_engine.creature_combat import INSTINCTS, RIDERS
from dm_engine.world_danger import BUDGET, FLOORS
from bisect import bisect_left

RANKS = ("lesser", "typical", "greater")


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def groups(index):
    return [sorted(ids) for _,ids in sorted(index.items()) if len(ids)>1]


def action_shape(action):
    # Exclude labels, damage type, exact distances, dice, DC and other numeric tuning.
    return canonical([action["resolution"],action.get("save_ability"),
                      action["range_ft"]>10,action.get("target_count",1)>1,
                      bool(action.get("uses_per_encounter")),bool(action.get("venom")),
                      action.get("impact"),action.get("condition_on_failure"),
                      bool(action.get("half_on_save")),bool(action.get("cone"))])


def audit(creatures):
    indexes = {n:defaultdict(list) for n in (*RANKS,"actions","tactics","variants","raw_actions")}
    errors, rows, features = [], {}, {}
    instincts, impacts, tiers = Counter(), Counter(), Counter()
    for key, c in sorted(creatures.items()):
        p, moves = c["encounter_profile"], c["actions"]
        t = p.get("combat_traits", {})
        def require(condition, reason):
            if not condition:
                errors.append(f"{key}: {reason}")
        require(isinstance(c.get("source_refs"),list) and any(isinstance(r,str) and r.strip() for r in c.get("source_refs",[]))
                and t.get("basis","").strip(), "missing source or adaptation")
        instinct=t.get("instinct")
        require(instinct in INSTINCTS, "unknown or missing instinct")
        require(instinct!="siege" or any(a["range_ft"]>=15 for a in moves.values()),"unreachable siege trigger")
        require(t.get("attacks") in {1,2,3} and
                (t.get("attacks")==1 or any(a["resolution"]=="single_attack_roll" for a in moves.values())),
                "invalid attack economy")
        require(set(p["attack_ids"])==set(moves),"stale attack index")
        require(t.get("phase") in RIDERS | {None,"carapace","flurry"},"unknown phase")
        require(not t.get("signature") or t["signature"] in moves,"unknown signature")
        instincts[instinct]+=1
        for rank in RANKS:
            v = p["variants"][rank]
            indexes[rank][canonical([v[x] for x in ("hp","ac","speed","ability_scores")])].append(key)
        v=p["variants"]["typical"]
        tier=max(min(7,bisect_left(BUDGET,v["xp"])+1),FLOORS.get(key,1))
        tiers[tier]+=1
        indexes["variants"][canonical(v)].append(key)
        raw=sorted(canonical({k:x for k,x in a.items() if k not in {"name","adaptation_note"}}) for a in moves.values())
        indexes["raw_actions"][canonical(raw)].append(key)
        shapes=sorted(action_shape(a) for a in moves.values())
        indexes["actions"][canonical(shapes)].append(key)
        shape=[shapes,instinct,t.get("attacks"),t.get("phase"),t.get("interrupts")]
        indexes["tactics"][canonical(shape)].append(key)
        effects={a["impact"] for a in moves.values() if a.get("impact")}
        require(bool(effects) and effects<=RIDERS,"missing or undefined impact")
        impacts.update(effects)
        require(len(set(shapes))>=2,"creature lacks a tactical alternative")
        for action in moves.values():
            require(action.get("target_count",1)==1 or action["resolution"]=="saving_throw","illegal volley")
        if tier==7:
            require(bool(t.get("survives")) and
                    set(t["survives"])<{"attacks","legendary","phase","lair","resolves"},
                    "missing or invalid response to part loss")
            sig=t.get("signature")
            profile=c.get("action_profile",{})
            require(t.get("part") and t.get("counter") and t.get("phase") and t.get("resolves")
                    and t.get("attacks",0)>1 and len(set(shapes))>=3,"incomplete apex mechanics")
            require(profile.get("recharge_abilities",{}).get(sig)=="5-6","missing signature recharge")
            for kind in ("legendary","lair"):
                options=t.get("interrupts",{}).get(kind,[])
                require(options and len(options)<=len(profile.get(kind+"_actions",[]))
                        and set(options)<=RIDERS|{"ward"},"missing or unreachable "+kind)
        # Binary gameplay features for reproducible nearest-neighbor review.
        bits={"trigger:"+str(instinct),"attacks:"+str(t.get("attacks"))}
        bits.update("action:"+s for s in shapes)
        bits.update("impact:"+x for x in effects)
        bits.update("mode:"+m for m in v["movement_modes"])
        bits.update(kind+":"+x for kind in ("immunities","resistances","vulnerabilities") for x in p["defenses"][kind])
        bits.update(kind+":"+x for kind,items in t.get("interrupts",{}).items() for x in items)
        if t.get("phase"):
            bits.add("phase:"+t["phase"])
        features[key]=bits
        rows[key]=dict(tier=tier,regions=c["region_ids"],source=c.get("source_refs",[]),
                       adaptation=t.get("basis"),instinct=instinct,impacts=sorted(effects),
                       actions=sorted(moves),phase=t.get("phase"),hp=v["hp"],ac=v["ac"])
    for key,f in features.items():
        if len(features)>1:
            dist,peer=min((1-len(f & g)/len(f | g),other) for other,g in features.items() if other!=key)
            rows[key].update(nearest=peer,jaccard_distance=round(dist,4))
            if dist<.1:
                errors.append(f"near-identical combat features: {key}, {peer}")
    for axis in (*RANKS,"raw_actions","tactics"):
        for group in groups(indexes[axis]):
            errors.append(f"duplicate {axis}: "+", ".join(group))
    if len(impacts)<18 or len(instincts)<12:
        errors.append("insufficient variety of active effects or attack triggers")
    if len(indexes["actions"]) < .75*len(creatures):
        errors.append("less than 75% distinct action shapes without passive traits")
    for name,counts,cap in [("instinct",instincts,.20),("impact",impacts,.20)]:
        for feature,n in counts.items():
            if n>len(creatures)*cap:
                errors.append(f"{name} {feature} exceeds {cap:.0%} coverage")
    return dict(count=len(rows),actions=sum(len(r["actions"]) for r in rows.values()),
                distinct={k:len(i) for k,i in indexes.items()},
                collisions={k:groups(i) for k,i in indexes.items()},
                tiers=dict(tiers),instincts=dict(instincts),impacts=dict(impacts),errors=errors,creatures=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=ROOT/"data/world/natural_history.json")
    parser.add_argument("--json",action="store_true")
    args=parser.parse_args()
    report=audit(json.loads(args.input.read_text())["creatures"])
    if not args.json:
        report={key:value for key,value in report.items() if key not in ("creatures","collisions")}
    print(json.dumps(report,indent=2,ensure_ascii=False))
    sys.exit(int(bool(report["errors"])))
