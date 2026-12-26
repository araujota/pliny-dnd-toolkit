from copy import deepcopy
import pytest

from dm_engine.rng import RNGService
from test_build_policy import BUILD,manager
from test_agent_skill_contract import agent
from test_procedural_dungeon import mgr


def seed_for(m, target, action, pattern):
    # Select the master seed of a disposable fixture, never a die result in a request.
    for seed in range(50000):
        if all(RNGService(seed).roll_d20(f"survival:{action}:{target}:{i}") in allowed
               for i,allowed in enumerate(pattern)):
            m.active_campaign["game_state"]["master_seed"]=seed
            m.save_campaign()
            return
    pytest.fail("No matching seed")


@pytest.mark.parametrize("sequence,health",[
    ([{20}],"conscious"),([{1},range(2,10)],"dead"),
    ([range(2,10)]*3,"dead"),([range(10,20)]*3,"stable")])
def test_death_threshold_and_idempotent_saves(manager,sequence,health):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    m.update_character_hp(pc,0,reason="fall")
    seed_for(m,pc,"death_save",sequence)
    for i in range(len(sequence)):
        result=m.survival(str(i),pc,"death_save",reason="next save step")
        assert result["roll"] in sequence[i]
        assert m.survival(str(i),pc,"death_save",reason="next save step")["already_applied"]
    assert result["after"]["health"]==health
    assert m.get_mechanical_actor(pc)["hp_current"]==int(health=="conscious")
    with pytest.raises(ValueError):m.survival("extra",pc,"death_save",reason="extra")
    if health=="dead":
        with pytest.raises(ValueError):m.update_character_hp(pc,1,reason="invalid")
        assert m.rest_party("day")["changes"][pc]["skip_reason"]=="dead"
        m.award_xp("story",300,"discovery")
        m.apply_level_up("moon",subclass_id="circle_of_the_moon")
        assert m.get_character_sheet(pc)["hp_current"]==0


def test_external_stabilization_capture_rescue_and_injury(agent):
    call,_=agent
    cid=call("create",{"campaign_name":"Rescue","starting_region":"aegyptus","master_seed":179})["campaign_id"]
    rev=0
    def turn(method,*args,ok=True,**kwargs):
        nonlocal rev
        result=call("turn",{"turn_key":str(rev),"expected_revision":rev,
                             "operations":[dict(method=method,args=list(args),kwargs=kwargs)]},cid,success=ok)
        if ok:
            rev=result["revision"]
            return result["result"]["results"][0]
    pc=turn("create_character",**BUILD)["character_id"]
    ally=turn("create_character",**dict(BUILD,character_name="Isis"))["character_id"]
    guard=turn("generate_named_npc","guard",level=2,class_id="miles")["id"]
    turn("update_character_hp",pc,0,reason="Wound")
    turn("survival","bad",pc,"stabilize",helper_id=pc,reason="self",ok=False)
    turn("survival","capture",pc,"capture",captor_id=guard,reason="Taken by guards")
    result=turn("rest_party","night",player_ids=[pc,ally])
    assert result["changes"][pc]["skip_reason"]=="captured" and result["hours"]==8
    assert result["changes"][ally]["skip_reason"] is None
    for i in range(15):
        r=turn("survival",f"aid{i}",pc,"stabilize",helper_id=ally,reason="Medicine")
        if r["after"]["health"]=="stable":break
    assert r["after"]["health"]=="stable" and r["after"]["captured_by"]==guard
    r=turn("survival","free",pc,"rescue",helper_id=ally,reason="Unlocked the gate")
    assert r["after"]["hp"]==0 and r["after"]["captured_by"] is None
    assert turn("rest_party","stable",player_ids=[pc])["changes"][pc]["skip_reason"]=="stable at zero HP"
    r=turn("survival","fall",pc,"injury",reason="Fell from the litter")
    assert r["after"]["failures"]==1 and r["after"]["health"]=="downed"
    turn("survival","bogus",pc,"death_save",reason="cheat",roll=20,ok=False)
    r=turn("survival","aid",pc,"heal",amount=1,helper_id=ally,reason="Established healing draught")
    assert r["after"]["hp"]==1 and r["after"]["failures"]==0
    assert turn("rest_party","home",player_ids=[pc])["changes"][pc]["hp_after"]>1


