"""Apex trials with matched seeds, four heroes and real campaign turns."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json

from stress_procedural_dungeons import ROOT, EncounterDirector, sample_campaign, fight

DATA=json.loads((ROOT/"data/world/natural_history.json").read_text())["creatures"]


def run(cid):
    creature=DATA[cid]
    results=Counter()
    for level in (12,16,20):
        for counter in (False,True):
            for rank in ("lesser","typical","greater"):
                campaign,ids=sample_campaign(creature["region_ids"][0],level,79,4)
                d=EncounterDirector(campaign,ROOT/"data")
                row=d.start("test",creature_specs=[dict(creature_id=cid,rank=rank)],
                            player_ids=ids,allow_nonhostile=True,action_profiles=True,lair_miles={cid:0})
                outcome=fight(d,"test",counter=counter)
                assert outcome!="timeout", (cid,level,rank)
                restored=EncounterDirector(json.loads(json.dumps(d.campaign)),ROOT/"data")
                assert restored.inspect("test")["state"]["status"]=="completed"
                results[level,counter,outcome]+=1
    return results


if __name__=="__main__":
    ids=[k for k,v in DATA.items() if v["encounter_profile"]["combat_traits"].get("part")]
    totals=Counter()
    with ProcessPoolExecutor(4) as pool:
        for cid,result in zip(ids,pool.map(run,ids)):
            totals.update(result)
            print(cid, sum(totals.values()), dict(totals),flush=True)
