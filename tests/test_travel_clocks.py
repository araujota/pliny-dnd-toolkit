import pytest
from test_agent_skill_contract import agent
from test_build_policy import manager,BUILD
from dm_engine.rng import RNGService

TEMPLE="alexandria_serapeum"
DOCK="nilometer_reed_jetty"
PORT="caesarea_maritima"


def test_travel_bridge_deadlines(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Crossing",starting_region="aegyptus",master_seed=79))["campaign_id"]
    def turn(key,method,*args,ok=True,**kwargs):
        rev=call("status",campaign=cid)["revision"]
        ops=[dict(method=method,args=list(args),kwargs=kwargs)]
        r=call("turn",dict(turn_key=key,operations=ops,expected_revision=rev),cid,success=ok)
        if ok:return r["result"]["results"][0]
        assert call("status",campaign=cid)["revision"]==rev
    def read(method="travel_status"):
        return call("read",dict(method=method),cid)["result"]
    turn("pc","create_character",**BUILD)
    turn("time","set_game_time",day_of_week="Saturday",hour=23)
    def threat(key,*pairs):
        turn(key,"schedule_deadline",key,[dict(after_hours=n,flag=flag) for n,flag in pairs],reason="Alarm")
    threat("watch",(2,"bell"),(72,"search"),(75,"reinforcements"))
    threat("alarm",(2,"warning"),(6,"storm"))
    def sail(key,receipt,hours,ok=True):
        return turn(key,"travel",receipt,"coastal_passage",TEMPLE,PORT,hours,reason="Booked passage",accessible=True,ok=ok)
    sail("bad","bad",-1,False)
    turn("skip","travel","skip","coastal_passage",DOCK,PORT,1,reason="No link",accessible=True,ok=False)
    result=sail("out","out",72)
    assert result["hours"]==6 and result["interrupted"] and result["region"]=="aegyptus"
    assert [x["flag"] for x in result["events"]]==["warning","bell","storm"]
    assert read()["journey"]["remaining"]==66
    assert sail("retry","out",72)["already_applied"]
    sail("closed","closed",1,False)
    turn("jump","set_current_region","italia",ok=False)
    turn("clear","set_world_flag","storm",False)
    sail("over","over",67,False)
    assert sail("land","land",66)["region"]=="iudaea"
    assert read()["location"]==PORT and not read()["journey"]
    rest=turn("rest","rest_party","night",kind="long")
    assert [x["flag"] for x in rest["events"]]==["reinforcements"]
    assert turn("retry-rest","rest_party","night",kind="long")["already_applied"]
    assert read()["elapsed_hours"]==80 and len(read()["events"])==5
    gt=read("snapshot")["game_state"]["game_time"]
    assert (gt["day_of_week"],gt["hour"])==("Wednesday",7)


def test_canal_and_manual_elapsed(manager):
    m=manager
    m.create_character(**BUILD)
    m.set_game_time(day_of_week="Friday",hour=24)
    m.schedule_deadline("pursuit",[dict(after_hours=1,flag="alert")],reason="Watch")
    m.set_game_time(hour=1)
    assert m.travel_status()["events"][0]["flag"]=="alert"
    assert m.get_campaign_snapshot()["game_state"]["game_time"]["day_of_week"]=="Saturday"
    result=m.travel("boat","reed_passage",TEMPLE,DOCK,6,accessible=True,reason="Ferryman")
    assert result["arrived"] and result["location"]==DOCK
    with pytest.raises(ValueError):m.local_inquiry(TEMPLE)
    with pytest.raises(ValueError):m.schedule_deadline("bad",[dict(after_hours=0,flag="bad")],reason="Watch")


@pytest.mark.parametrize("direction,status",[(1,"escaped"),(-1,"captured"),(0,"escaped")])
def test_chase_stakes_and_tie(manager,direction,status):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    npc=m.generate_named_npc("watch",level=3)["id"]
    opts=dict(opponent_ids=[npc],opposing_ability="dexterity",reason="Sprint",chase_key="gate",capture_on_loss=True)
    def mod(i):return (m.get_mechanical_actor(i)["ability_scores"]["dexterity"]-10)//2
    diff=mod(pc)-mod(npc)
    count=0
    for k in range(10000):
        key=f"trial{k}"
        delta=diff+RNGService(79).roll_d20(f"check:{key}:{pc}")-RNGService(79).roll_d20(f"check:{key}:{npc}")
        if (delta>0)-(delta<0)!=direction:continue
        result=m.resolve_check(key,[pc],"dexterity",**opts)
        count+=1
        if result["chase"]["status"]!="active":break
    assert count==(3 if direction else 12) and result["chase"]["status"]==status
    assert m.resolve_check(key,[pc],"dexterity",**opts)["already_applied"]
    assert m.get_character_sheet(pc).get("captured_by")== (npc if direction<0 else None)
    assert not m.get_mechanical_actor(pc)["is_dead"]
    with pytest.raises(ValueError):m.resolve_check("extra",[pc],"dexterity",**opts)


from dm_engine.world_catalog import WorldCatalog


@pytest.mark.parametrize("region", sorted(WorldCatalog().ids("region")))
def test_local_passages_in_both_directions(manager,region):
    m=manager
    m.set_current_region(region)
    start,end=m.get_world_catalog().region_bible(region)["location_ids"]
    route=next(r for r in m.travel_status()["routes"] if r["origin"]==start and r["destination"]==end)
    assert route["source"] and route["url"].startswith("https://") and route["uncertainty"]
    args=(route["route_id"],start,end)
    options=dict(accessible=True,reason=route["requires"])
    flag=route["blocked_by"][0]
    m.set_world_flag(flag,True)
    with pytest.raises(ValueError,match="blocked"):
        m.travel("blocked",*args,1,**options)
    m.set_world_flag(flag,False)
    departure=m.travel("depart",*args,1,**options)
    assert departure["remaining"]==route["hours"]-1
    def finish(key, src, dest, hours):
        result = m.travel(key, route["route_id"], src, dest, hours, **options)
        if route["hours"] > 72:
            assert result["interrupted"] and not result["arrived"]
            m.resolve_travel_encounter(result["encounter"]["id"], "NPC", "We met a courier.")
            result = m.travel(key+"-end", route["route_id"], src, dest, result["remaining"], **options)
        assert result["arrived"] and result["location"] == dest

    if route["hours"]>1:
        assert m.travel_status()["journey"]["destination"]==end
        finish("arrive", start, end, route["hours"]-1)
    else:
        assert departure["arrived"] and departure["location"]==end
    assert m.travel_status()["journey"] is None
    finish("return", end, start, route["hours"])
    assert m.travel_status()["elapsed_hours"]==2*route["hours"]


@pytest.mark.parametrize("new_day", [None, "Sunday"])
def test_hour_only_clock_crosses_midnight_once(manager, new_day):
    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    m.award_xp("growth", 300, "Find the jetty")
    m.apply_level_up("moon", subclass_id="circle_of_the_moon")
    m.set_game_time(hour=23)
    assert "Hour 23 (weekday unknown)" in m.get_turn_context()
    assert m.travel_status()["elapsed_hours"] == 0
    m.wild_shape("fur", pc, "wolf")
    for name in ("watch", "alarm"):
        m.schedule_deadline(name, [dict(after_hours=2, flag=name)], reason="Night patrol")
    m.set_game_time(hour=1, day_of_week=new_day)
    status = m.travel_status()
    assert status["elapsed_hours"] == 2
    assert [e["flag"] for e in status["events"]] == ["alarm", "watch"]
    assert m.wild_shape_forms(pc)["active"] is None
    assert m.get_campaign_snapshot()["game_state"]["game_time"]["day_of_week"] == new_day
    m.set_game_time(hour=1, day_of_week="Sunday")
    assert m.travel_status() == status
