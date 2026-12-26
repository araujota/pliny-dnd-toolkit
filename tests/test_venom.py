import json
import pytest
from test_regional_combat import new_campaign,EncounterDirector,DATA,advance_to
from dm_engine.ongoing import envenom


def bite(cid,seed):
    c=new_campaign("aegyptus",8,seed)
    d=EncounterDirector(c,DATA)
    i=d.start("bite",creature_specs=[dict(creature_id=cid)],allow_nonhostile=True)["enemy_ids"][0]
    advance_to(d,"bite",i)
    args=("bite","hit",i,"hero",next(iter(d.actor(i).actions)))
    r=d.action(*args,distance_ft=5)
    restored=EncounterDirector(json.loads(json.dumps(c)),DATA)
    assert restored.action(*args,distance_ft=5)["already_applied"]
    return restored,r


@pytest.mark.parametrize("cid,seed,amount",[("cerastes",15,2),("amphisbaena",10,3)])
def test_delayed_bite_expiry_replay(cid,seed,amount):
    d,r=bite(cid,seed)
    assert r["rolls"]["venom"]["status"]=="applied"
    assert r["hp_before"]-r["hp_after"]==r["raw"]
    for n in range(3):
        advance_to(d,"bite","hero")
        before=d.actor("hero").hp_current
        opts=dict(actor_id="hero",round_no=d.encounters["bite"]["state"]["current_round"])
        result=d.advance("bite",str(n),**opts)
        assert len(result.get("ticks",[]))==int(n<2)
        assert d.advance("bite",str(n),**opts)["already_applied"]
        assert d.actor("hero").hp_current==before-(amount if n<2 else 0)
    assert not d.encounters["bite"]["ongoing"]


@pytest.mark.parametrize("cid,seed",[("cerastes",2),("amphisbaena",8)])
def test_save_and_miss(cid,seed):
    d,r=bite(cid,seed)
    assert r["rolls"]["venom"]["status"]=="saved"
    assert not d.encounters["bite"].get("ongoing")
    assert "venom" not in bite(cid,0)[1]["rolls"]


@pytest.mark.parametrize("seed,success",[(22,True),(15,False)])
def test_treatment_cost(seed,success):
    d,r=bite("cerastes",seed)
    advance_to(d,"bite","hero")
    def treat(key,access):
        return d.tactic("bite",key,"hero","treat_venom",target_id="hero",accessible=access,reason="Care")
    with pytest.raises(ValueError):treat("bad",False)
    assert treat("care",True)["medicine"]["success"]==success
    assert treat("care",True)["already_applied"]
    with pytest.raises(ValueError):treat("again",True)
    assert bool(d.encounters["bite"]["ongoing"])!=success


def test_immune_and_refresh():
    d,r=bite("cerastes",15)
    e=d.encounters["bite"]
    victim=d.actor("hero")
    info={"damage":2,"rounds":2,"dc":30}
    e["ongoing"]["venom:hero"]["remaining"]=1
    assert envenom(d,e,victim,info,"next")["status"]=="refreshed"
    assert len(e["ongoing"])==1 and e["ongoing"]["venom:hero"]["remaining"]==2
    victim.immunities=["poison"]
    assert envenom(d,e,victim,info,"blocked")=={"status":"immune"}
    d.finish("bite")
    assert not e.get("ongoing")
