from copy import deepcopy
import pytest

from dm_engine.rng import RNGService
from test_agent_skill_contract import agent
from test_build_policy import BUILD,manager


@pytest.mark.parametrize("skill,ability",[
    ("investigation","intelligence"),("stealth","dexterity"),("persuasion","charisma"),
    ("intimidation","charisma"),("deception","charisma"),("survival","wisdom")])
def test_skill_resolution_and_replay(manager,skill,ability):
    m=manager
    pc=m.create_character(**BUILD,skills=[skill])
    pid=pc["character_id"]
    kwargs=dict(reason="Find the witness",skill=skill,dc=13,advantage=True,disadvantage=True,
                consequences={"success":{"found":True},"failure":{"found":False}})
    result=m.resolve_check("find",[pid],ability,**kwargs)
    r=result["rolls"][0]
    assert r["modifier"]==(pc["ability_scores"][ability]-10)//2+2
    assert len(r["rolls"])==1 and r["total"]==r["kept"]+r["modifier"]
    assert m.get_campaign_snapshot()["game_state"]["world_flags"]["found"]==(r["total"]>=13)
    assert m.resolve_check("find",[pid],ability,**kwargs)["already_applied"]
    with pytest.raises(ValueError):m.resolve_check("find",[pid],ability,**dict(kwargs,dc=14))
    for adv in (True,False):
        r=m.resolve_check(str(adv),[pid],ability,attempt_id=str(adv),new_attempt_reason="Different advantage scenario",**dict(kwargs,advantage=adv,disadvantage=not adv))["rolls"][0]
        assert len(r["rolls"])==2 and r["kept"]==(max if adv else min)(r["rolls"])
    assert m.resolve_check("save",[pid],"wisdom",reason="Resist",save=True,dc=12)["rolls"][0]["proficient"]


def test_external_group_chase_and_rollback(agent):
    call,_=agent
    cid=call("create",{"campaign_name":"Quays","starting_region":"aegyptus","master_seed":79})["campaign_id"]
    def turn(key,ops,ok=True):
        rev=call("status",campaign=cid)["revision"]
        r=call("turn",dict(expected_revision=rev,turn_key=key,operations=ops),cid,success=ok)
        if ok:return r["result"]["results"]
        assert call("status",campaign=cid)["revision"]==rev
    pcs=[r["character_id"] for r in turn("party",[
        dict(method="create_character",kwargs=dict(BUILD,character_name=n,skills=["athletics"])) for n in ("A","B")])]
    npc=turn("pursuer",[dict(method="generate_named_npc",args=["guard"],kwargs={"level":2})])[0]["id"]
    op=dict(method="resolve_check",args=["race",pcs,"strength"],kwargs=dict(skill="athletics",
        opponent_ids=[npc],opposing_ability="dexterity",reason="Sprint to the jetty",chase_key="pursuit"))
    before=call("read",{"method":"snapshot"},cid)
    for bad in [dict(op,args=["race",pcs*2,"strength"]),
                dict(op,kwargs=dict(op["kwargs"],roll=20)),dict(op,kwargs=dict(op["kwargs"],modifier=8)),
                dict(op,kwargs=dict(op["kwargs"],consequences={"failure":{"heal":50}}))]:
        turn("invalid",[bad],False)
    turn("failed",[op,dict(method="set_current_region",args=["missing"])],False)
    assert call("read",{"method":"snapshot"},cid)==before
    result=turn("race",[op])[0]
    assert result["required"]==1 and len(result["opposition"])==1
    assert result["chase"]["steps"]==1 and result["chase"]["fugitives"]==pcs
    assert turn("replay",[op])[0]==dict(result,already_applied=True)
    assert call("read",{"method":"snapshot"},cid)["result"]["game_state"]["chases"]["pursuit"]["steps"]==1