def test_one_save_in_round_and_recovery(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    ally=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    seed_for(m,pc,"death_save",[{10}])
    m.start_regional_encounter("gate",player_ids=[pc,ally],count=1)
    m.adjudicate_effect("fall",pc,"damage",amount=100,damage_type="force",
                        reason="Flood",source="hazard",encounter_key="gate")
    m.survival("one",pc,"death_save",reason="next step",encounter_key="gate")
    before=m.get_campaign_snapshot()
    with pytest.raises(ValueError,match="already resolved"):
        m.survival("two",pc,"death_save",reason="same step",encounter_key="gate")
    assert before==m.get_campaign_snapshot()


def test_dungeon_rest_never_heals_downed(mgr):
    m,ids=mgr
    m.generate_dungeon("vault",type_id="aethiopia_kush_dungeon",size="small",player_ids=ids)
    m.enter_dungeon("vault")
    m.update_character_hp(ids[0],0,reason="fall")
    r=m.rest_dungeon("vault","stop",kind="short")
    assert r["changes"][ids[0]]["skip_reason"]=="downed and unstable"
    assert r["changes"][ids[0]]["hp_after"]==0
    assert m.rest_dungeon("vault","stop",kind="short")["already_applied"]


def test_short_rest_rejected_shapes_do_not_advance_time(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Inn",starting_region="aegyptus",master_seed=79))["campaign_id"]
    call("turn",dict(turn_key="start",expected_revision=0,
                     operations=[dict(method="create_character",kwargs=BUILD)]),cid)
    def rest(args,kwargs,success):
        op=dict(method="rest_party",args=args,kwargs=kwargs)
        req=dict(turn_key="inn",expected_revision=1,operations=[op])
        return call("turn",req,cid,success=success)
    for args,kwargs in [(["inn","short"],{}),(["inn"],{"rest_type":"short"})]:
        rest(args,kwargs,False)
        assert call("status",campaign=cid)["revision"]==1
    assert rest(["inn"],{"kind":"short"},True)["result"]["results"][0]["hours"]==1
    assert rest(["inn"],{"kind":"short"},True)["result"]["already_applied"]
    assert call("read",dict(method="travel_status"),cid)["result"]["elapsed_hours"]==1
    summary = call("read", dict(method="campaign_recall", args=["what did rest restore"]), cid)["result"]["latest_rest"]
    assert summary["revision"] == 2 and summary["hours"] == 1 and summary["kind"] == "short"
    assert summary["shape_uses_spent_after"] == 0
    assert "latest_rest" in call("context", dict(query="rest"), cid)["result"]
    call("turn", dict(turn_key="night", expected_revision=2,
                      operations=[dict(method="rest_party", args=["night"])]), cid)
    call("turn", dict(turn_key="repeat", expected_revision=3,
                      operations=[dict(method="rest_party", args=["inn"], kwargs={"kind":"short"})]), cid)
    current = call("read", dict(method="campaign_recall", args=["rest"]), cid)["result"]["latest_rest"]
    assert current["revision"] == 3 and current["hours"] == 8
    call("turn", dict(turn_key="second", expected_revision=4,
                      operations=[dict(method="create_character", kwargs=dict(BUILD, character_name="Dedi"))]), cid)
    assert "latest_rest" not in call("read", dict(method="campaign_recall", args=["rest"]), cid)["result"]


@pytest.mark.parametrize("bad", [[], False, 0, "", {}, [None], [False], [""], [" "], [[]]])
def test_rest_never_defaults_bad_party_to_active_character(manager, bad):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.update_character_hp(pc, 1, reason="Wounded")
    before = manager.get_campaign_snapshot()
    with pytest.raises(ValueError, match="party"):
        manager.rest_party("bad", player_ids=bad)
    assert manager.get_campaign_snapshot() == before


def test_rest_rejects_duplicate_alias_and_preserves_default(manager):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.update_character_hp(pc, 1, reason="Wounded")
    before = manager.get_campaign_snapshot()
    for group in ([pc, ""], [None, pc], [pc, pc]):
        with pytest.raises(ValueError, match="party"):
            manager.rest_party("bad", player_ids=group)
        assert manager.get_campaign_snapshot() == before
    valid = manager.rest_party("once")
    assert set(valid["changes"]) == {pc}
    assert valid["changes"][pc]["hp_after"] > 1
    assert manager.rest_party("once", player_ids=[pc])["already_applied"]
    assert manager.get_campaign_snapshot()["game_state"]["elapsed_rest_hours"] == 8


@pytest.mark.parametrize("count", [False, None, 0.0, ""])
def test_downed_actor_cannot_hide_malformed_short_rest_allocation(manager, count):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.update_character_hp(pc, 0, reason="Wounded")
    before = manager.get_campaign_snapshot()
    with pytest.raises(ValueError, match="hit dice"):
        manager.rest_party("invalid", kind="short", player_ids=[pc], hit_dice={pc: count})
    assert manager.get_campaign_snapshot() == before


def test_rest_preflight_and_atomic_batch_reject_empty_roster(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Rest test", starting_region="aegyptus"))["campaign_id"]
    created = call("turn", dict(turn_key="birth", expected_revision=0,
                   operations=[dict(method="create_character", kwargs=BUILD)]), cid)
    pc = created["result"]["results"][0]["character_id"]
    before = call("read", dict(method="snapshot"), cid)["result"]
    for group in ([], [pc, ""], [pc, pc]):
        op = dict(method="rest_party", args=["night"], kwargs=dict(player_ids=group))
        preflight = dict(method="validate_operations", kwargs=dict(expected_revision=1, operations=[op]))
        assert "party" in call("read", preflight, cid, success=False)["error"]
        change = dict(method="set_world_flag", args=["campfire", True])
        batch = dict(turn_key="night", expected_revision=1, operations=[change, op])
        assert "party" in call("turn", batch, cid, success=False)["error"]
        assert call("read", dict(method="snapshot"), cid)["result"] == before
    op["kwargs"] = dict(player_ids=[pc], kind="short", hit_dice={pc: 0})
    assert not call("read", preflight, cid)["result"]["committed"]
    call("turn", batch, cid)
    op["kwargs"]["hit_dice"][pc] = False
    bad = dict(turn_key="later", expected_revision=2, operations=[op])
    assert "hit dice" in call("turn", bad, cid, success=False)["error"]
    assert call("status", campaign=cid)["revision"] == 2


@pytest.mark.parametrize("action", ["stabilize", "heal", "rescue"])
def test_direct_aid_requires_reach_before_spending_action(manager, action):
    from test_encounter_tactics import advance, current

    m = manager
    pcs = [m.create_character(**dict(BUILD, character_name=n))["character_id"] for n in ("Meryt", "Hori")]
    guard = m.generate_named_npc("guard", level=2)["id"]
    m.start_regional_encounter("gate", player_ids=pcs, named_ids=[guard])
    order = m.get_mechanical_encounter("gate")["state"]["combatants"]
    first = next(c["character_id"] for c in order if c["character_id"] in pcs)
    m.encounter_tactic("gate", "line", current(m)[0], "deploy", reason="Quay",
                       positions={pcs[0]: 30, pcs[1]: 50, guard: 55 if first == pcs[0] else 25})
    if current(m)[0] == guard:
        advance(m)
    helper = current(m)[0]
    target = next(p for p in pcs if p != helper)
    m.adjudicate_effect("fall", target, "damage", amount=100, damage_type="force",
                        reason="Flood", source="hazard", encounter_key="gate")
    if action == "rescue":
        m.survival("held", target, "capture", captor_id=guard, reason="Taken", encounter_key="gate")
    from dm_engine.agent_operations import compact
    actors = compact(m)["actors"]
    assert actors[helper]["side"] == actors[target]["side"] != actors[guard]["side"]
    assert abs(actors[helper]["position_ft"] - actors[target]["position_ft"]) == 20
    opts = dict(helper_id=helper, reason="First aid", encounter_key="gate")
    if action == "heal":
        opts["amount"] = 1
    before = m.get_campaign_snapshot()
    with pytest.raises(ValueError, match="within five feet"):
        m.survival("aid", target, action, **opts)
    assert before == m.get_campaign_snapshot()
    m.encounter_tactic("gate", "approach", helper, "move", destination=45 if helper == pcs[0] else 35,
                       reason="Reach companion")
    actors = compact(m)["actors"]
    assert abs(actors[helper]["position_ft"] - actors[target]["position_ft"]) == 5
    result = m.survival("aid", target, action, **opts)
    assert not result["already_applied"]
    assert m.survival("aid", target, action, **opts)["already_applied"]
    assert m.get_mechanical_encounter("gate")["turn_usage"][f"1:{helper}"]["count"] == 1


def test_captor_out_of_reach_cannot_take_a_prisoner(manager):
    from test_encounter_tactics import current

    m = manager
    pcs = [m.create_character(**dict(BUILD, character_name=n))["character_id"] for n in ("Meryt", "Hori")]
    guard = m.generate_named_npc("guard", level=2)["id"]
    m.start_regional_encounter("gate", player_ids=pcs, named_ids=[guard])
    m.encounter_tactic("gate", "line", current(m)[0], "deploy", reason="Quay",
                       positions={pcs[0]: 30, pcs[1]: 50, guard: 40})
    m.adjudicate_effect("fall", pcs[0], "damage", amount=100, damage_type="force",
                        reason="Flood", source="hazard", encounter_key="gate")
    before = m.get_campaign_snapshot()
    with pytest.raises(ValueError, match="five feet"):
        m.survival("held", pcs[0], "capture", captor_id=guard, reason="Taken", encounter_key="gate")
    assert before == m.get_campaign_snapshot()


@pytest.mark.parametrize("exit_action", ["retreat", "surrender"])
def test_departed_guard_cannot_take_prisoner(manager, exit_action):
    from test_encounter_tactics import advance, current

    m = manager
    pcs = [m.create_character(**dict(BUILD, character_name=name))["character_id"]
           for name in ("Meryt", "Hori")]
    guards = [m.generate_named_npc(name, level=2)["id"] for name in ("gate", "quay")]
    m.start_regional_encounter("gate", player_ids=pcs, named_ids=guards)
    for _ in range(4):
        guard, _ = current(m)
        if guard in guards:
            break
        advance(m)
    assert guard in guards
    m.encounter_tactic("gate", "depart", guard, exit_action, reason="Leaves fight")
    m.adjudicate_effect("fall", pcs[1], "damage", amount=100, damage_type="force",
                        reason="Flood", source="hazard", encounter_key="gate")
    before = m.get_campaign_snapshot()
    with pytest.raises(ValueError, match="Captor"):
        m.survival("seize", pcs[1], "capture", captor_id=guard,
                   reason="Attempted seizure", encounter_key="gate")
    assert m.get_campaign_snapshot() == before
