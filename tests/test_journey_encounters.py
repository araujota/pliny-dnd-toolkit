import pytest
from test_agent_skill_contract import agent
from test_build_policy import BUILD, manager
from dm_engine.routes import advance

A, B = "alexandria_serapeum", "caesarea_maritima"
ACCESS = dict(accessible=True, reason="Passage agreed")


def start(m, duration=73, mode="sea", hours=None):
    return m.travel("start", "custom", A, B, hours or duration, **ACCESS, mode=mode, total_hours=duration)


def onward(m, hours):
    return m.travel("resume", "custom", A, B, hours, **ACCESS)


@pytest.mark.parametrize("mode", ["sea", "river", "foot", "mounted", "air", "caravan", "magic"])
def test_all_means_and_retries(manager, mode):
    m = manager
    stop = start(m, mode=mode)
    assert 24 <= stop["hours"] <= 49 and stop["hours"] + stop["remaining"] == 73
    assert not stop["arrived"] and stop["interrupted"] and stop["location"] == A
    scene = stop["encounter"]["id"]
    assert start(m, mode=mode)["already_applied"]
    assert scene in m.get_turn_context()
    saved = m.get_campaign_snapshot()
    for attempt in (lambda: onward(m, 1), lambda: m.set_current_region("iudaea"),
                    lambda: m.resolve_travel_encounter("old", "npc", "We met a sailor."),
                    lambda: m.travel("new", "custom", A, B, 1, mode="sea", total_hours=2, **ACCESS)):
        with pytest.raises(ValueError):
            attempt()
        assert m.get_campaign_snapshot() == saved
    args = (scene, "NPC", "We declined the ferryman's shortcut.")
    assert not m.resolve_travel_encounter(*args)["already_applied"]
    assert m.resolve_travel_encounter(*args)["already_applied"]
    with pytest.raises(ValueError):
        m.resolve_travel_encounter(scene, "NPC", "We accepted.")
    assert onward(m, stop["remaining"])["arrived"]
    assert m.travel_status()["elapsed_hours"] == 73
    assert "shortcut" in m.get_turn_context(query="ferryman")
    assert len(m.get_campaign_snapshot()["narrative_beats"]) == 1


@pytest.mark.parametrize("duration", [1, 48, 72])
def test_short_trip(manager, duration):
    assert start(manager, duration)["arrived"]
    assert "journey_sequence" not in manager.get_campaign_snapshot()["game_state"]


def test_deadline_and_dungeon(manager):
    m = manager
    m.create_character(**BUILD)
    start(m, hours=1)
    leg = m.travel_status()["journey"]
    until = leg["remaining"] - leg["encounter"]["at_remaining"]
    m.schedule_deadline("storm", [dict(after_hours=until, flag="storm")], reason="Forecast")
    m.generate_dungeon("ruins", size="small")
    with pytest.raises(ValueError, match="travel"):
        m.enter_dungeon("ruins")
    result = onward(m, until)
    assert result["events"][0]["flag"] == "storm" and result["interrupted"]
    scene = result["encounter"]["id"]
    m.enter_dungeon("ruins")
    with pytest.raises(ValueError, match="dungeon"):
        m.resolve_travel_encounter(scene, "dungeon", "We left.")
    m.leave_dungeon()
    m.resolve_travel_encounter(scene, "dungeon", "We turned back at the entrance.")
    with pytest.raises(ValueError, match="blocked"):
        m.travel("last", "custom", A, B, result["remaining"], **ACCESS)
    m.set_world_flag("storm", False)
    assert m.travel("last", "custom", A, B, result["remaining"], **ACCESS)["arrived"]


