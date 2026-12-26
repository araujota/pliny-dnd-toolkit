from fractions import Fraction

import pytest
from dm_engine.actor_factory import ActorFactory
from test_build_policy import manager
from test_wild_shape import moon


def test_filtered_shapes_and_projection(manager):
    pc=moon(manager,9)
    filters=dict(movement="swim",min_cr=1,max_cr=3)
    world=manager.get_world_catalog()
    assert [x["id"] for x in world.regional_content("aegyptus","creature",**filters)]==["hippopotamus"]
    choices=manager.wild_shape_forms(pc,**filters)["forms"]
    assert len(choices)==1 and choices[0]["creature_id"]=="hippopotamus"
    all_rows=manager.wild_shape_forms(pc,include_excluded=True,**filters)["forms"]
    rows={r["creature_id"]:r for r in all_rows}
    assert "missing swim movement" in rows["wolf"]["reasons"]
    assert "CR exceeds limit" in rows["crocodile_of_the_nile"]["reasons"]
    assert "outside requested CR interval" in rows["sea_hare_marvel"]["reasons"]
    with pytest.raises(ValueError):manager.wild_shape("bad",pc,"crocodile_of_the_nile")
    manager.wild_shape("river",pc,"hippopotamus")
    actor=manager.get_mechanical_actor(pc)
    assert sorted(actor["actions"])==choices[0]["actions"]
    assert actor["profile"]["movement_modes"]==choices[0]["movement"]


def test_all_variant_stats_and_actions():
    factory=ActorFactory()
    w=factory.world
    assert set(w.ids("creature"))==set(w._read("rules/creature_sizes.json")["sizes"])
    for cid in w.ids("creature"):
        p=w.creature_profile(cid)
        assert p["size"] in {"tiny","small","medium","large","huge","gargantuan"}
        assert isinstance(p["senses"],list) and p["category"] in {"ordinary","sacred","marvel","excluded"}
        assert p["cr"]==float(Fraction(str(w.lookup("creature",cid)["mechanical_stats"]["challenge_rating"])))
        region=next(i for i in w.ids("region") if i in p["regions"] or "all" in p["regions"])
        for rank,v in p["variants"].items():
            a=factory.creature("test",region,cid,"test",rank=rank,allow_nonhostile=True)
            assert a.actions and a.hp_max==v["hp"] and a.ac==v["ac"] and a.speed==v["speed"]
            assert all(x["resolution"] in {"single_attack_roll","saving_throw"} for x in a.actions.values())
            assert all(type(n) is int and n>=0 for n in v["movement_modes"].values())


@pytest.mark.parametrize("opts",[dict(min_cr=-1),dict(min_cr=2,max_cr=1),dict(movement="float"),
                                 dict(max_cr=True),dict(min_cr=float("nan"))])
def test_bad_intervals(opts):
    with pytest.raises(ValueError):ActorFactory().world.region_creatures("aegyptus",**opts)


from test_agent_skill_contract import agent
from test_build_policy import BUILD


