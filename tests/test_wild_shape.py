"""Bridge, repository and host tests for the same projected PC identity."""
import pytest
from test_agent_skill_contract import agent
from test_build_policy import manager, BUILD
from test_multiplayer_guard import FakeRelay, Host, StateConflict
from dm_engine.actor_factory import ActorFactory
from dm_engine.wild_shape import policy


def moon(m,level=2):
    return m.create_character(**BUILD,character_level=level,character_subclass="circle_of_the_moon")["character_id"]


def test_external_moon_level_attack_carryover_and_retry(agent):
    call,_=agent
    cid=call("create",{"campaign_name":"Delta","starting_region":"aegyptus","master_seed":79})["campaign_id"]
    rev=0
    def read(method,*args):
        return call("read",dict(method=method,args=list(args)),cid)["result"]
    def turn(key,method,*args,ok=True,**kwargs):
        nonlocal rev
        req=dict(turn_key=key,expected_revision=rev,operations=[dict(method=method,args=list(args),kwargs=kwargs)])
        response=call("turn",req,cid,success=ok)
        if ok:
            rev=response["revision"]
            return response["result"]["results"][0]
        assert call("status",campaign=cid)["revision"]==rev
    pc=turn("create","confirm_character",BUILD,read("preview_character",BUILD))["character_id"]
    turn("too-early","wild_shape","early",pc,"wolf",ok=False)
    turn("xp","award_xp","landmark",300,"Find the jetty")
    turn("level","apply_level_up","moon",subclass_id="circle_of_the_moon")
    old=read("actor",pc)
    npc=turn("priest","generate_named_npc","gate",class_id="pontifex",level=5)["id"]
    turn("combat","start_regional_encounter","gate",named_ids=[npc])
    def advance():
        s=read("compact")
        turn("turn"+str(rev),"advance_combat_turn","gate","pass"+str(rev),actor_id=s["current_actor"],round_no=s["round"])
    if read("compact")["current_actor"]!=pc:
        advance()
    form=turn("shift","wild_shape","fur",pc,"wolf",encounter_key="gate")
    assert form["uses_remaining"]==1 and form["cost"]=="bonus"
    usage = read("compact")["turn_usage"]
    assert usage["action"] is None and usage["bonus"] == dict(mode="single", count=1)
    assert turn("repeat","wild_shape","fur",pc,"wolf",encounter_key="gate")["already_applied"]
    turn("again","wild_shape","fur2",pc,"wolf",encounter_key="gate",ok=False)
    wolf=read("actor",pc)
    assert wolf["id"]==pc and wolf["equipment"]==[] and "bite" in wolf["actions"]
    assert wolf["ability_scores"]["wisdom"]==old["ability_scores"]["wisdom"]
    assert wolf["inventory"]==old["inventory"]
    turn("cast","resolve_combat_action","gate","spell",pc,npc,"cura_iumenti",distance_ft=5,ok=False)
    turn("wrong","resolve_combat_action","gate","foreign",pc,"unknown","bite",distance_ft=5,ok=False)
    for n in range(30):
        result=turn("hit"+str(n),"resolve_combat_action","gate","bite"+str(n),pc,npc,"bite",distance_ft=5)
        if result["hp_after"]<result["hp_before"]:
            break
        advance()
        advance()
    assert read("actor",npc)["hp_current"]<result["hp_before"]
    assert read("compact")["turn_usage"]["action"]["count"] == 1
    hit=turn("roof","adjudicate_effect","roof",pc,"damage",source="hazard",reason="Falling roof",
             amount=wolf["hp_current"]+1,damage_type="force",encounter_key="gate")
    assert hit["form_ended"]=={"creature_id":"wolf","excess":1}
    restored=read("actor",pc)
    assert restored["hp_current"]==old["hp_current"]-1
    for k in ("actions","ac","equipment","spell_slots","hp_max","conditions"):
        assert restored[k]==old[k]
    assert read("encounter","gate")["state"]["status"]=="active"
    turn("leave","finish_mechanical_encounter","gate")
    assert read("actor",pc)==restored