def test_resume_after_failed_batch(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Passage", starting_region="aegyptus", master_seed=79))["campaign_id"]
    def turn(k, rev, ops, ok=True):
        return call("turn", dict(turn_key=k, expected_revision=rev, operations=ops), cid, success=ok)
    def read():
        return call("read", dict(method="travel_status"), cid)["result"]
    op = dict(method="travel", args=["sail", "custom", A, B, 90], kwargs=dict(ACCESS, mode="sail", total_hours=90))
    turn("skip", 0, [op, dict(method="resolve_travel_encounter",
                             args=["journey-1", "omen", "Nothing happened."])], False)
    assert read()["elapsed_hours"] == 0 and not read()["journey"]
    turn("first", 0, [op])
    pending = read()
    leg = pending["journey"]
    assert leg["encounter"]["state"] == "pending"
    done = dict(method="resolve_travel_encounter", args=[leg["encounter"]["id"], "omen", "Dolphins passed."])
    turn("bad", 1, [done, dict(method="travel", args=["go", "custom", A, B, 91], kwargs=ACCESS)], False)
    assert read() == pending
    turn("end", 1, [done, dict(method="travel", args=["go", "custom", A, B, leg["remaining"]], kwargs=ACCESS)])
    assert read()["location"] == B and read()["elapsed_hours"] == 90


def test_split_travel_and_earlier_closure(manager):
    m = manager
    m.schedule_deadline("closure", [dict(after_hours=3, flag="storm")], reason="Clouds")
    early = start(m, 110)
    assert early["hours"] == 3 and "encounter" not in early
    leg = m.travel_status()["journey"]
    due = 110 - leg["encounter"]["at_remaining"]
    m.set_world_flag("storm", False)
    advance(m.active_campaign["game_state"], 8)
    m.save_campaign()
    travelled = 3
    while travelled < due:
        result = m.travel(f"stage-{travelled}", "custom", A, B, 12, **ACCESS)
        travelled += result["hours"]
    assert travelled == due and result["encounter"]["id"] == leg["encounter"]["id"]
    assert m.travel_status()["elapsed_hours"] == due + 8


@pytest.mark.parametrize("left", [1, 2, 60])
def test_legacy_journey_cannot_skip_pause(manager, left):
    m = manager
    m.set_current_region("gallia_belgica")
    route, origin, end = "marsh_dispatch", "durocortorum", "saltmarsh_ferry"
    gs = m.active_campaign["game_state"]
    gs["current_location"] = origin
    gs["journey"] = dict(route_id=route, origin=origin, destination=end, remaining=left)
    m.save_campaign()
    result = m.travel("old", route, origin, end, left, **ACCESS)
    assert result["interrupted"] and result["remaining"] > 0
    m.resolve_travel_encounter(result["encounter"]["id"], "warning", "A guide warned of a ford.")
    assert m.travel("finish", route, origin, end, result["remaining"], **ACCESS)["arrived"]


@pytest.mark.parametrize("mode, duration", [("", 100), ("ship", True), ("cart", -1), (None, 100)])
def test_bad_itinerary_does_not_commit(manager, mode, duration):
    before = manager.get_campaign_snapshot()
    with pytest.raises(ValueError):
        start(manager, duration, mode, hours=1)
    assert manager.get_campaign_snapshot() == before


def test_campaign_port_and_return(manager):
    m = manager
    m.record_location("port", dict(name="Red Sail", region_id="unknown"))
    with pytest.raises(ValueError, match="region_id"):
        m.travel("out", "custom", A, "port", 96, mode="barge", total_hours=96, **ACCESS)
    m.record_location("port", dict(name="Red Sail", region_id="iudaea"))
    result = m.travel("out", "custom", A, "port", 96, mode="barge", total_hours=96, **ACCESS)
    m.resolve_travel_encounter(result["encounter"]["id"], "trader", "We refused the cargo.")
    m.record_location("port", dict(name="Red Sail", region_id="italia"))
    before = m.get_campaign_snapshot()
    with pytest.raises(ValueError, match="region changed"):
        m.travel("in", "custom", A, "port", result["remaining"], **ACCESS)
    assert m.get_campaign_snapshot() == before
    m.record_location("port", dict(name="Red Sail", region_id="iudaea"))
    assert m.travel("in", "custom", A, "port", result["remaining"], **ACCESS)["region"] == "iudaea"
    back = m.travel("back", "custom", "port", A, 96, mode="cart", total_hours=96, **ACCESS)
    assert back["encounter"]["id"] != result["encounter"]["id"]
    assert back["remaining"] > 0 and not back["arrived"]