def test_achaea_boar_and_source_after_reload(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Tracks",starting_region="achaea",master_seed=79))["campaign_id"]
    def read(method,*args,**kwargs):
        return call("read",dict(method=method,args=list(args),kwargs=kwargs),cid)["result"]
    claim=next(x for x in read("fauna_evidence","achaea",year=79) if x["creature_id"]=="boar")
    boar = next(r for r in read("regional_content", "achaea", "creature") if r["id"] == "boar")
    assert boar["fauna_evidence_ids"] == [claim["id"]]
    assert claim["passage"]=="5.3.8–10" and "Xenophon" in claim["author"]
    assert not read("fauna_evidence","achaea",year=80)
    assert claim not in read("fauna_evidence","aegyptus",year=79)
    def turn(rev,method,args,**kwargs):
        req=dict(turn_key=str(rev),expected_revision=rev,operations=[dict(method=method,args=args,kwargs=kwargs)])
        return call("turn",req,cid)["result"]["results"][0]
    pc=turn(0,"create_character",[],**dict(BUILD,character_level=2,character_subclass="circle_of_the_moon"))["character_id"]
    assert "boar" in {r["creature_id"] for r in read("wild_shape_forms",pc,min_cr=0.5,max_cr=0.5)["forms"]}
    turn(1,"wild_shape",["tracks",pc,"boar"])
    assert "tusk" in read("actor",pc)["actions"]


@pytest.mark.parametrize("region,cid",[
    ("armenia_minor","working_horse"),("africa_byzacium","working_horse"),("cappadocia","domestic_sheep"),
    ("galatia","domestic_sheep"),("gallia_narbonensis","working_horse"),
    ("germania_inferior","working_horse"),("iudaea","working_horse"),("serica_trade","working_horse")])
def test_peaceful_locally_attested_forms(manager,region,cid):
    m=manager
    m.set_current_region(region)
    pc=moon(m)
    w=m.get_world_catalog()
    claim=next(x for x in w.fauna_evidence(region) if x["creature_id"]==cid)
    assert claim["id"] in w.creature_profile(cid)["source_refs"]
    assert cid in w.region_bible(region)["creature_ids"]
    assert not w.fauna_evidence(region,year=80)
    assert claim not in w.fauna_evidence("aegyptus")
    assert cid not in {r["creature_id"] for r in w.region_creatures("aegyptus")}
    assert cid in {x["creature_id"] for x in m.wild_shape_forms(pc)["forms"]}
    assert not w.creature_profile(cid)["default_hostile_candidate"]
    assert w.creature_profile(cid)["loot"]["policy"]=="peaceful"
    m.wild_shape("trail",pc,cid)
    assert set(m.get_mechanical_actor(pc)["actions"])==set(w.creature_profile(cid)["actions"])


def test_ordinary_coverage_across_all_dossiers():
    from dm_engine.wild_shape import category, policy
    factory=ActorFactory()
    rules=policy(factory)
    for region in factory.world.ids("region"):
        ordinary={row["creature_id"] for row in factory.world.region_creatures(region,include_speculative=True)
                  if category(rules,row["creature_id"],row["definition"])=="ordinary"}
        assert len(ordinary)>=2, region


@pytest.mark.parametrize("region,animal",[
    ("asia_minor","domestic_sheep"), ("bithynia","working_horse"),
    ("gallia_aquitania","working_horse"), ("hispania_lusitania","working_horse"),
    ("hispania_tarraconensis","working_horse"), ("sarmatia","working_horse")])
def test_reviewed_animal_resumes_through_bridge(agent,region,animal):
    call,_=agent
    cid=call("create",dict(campaign_name="Handler",starting_region=region,master_seed=79))["campaign_id"]
    def read(method,*args,**kwargs):
        return call("read",dict(method=method,args=list(args),kwargs=kwargs),cid)["result"]
    def turn(revision,method,*args,**kwargs):
        op=dict(method=method,args=list(args),kwargs=kwargs)
        return call("turn",dict(turn_key=str(revision),expected_revision=revision,
                                operations=[op]),cid)["result"]["results"][0]
    claim=next(c for c in read("fauna_evidence",region,year=79) if c["creature_id"]==animal)
    assert claim["id"]==region+"-"+animal
    assert claim not in read("fauna_evidence",region,year=78)
    assert claim not in read("fauna_evidence","aegyptus",year=79)
    pc=turn(0,"create_character",**dict(BUILD,character_level=2,character_subclass="circle_of_the_moon"))["character_id"]
    choice=next(r for r in read("wild_shape_forms",pc)["forms"] if r["creature_id"]==animal)
    turn(1,"wild_shape","trail",pc,animal)
    actor=read("actor",pc)
    assert sorted(actor["actions"])==choice["actions"]
    assert read("wild_shape_forms",pc)["uses_remaining"]==1


def test_regional_validator_rejects_broken_references(monkeypatch):
    from scripts import validate_rules_data as validator
    load=validator.load_json
    def corrupted(path):
        data=load(path)
        if path.name=="routes.json":
            data["reed_passage"]["endpoints"]=["unknown","unknown"]
            data["coastal_passage"].update(hours=True,source="")
        if path.name=="fauna_evidence.json":
            data["claims"][0].update(region_id="aegyptus",through_year=1,reviewer="")
        return data
    monkeypatch.setattr(validator,"load_json",corrupted)
    errors=[]
    validator.validate_regional_evidence(errors)
    for phrase in ("distinct known locations","positive whole hours","missing source",
                   "Unlinked fauna","Invalid date range","missing reviewer"):
        assert any(phrase in error for error in errors)


def test_creature_projection_preserves_mechanics_and_scopes_fauna():
    from dm_engine.world_catalog import WorldCatalog

    catalog = WorldCatalog()
    observed = set()
    for region in catalog.ids("region"):
        claims = catalog.fauna_evidence(region, year=79)
        assert not catalog.fauna_evidence(region, year=78)
        for filters in ({}, {"max_cr": 1, "movement": "walk"}):
            candidates = catalog.region_creatures(region, **filters)
            rows = catalog.regional_content(region, "creature", **filters)
            assert [r["id"] for r in rows] == [c["creature_id"] for c in candidates]
            for row, candidate in zip(rows, candidates):
                assert row["definition"] == candidate["definition"]
                expected = [c["id"] for c in claims if c["creature_id"] == row["id"]]
                assert row.get("fauna_evidence_ids", []) == expected
                assert not set(expected).intersection(row.get("evidence_ids", []))
                observed.update(expected)
                if expected:
                    row["fauna_evidence_ids"].clear()
                    assert catalog.fauna_evidence(region, year=79) == claims
    assert observed == {c["id"] for region in catalog.ids("region") for c in catalog.fauna_evidence(region)}