def test_reversion_duration_uses_and_rest(manager):
    m=manager
    pc=moon(m)
    m.set_game_time("Monday",4)
    sheet=m.get_character_sheet(pc)
    with pytest.raises(ValueError):m.wild_shape("bad",pc,"amphisbaena")
    with pytest.raises(ValueError):m.wild_shape("bad",pc,"apis_bull_of_memphis")
    with pytest.raises(ValueError):m.wild_shape("bad",pc,"not_a_beast")
    m.wild_shape("one",pc,"wolf")
    with pytest.raises(ValueError):m.export_character(pc)
    with pytest.raises(ValueError):m.update_character_hp(pc,1,reason="overwrite")
    m.set_game_time(hour=5)
    assert not m.wild_shape_forms(pc)["active"]
    m.wild_shape("two",pc,"wolf")
    m.revert_shape("revert",pc)
    with pytest.raises(ValueError,match="exhausted"):m.wild_shape("three",pc,"wolf")
    assert m.export_character(pc)["sheet"]["shape_uses_spent"]==2
    change = m.rest_party("short",kind="short")["changes"][pc]
    assert change["shape_uses_spent_before"] == 2 and change["shape_uses_spent_after"] == 0
    assert m.wild_shape_forms(pc)["uses_remaining"]==2
    hp=m.wild_shape("three",pc,"wolf")["hp_after"]
    m.adjudicate_effect("trap",pc,"damage",source="hazard",reason="Trap",amount=hp,damage_type="force")
    assert m.get_character_sheet(pc)["hp_current"]==sheet["hp_current"]
    m.wild_shape("four",pc,"wolf")
    m.rest_party("long")
    assert m.wild_shape_forms(pc)["active"] is None and m.wild_shape_forms(pc)["uses_remaining"]==2


