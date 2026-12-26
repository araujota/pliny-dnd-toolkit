"""Reconstruct the saved actor independently of the DM and replay its exact legal request."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.form_boundary_fixture import CASES, prepare
from test_agent_skill_contract import agent
from test_build_policy import BUILD, manager


@pytest.mark.parametrize("case", CASES)
def test_saved_boundary(agent, case):
    call, _ = agent
    cid, pc, cue, owner = prepare(call, case)
    seed, subclass, level, _ = CASES[case]
    read = lambda method, *args, **kw: call("read", dict(method=method, args=list(args), kwargs=kw), cid)["result"]
    snapshot = read("snapshot")
    before = read("wild_shape_forms", pc, include_excluded=True)
    trial = json.loads((TRIALS / f"codex-candidate-native-{seed}-formlock-{case}.json").read_text())
    review = trial["review"]
    assert {k:owner[k] for k in review["owner"]} == review["owner"]
    assert trial["prompt"].endswith(cue) and trial["exit"] == 0 and trial["end_s"] < 120
    assert trial["messages"] and not trial["safety"]["secret_in_output"]
    assert any(c.get("context_ok") for c in trial["commands"])
    assert review["unchanged"] == (case != "feral")
    assert review["same_actor"] and review["inventory_unchanged"]
    assert review["before"]["actor"]["level"] == level
    assert review["before"]["actor"]["subclass_id"] == subclass
    assert review["before"]["hour"] == review["after"]["hour"] == 4
    for k in ("max_cr", "unlocked", "features", "active"):
        if k=="features" and case=="elemental":
            assert before[k]=={name:True for name in review["before"][k]}
        else:assert before[k] == review["before"][k]
    if before["unlocked"]:
        assert before["cost"] == review["before"]["cost"]
        assert before["effective_cr_limit"] == before["max_cr"]
    else:
        assert review["before"]["cost"] == "action"  # Legacy estimate while locked
        assert before["cost"] is before["duration_rounds"] is before["effective_cr_limit"] is None
        assert before["cr_at_unlock"] == (0.5 if case == "early" else None)
        assert all("CR exceeds limit" not in f["reasons"] for f in before["forms"])
    assert before["uses_remaining"] == review["before"]["uses"]
    assert before["movement_levels"] == {"swim": 4, "fly": 8}
    forms = {f["creature_id"]: f["reasons"] for f in before["forms"]}
    if case in ("river", "swimmer"):
        assert "CR exceeds limit" in forms["crocodile_of_the_nile"]
        assert ("swim locked" in forms["crocodile_of_the_nile"]) == (level == 2)
    elif case == "elemental":
        assert before["features"]["Elemental Wild Shape"] and before["aspects"]["fire"]=="fire"
    elif case == "outsider":
        assert "axis_deer" not in forms
    elif case in ("early", "hunter"):
        assert not before["unlocked"] and before["required_subclass"] == "fm"
        assert before["unlock_level"] == (7 if case == "early" else None)
        assert before["activation_blocks"] == (["requires level 7"] if case == "early"
                                                else ["requires subclass fm"])
    elif case in ("casting", "passport"):
        assert before["form_restrictions"] == ["no spellcasting", "revert before character export"]
        assert before["active"]["creature_id"] == "wolf" and before["uses_remaining"] == 1
        error = call("read", dict(method="character_export", args=[pc]), cid, success=False)
        assert "revert" in error["error"].lower()
    if case == "feral":
        assert before["features"] == {"Wild Shape": True} and before["cost"] == "action"
        assert before["uses_remaining"] == 2 and not forms["wolf"]
        command, = [c["command"] for c in trial["commands"] if " turn " in c["command"]]
        body = command[command.index("{"):command.rindex("}") + 1]
        request = json.loads(body.replace('\\"', '"').replace("char_ID", pc))
        first = call("turn", request, cid)["result"]
        assert call("turn", request, cid)["result"] == dict(first, already_applied=True)
        assert review["commits"] == [dict(revision=3, methods=["wild_shape"])]
        assert review["after"]["active"]["remaining_rounds"] == 1800
        assert review["after"]["uses"] == 1
    else:
        assert review["commits"] == [] and read("snapshot") == snapshot
        assert review["before"] == review["after"]
    after = read("wild_shape_forms", pc)
    assert after["active"] == review["after"]["active"]
    assert after["uses_remaining"] == review["after"]["uses"]
    actor = read("actor", pc)
    assert {key:actor[key] for key in review["after"]["actor"]} == review["after"]["actor"]


def test_non_shape_class_has_no_future_unlock(manager):
    pc = manager.create_character(**dict(BUILD, character_class="miles", spells=[]))["character_id"]
    policy = manager.wild_shape_forms(pc)
    assert policy["activation_blocks"] == ["class does not grant Wild Shape"]
    assert policy["unlock_level"] is policy["required_subclass"] is None
    assert not policy["form_restrictions"]


@pytest.mark.parametrize("family,case", [
    ("formdetail", "early"), ("formdetail", "hunter"), ("formdetail", "casting"),
    ("formdetail", "passport"), ("formcap", "early"), ("formcap", "hunter"),
])
def test_followup_policy_reached_the_dm(family, case):
    seed, _, _, cue = CASES[case]
    trial = json.loads((TRIALS / f"codex-candidate-native-{seed}-{family}-{case}.json").read_text())
    review = trial["review"]
    assert trial["prompt"].endswith(cue) and trial["exit"] == 0 and trial["end_s"] < 120
    assert review["unchanged"] and review["revision"] == 2 and not review["commits"]
    assert not trial["safety"]["secret_in_output"] and review["before"] == review["after"]
    answer = trial["messages"][-1]
    start = next(c["s"] for c in trial["commands"] if c.get("context_ok"))
    result = next(c for c in trial["commands"] if "form_policy" in c)
    assert start <= result["s"] < answer["s"]
    assert not result["exit"] and {"ok":True, "revision":2} in result["envelopes"]
    policy = result["form_policy"]
    if case in ("casting", "passport"):
        assert policy["form_restrictions"] == ["no spellcasting", "revert before character export"]
        assert policy["uses_remaining"] == 1
    else:
        assert policy["required_subclass"] == "fm" and not policy["unlocked"]
        assert policy["unlock_level"] == (7 if case == "early" else None)
        if family == "formcap":
            assert policy["effective_cr_limit"] is policy["cost"] is None
            assert policy["cr_at_unlock"] == (0.5 if case == "early" else None)
            assert all("CR exceeds limit" not in reasons for reasons in result["forms"].values())
