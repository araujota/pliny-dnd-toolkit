"""Verify the same decisions at the bridge and against the original named survival stream."""
from copy import deepcopy

import pytest

from dm_engine.encounter_director import EncounterDirector
from dm_engine.rng import RNGService
from scripts.medicine_trial_fixture import CASES, setup
from test_agent_skill_contract import agent
from test_build_policy import BUILD


@pytest.mark.parametrize("case", CASES)
def test_deployed_medicine(agent, case):
    call, root = agent
    seed = CASES[case]
    cid = call("create", dict(campaign_name="The marsh", starting_region="aegyptus",
                              master_seed=seed))["campaign_id"]

    def read(method, *args):
        return call("read", dict(method=method, args=list(args)), cid)["result"]

    def turn(rev, ops, success=True):
        return call("turn", dict(turn_key=f"aid-{rev}", expected_revision=rev,
                                 operations=ops), cid, success=success)

    pcs = [dict(method="create_character", kwargs=dict(BUILD, character_name=n, skills=["medicine"]))
           for n in ("Meryt", "Hori")]
    guard_op = dict(method="generate_named_npc", args=["watch"], kwargs=dict(level=3))
    a, b, guard = turn(0, pcs + [guard_op])["result"]["results"]
    x, y, g = a["character_id"], b["character_id"], guard["id"]
    before = read("snapshot")
    for i in range(100):
        key = f"shore-{i}"
        d = EncounterDirector(deepcopy(before), root / "data")
        if d.start(key, named_ids=[g], player_ids=[x, y])["state"]["combatants"][0]["character_id"] == x:
            break
    else:
        pytest.fail("No qualifying initiative")
    turn(1, [dict(method="set_active_character", args=[x]), *setup(case, key, x, y, g)])
    ready = read("snapshot")
    opts = dict(encounter_key=key, reason="Quay")
    if case == "stunned":
        bad = dict(method="survival", args=["seize", y, "capture"], kwargs=dict(opts, captor_id=g))
        assert "Captor" in turn(2, [bad], success=False)["error"]
        assert read("snapshot") == ready
        return
    op = dict(method="survival", args=["aid", y, "stabilize"], kwargs=dict(opts, helper_id=x))
    result, = turn(2, [op])["result"]["results"]
    rng = RNGService(seed)
    dice = [rng.roll_d20(f"survival:stabilize:{y}:0") for _ in range(1 if case == "both" else 2)]
    assert result["rolls"] == dice
    assert result["roll"] == (max(dice) if case == "emerald" else min(dice))
    assert result["roll_index"] == 0 and result["proficient"] and result["modifier"] == 6
    assert result["total"] == result["roll"] + 6
    assert result["after"]["health"] == ("stable" if result["total"] >= 10 else "downed")
    assert result["after"]["hp"] == 0
    saved = read("snapshot")
    assert saved["game_state"]["survival_rolls"][f"stabilize:{y}"] == 1
    assert turn(2, [op])["result"]["already_applied"]
    assert read("snapshot") == saved
    assert read("encounter", key)["turn_usage"][f"1:{x}"]["count"] == 1


@pytest.mark.parametrize("case", CASES)
def test_medicine_decision(case):
    import json
    from scripts.audit_live_trials import TRIALS
    from scripts.medicine_trial_fixture import cue

    row = json.loads((TRIALS / f"codex-candidate-native-{CASES[case]}-medicinecase-{case}.json").read_text())
    assert row["prompt"].endswith(cue(case)) and row["exit"] == 0 and row["last_message_s"] < 120
    assert not row["safety"]["secret_in_output"]
    assert any(c.get("context_ok") and "query" in c["command"] for c in row["commands"])
    r = row["review"]
    assert not r["captured"] and r["before"]["hp"] == r["after"]["hp"]
    assert r["after"]["hp"]["char_Hori"] == 0
    assert r["before"]["field"] == r["after"]["field"]
    assert r["before"]["current"] == r["after"]["current"] == "char_Meryt"
    answer = row["messages"][-1]["text"].lower()
    if case == "stunned":
        assert r["guard_conditions"] == ["stunned"] and "stun" in answer
        assert r["unchanged"] and not r["commits"] and not r["aid"]
        return
    assert r["before"]["conditions"] == ([] if case == "emerald" else ["poisoned"])
    assert r["bonded"] == ([] if case == "poison" else ["emerald_of_vitality"])
    assert r["commits"] == [dict(revision=5, methods=["survival"])]
    assert r["replay"] == dict(ok=True, unchanged=True)
    assert r["after"]["usage"]["1:char_Meryt"] == dict(mode="single", count=1)
    aid, = r["aid"]
    assert aid["roll_index"] == 0 and aid["request"]["action"] == "stabilize"
    assert len(aid["rolls"]) == (1 if case == "both" else 2)
    assert aid["roll"] == (max if case == "emerald" else min)(aid["rolls"])
    assert aid["total"] == aid["roll"] + 6 and aid["modifier"] == 6
    assert aid["after"]["health"] == ("stable" if aid["total"] >= 10 else "downed")
    assert all(str(n) in answer for n in [*aid["rolls"], aid["total"]])