def test_unlocks_and_limits(manager):
    m=manager
    f=ActorFactory()
    rules=policy(f)
    for level in (2,6,10,14):
        pc=moon(m,level)
        info=m.wild_shape_forms(pc,include_excluded=True)
        assert info["max_cr"]==max(1,level//3)
        if level<4:
            assert "swim locked" in next(c for c in info["forms"] if c["creature_id"]=="crocodile_of_the_nile")["reasons"]
        if level>=10:assert info["features"]["Elemental Wild Shape"]
    ranger=m.create_character(**dict(BUILD,character_class="sagittarius",character_level=7,character_subclass="fm",spells=[]))
    info=m.wild_shape_forms(ranger["character_id"])
    assert info["cost"]=="action" and info["max_cr"]==0.5 and "Circle Forms" not in info["features"]
    early=m.create_character(**dict(BUILD,character_class="sagittarius",character_level=6,character_subclass="fm",spells=[]))
    assert not m.wild_shape_forms(early["character_id"])["unlocked"]
    fighter=m.create_character(**dict(BUILD,character_class="miles",character_level=10,spells=[]))
    with pytest.raises(ValueError):m.wild_shape("invalid",fighter["character_id"],"wolf")
    assert rules["uses"]==2


def test_host_barrier_and_reconnect(manager):
    m=manager
    pc=moon(m)
    relay=FakeRelay()
    host=Host(m,relay)
    host.enable(pc)
    host.open("moon","What do you do?")
    rev=m.get_campaign_snapshot()["revision"]
    ops=[dict(method="wild_shape",args=["fur",pc,"wolf"])]
    with pytest.raises(StateConflict):m.wild_shape("direct",pc,"wolf")
    with pytest.raises(StateConflict):host.step("moon","one",rev,ops)
    host.owner_reply("moon","Take wolf form")
    with pytest.raises(StateConflict,match="checkpoint"):
        host.step("moon","roster",rev,[dict(method="confirm_character",args=[BUILD,m.preview_character(BUILD)])])
    host.step("moon","one",rev,ops)
    assert Host(m,relay).step("moon","one",rev,ops)["already_applied"]
    assert m.wild_shape_forms(pc)["uses_remaining"]==1


@pytest.mark.parametrize("cls,sub,levels",[
    ("augeo","circle_of_the_moon",{2:1,6:2,9:3,10:3,12:4,14:4,15:5,18:6}),
    ("sagittarius","fm",{7:0.5,11:1}),
])
def test_progression_boundaries(manager,cls,sub,levels):
    import json
    from pathlib import Path
    data=Path(__file__).resolve().parents[1]/"data/rules"
    grants=json.loads((data/"progression.json").read_text())["subclass_definitions"][cls][sub]
    base=policy(ActorFactory())["classes"][cls]
    cfg=base.get(sub,base)
    for label,names in grants.items():
        if not label.startswith("level_"):
            continue
        expected=set(names) if cls=="augeo" else {"Wild Shape"}.intersection(names)
        assert set(cfg["features"].get(label.split("_")[1],{}))==expected
    for level in sorted(set(levels)|{n-1 for n in levels}):
        pc=manager.create_character(**dict(BUILD,character_class=cls,character_level=level,
            character_subclass=sub if level>1 else None,spells=[]))["character_id"]
        info=manager.wild_shape_forms(pc)
        assert info["max_cr"]==max((cap for n,cap in levels.items() if n<=level),default=0)
        assert info["features"]=={name:True for n,row in cfg["features"].items()
                                  if int(n)<=level for name in row}
        if level<min(levels):
            with pytest.raises(ValueError):
                manager.wild_shape("premature-"+pc,pc,"wolf")
        else:
            assert info["cost"]==("bonus" if cls=="augeo" else "action")
            assert all(form["creature_id"]!="amphisbaena" for form in info["forms"])


def test_other_ranger_does_not_advertise_feral_shape(manager):
    pc=manager.create_character(**dict(BUILD,character_class="sagittarius",character_level=11,
                                      character_subclass="hunter",spells=[]))["character_id"]
    info=manager.wild_shape_forms(pc)
    assert not info["unlocked"] and not info["features"] and not info["forms"]


def test_form_list_discloses_locks_and_still_allows_reversion(manager):
    m = manager
    pc = moon(m)
    with pytest.raises(ValueError, match="include_excluded"):
        m.wild_shape_forms(pc, include_excluded="false")
    for i in (1, 2):
        assert m.wild_shape_forms(pc)["forms"]
        m.wild_shape(f"wolf{i}", pc, "wolf")
        assert not m.wild_shape_forms(pc)["forms"]
        excluded = m.wild_shape_forms(pc, include_excluded=True)
        assert all("already transformed" in r["reasons"] for r in excluded["forms"])
        m.revert_shape(f"back{i}", pc)
    assert not m.wild_shape_forms(pc)["forms"]
    assert "uses exhausted" in m.wild_shape_forms(pc)["activation_blocks"]
    m.rest_party("recover", kind="short")
    assert m.wild_shape_forms(pc)["forms"]
    m.update_character_hp(pc, 0, reason="Fallen")
    assert not m.wild_shape_forms(pc)["forms"]
    with pytest.raises(ValueError, match="unavailable"):
        m.wild_shape("down", pc, "wolf")


@pytest.mark.parametrize("excess", [0, 1, 5])
def test_depleted_form_and_injured_owner_across_restarted_bridge(agent, excess):
    call, _ = agent
    cid = call("create", dict(campaign_name="Quay", starting_region="aegyptus", master_seed=79))["campaign_id"]

    def op(method, *args, **kwargs):
        return dict(method=method, args=list(args), kwargs=kwargs)

    def turn(key, revision, *operations):
        request = dict(turn_key=key, expected_revision=revision, operations=list(operations))
        return call("turn", request, cid)["result"]["results"]

    def actor():
        return call("read", op("actor", pc), cid)["result"]

    pc = turn("birth", 0, op("create_character", **dict(
        BUILD, character_level=2, character_subclass="circle_of_the_moon")))[0]["character_id"]
    turn("wounds", 1, op("update_character_hp", pc, 5, reason="Rockfall"),
         op("adjudicate_effect", "spent", pc, "spend_slot", source="ritual", reason="Ritual", slot_level=1))
    original = actor()

    def stone(key, damage):
        return op("adjudicate_effect", key, pc, "damage", source="hazard",
                  amount=damage, damage_type="bludgeoning", reason="Falling stone")

    turn("wolf", 2, op("wild_shape", "fur", pc, "wolf"), stone("chip", 3))
    assert actor()["hp_current"] == 8
    hit = stone("slab", 8 + excess)
    receipt, = turn("impact", 3, hit)
    assert receipt["form_ended"] == dict(creature_id="wolf", excess=excess)
    assert turn("impact", 3, hit) == [receipt]
    owner = actor()
    assert owner["hp_current"] == 5 - excess
    assert not owner["is_dead"] and not owner["is_stable"]
    assert owner["death_save_failures"] == owner["death_save_successes"] == 0
    for key in ("equipment", "inventory", "actions", "ac", "ability_scores", "spell_slots", "hp_max", "id"):
        assert owner[key] == original[key]
    info = call("read", op("wild_shape_forms", pc), cid)["result"]
    assert info["active"] is None and info["uses_remaining"] == 1
    assert bool(info["forms"]) == (excess < 5)