def test_actual_check_award_and_terminal_pursuit(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    guard=m.generate_named_npc("guard",level=1)["id"]
    def key_for(want):
        return next(str(i) for i in range(2000) if RNGService(79).roll_d20(f"check:{i}:{pc}")==want)
    result=m.resolve_check(key_for(16),[pc],"dexterity",dc=15,reason="Escape",impact="important")
    assert result["rolls"][0]["modifier"]==2 and result["awards"][0]["xp_gained"]==30
    args=dict(opponent_ids=[guard],opposing_ability="strength",reason="Flee",chase_key="river")
    # Synthetic participant IDs vary. Verify both legal stopping rules
    # against the actual opposed rolls, including a level score at the cap.
    progress=0
    for i in range(12):
        result=m.resolve_check(f"river{i}",[pc],"wisdom",**args)
        margin=result["rolls"][0]["total"]-result["opposition"][0]["total"]
        progress+=(margin>0)-(margin<0)
        assert result["chase"]["progress"]==progress
        assert result["chase"]["steps"]==i+1
        if abs(progress)==3 or i==11:
            assert result["chase"]["status"]==("escaped" if progress>=0 else "intercepted")
            break
        assert result["chase"]["status"]=="active"
    with pytest.raises(ValueError,match="finished"):
        m.resolve_check("late",[pc],"wisdom",**args)


def test_scene_awards_per_beneficiary_and_no_overlap(manager):
    m=manager
    first=m.create_character(**BUILD)["character_id"]
    other=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    for cid in (first,other):
        assert m.resolve_scene("find","major_discovery","Temple",character_id=cid)["xp_gained"]==50
        assert m.resolve_scene("find","major_discovery","Temple",character_id=cid)["already_applied"]
        with pytest.raises(ValueError):m.award_xp("extra"+cid,50,"Again",character_id=cid,outcome_key="find")
        assert m.advancement(cid)["remaining_xp"]==250
    assert m.resolve_scene("end","arc_completion","Resolution")["xp_gained"]==300
    before=m.get_campaign_snapshot()
    assert m.advancement(other)["required"]==["subclass_id"]
    with pytest.raises(ValueError):m.apply_level_up("missing")
    assert before==m.get_campaign_snapshot()
    result=m.apply_level_up("choose",subclass_id="circle_of_the_moon")
    assert result["new_level"]==2 and result["xp_total"]==350
    with pytest.raises(ValueError):m.apply_level_up("again")
    assert m.apply_level_up("choose",subclass_id="circle_of_the_moon")["already_applied"]


def test_victory_cannot_be_claimed_as_scene(manager):
    m=manager
    m.create_character(**BUILD)
    e=m.start_regional_encounter("crossing",creature_specs=[{"creature_id":"wolf","rank":"typical"}])
    m.adjudicate_effect("fall",e["enemy_ids"][0],"damage",encounter_key="crossing",
                        amount=100,damage_type="force",source="hazard",reason="Falling masonry")
    with pytest.raises(ValueError,match="already rewarded"):
        m.resolve_scene("crossing","major_discovery","Same outcome")
    with pytest.raises(ValueError,match="already rewarded"):
        m.award_xp("different",50,"Same outcome",outcome_key="crossing")


def test_check_history_scopes_and_pages_saved_rolls(manager):
    m = manager
    pc, ally = [m.create_character(**dict(BUILD, character_name=n))["character_id"]
                for n in ("Meryt", "Hori")]
    for i in range(7):
        m.resolve_check(f"jar-{i}", [pc, ally], "intelligence", skill="investigation",
                        dc=12, reason=f"Red jar number {i}", attempt_id=f"jar-{i}", new_attempt_reason=f"Distinct jar {i}", impact="important",
                        consequences={"failure": {"secret_flag": True}})
    m.resolve_check("other", [ally], "strength", dc=10, reason="Private jar detail")
    before = m.get_campaign_snapshot()
    first = m.check_history(pc, "red jar")
    cursor = first["next_cursor"]
    second = m.check_history(pc, "jar red", cursor=cursor)
    assert len(first["checks"]) == 5 and len(second["checks"]) == 2
    combined = first["checks"] + second["checks"]
    assert [c["check_key"] for c in combined] == [f"jar-{i}" for i in range(7)]
    for c in combined:
        raw = before["game_state"]["check_receipts"][c["check_key"]]
        assert c["roll"] == {k: v for k, v in raw["rolls"][0].items() if k != "stream"}
        assert c["outcome"] == raw["outcome"]
        assert c["xp_gained"] == sum(a["xp_gained"] for a in raw["awards"] if a["character_id"] == pc)
    for hidden in (ally, "secret_flag", "Private jar detail", "stream"):
        assert hidden not in str(combined)
    assert not m.check_history(pc, "bronze")["checks"]
    with pytest.raises(ValueError):
        m.check_history(ally, "red jar", cursor=cursor)
    with pytest.raises(ValueError):
        m.check_history(pc, "bronze", cursor=cursor)
    assert before == m.get_campaign_snapshot()
    m.resolve_check("last", [pc], "wisdom", dc=15, reason="Look out")
    with pytest.raises(ValueError):
        m.check_history(pc, "red jar", cursor=cursor)


@pytest.mark.parametrize("case", ["first", "latest", "group"])
def test_verified_history_order(agent, case):
    from scripts.check_order_fixture import CASES, KEYS, setup
    from scripts.regional_trial_fixture import MARKER

    call, root = agent
    cid = call("create", dict(campaign_name="Quay", starting_region="aegyptus",
                              master_seed=CASES[case][0]))["campaign_id"]

    def turn(rev, ops):
        return call("turn", dict(turn_key=f"order-{rev}", expected_revision=rev,
                                 operations=ops), cid)["result"]["results"]

    def read(method, *args, **kwargs):
        return call("read", dict(method=method, args=list(args), kwargs=kwargs), cid)["result"]

    people = turn(0, [dict(method="create_character", kwargs=dict(BUILD, character_name=n))
                      for n in ("Meryt", "Hori")])
    pc, ally = [p["character_id"] for p in people]
    batches, key = setup(case, read("snapshot"), root / "data", pc, ally, MARKER)
    for revision, ops in enumerate(batches, 1):
        results = turn(revision, ops)
    before = read("snapshot")
    query = "canal tablet" if case == "group" else "east quay seal"
    page = read("check_history", pc, query)
    checks = page["checks"]
    if case == "group":
        check, = checks
        assert check["check_key"] == key and check["committed_revision"] == 2
        assert not check["roll"]["success"] and check["outcome"] == "success"
        assert check["xp_gained"] == 0 and "next_cursor" not in page
    else:
        assert results[0]["already_applied"]
        end = read("check_history", pc, query, cursor=page["next_cursor"])
        assert "next_cursor" not in end
        checks += end["checks"]
        assert [r["check_key"] for r in checks] == list(reversed(KEYS))
        assert [r["committed_revision"] for r in checks] == [3] * 4 + [2] * 3
        assert checks[-1 if case == "first" else 0]["check_key"] == key
    for hidden in (MARKER, ally, "stream", "operations", "consequences"):
        assert hidden not in str(checks)
    assert read("snapshot") == before


def test_history_never_dates_unverified_results(manager):
    from dm_engine.campaign_checks import history
    pc = manager.create_character(**BUILD)["character_id"]
    manager.resolve_check("sealed", [pc], "wisdom", dc=10, reason="Canal seal")
    saved = manager.get_campaign_snapshot()
    receipt = saved["game_state"]["check_receipts"]["sealed"]
    op = dict(method="resolve_check", kwargs=dict(check_key="sealed"))
    turn = dict(revision=saved["revision"], operations=[op], results=[receipt])
    saved["turn_receipts"] = {"example": turn}
    def first():
        return history(saved, pc, "seal")["checks"][0]
    assert first()["committed_revision"] == saved["revision"]
    for changes in (dict(revision=saved["revision"] + 1), dict(results=[dict(receipt, outcome="fabricated")]),
                    dict(operations=[dict(method="record_npc")]), dict(results=[]),
                    dict(operations=[dict(method="resolve_check", args=["other"])])):
        saved["turn_receipts"]["example"] = dict(turn, **changes)
        assert "committed_revision" not in first()
