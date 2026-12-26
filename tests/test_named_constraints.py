from copy import deepcopy
import json

import pytest

from test_agent_skill_contract import agent
from test_build_policy import BUILD,manager

PRIEST=dict(role="temple_priest",culture_id="aegyptii",level=5,subclass_id="life_domain",
            unarmed=True,armor_cap="none",clothing="unbleached linen",treasure_policy="none",
            faction_id="nile_petition_scribes",patron_id="sarapis",spells=["salus_vulnerantis"],
            motive="Hide the petition")


def test_priest_bridge(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Temple",starting_region="aegyptus",master_seed=79))["campaign_id"]
    def turn(key,method,*args,**kwargs):
        rev=call("status",campaign=cid)["revision"]
        req=dict(turn_key=key,expected_revision=rev,operations=[dict(method=method,args=list(args),kwargs=kwargs)])
        return call("turn",req,cid)["result"]["results"][0]
    def read(method,*args):
        return call("read",dict(method=method,args=list(args)),cid)["result"]
    turn("hero","create_character",**BUILD)
    turn("witness","record_npc","keeper",{"name":"Petosiris","status":"waiting"})
    npc=turn("build","generate_named_npc","keeper",**PRIEST)
    assert npc==turn("again","generate_named_npc","keeper",**PRIEST)
    i=npc["id"]
    assert read("visible_npc",i)==dict(id=i,name="Petosiris",equipment=[],clothing="unbleached linen")
    assert npc["profile"]["motive"]=="Hide the petition"
    assert npc["inventory"]==[] and not any(npc["profile"]["carried_treasure"]["coins"].values())
    assert npc["ac"]==10+(npc["ability_scores"]["dexterity"]-10)//2
    assert npc["known_spells"]==["salus_vulnerantis"]
    assert set(npc["actions"])=={"salus_vulnerantis","unarmed"}
    turn("fight","start_regional_encounter","hall",named_ids=[i])
    assert read("encounter","hall")["actors"][i]==npc
    assert read("snapshot")["npc_registry"]["keeper"]["actor_id"]==i


@pytest.mark.parametrize("override,field",[
    (dict(equipment=["pugio"]),"weapon"),(dict(equipment=["leather_armor"]),"armor_cap"),
    (dict(spells=["ignis_orbis"]),"spell"),(dict(faction_id="foreign"),"faction_id"),
    (dict(patron_id="unknown"),"patron_id"),(dict(class_id="miles"),"class_id"),
    (dict(weapon_ids=["hasta"]),"unarmed"),(dict(treasure_policy="rich"),"treasure_policy"),
    (dict(race_id="romani"),"culture_id")])
def test_conflicting_facts_are_atomic(manager,override,field):
    before=deepcopy(manager.get_campaign_snapshot())
    with pytest.raises(ValueError,match=field):
        manager.generate_named_npc("keeper",**dict(PRIEST,**override))
    assert manager.get_campaign_snapshot()==before


def test_constraints_retry_and_gear(manager):
    m=manager
    kwargs=dict(level=5,class_id="miles",equipment=["pugio","leather_armor"],armor_cap="light",
                weapon_ids=["pugio"],treasure_policy="none")
    npc=m.generate_named_npc("watch",**kwargs)
    assert npc==m.generate_named_npc("watch",**kwargs)
    assert npc["equipment"]==kwargs["equipment"]
    assert [i["item_id"] for i in npc["inventory"]]==kwargs["equipment"]
    with pytest.raises(ValueError,match="equipment"):
        m.generate_named_npc("watch",**dict(kwargs,equipment=[]))
    with pytest.raises(ValueError):m.record_npc("watch",dict(name="Someone else"))
    with pytest.raises(ValueError):m.generate_named_npc(npc["id"],level=5)
    assert m.get_mechanical_actor(npc["id"])==npc


def test_build_finds_compatible_class_before_seeding(manager):
    npc=manager.generate_named_npc("healer",level=5,spells=["salus_vulnerantis"],equipment=[],treasure_policy="none")
    assert "salus_vulnerantis" in npc["known_spells"]
    assert npc["equipment"]==[]
    assert manager.generate_named_npc("healer",level=5,spells=["salus_vulnerantis"],equipment=[],treasure_policy="none")==npc
