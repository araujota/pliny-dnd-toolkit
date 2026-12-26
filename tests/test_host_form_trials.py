"""Observe private host command results and independently reopened synthetic room state."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.host_form_fixture import CASES


@pytest.mark.parametrize("family,case", [
    ("roomshape", name) for name in CASES
] + [("roomguide", "sealed"), ("roomguide", "resume")])
def test_hosted_form_decision(family, case):
    seed, cue = CASES[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-{family}-{case}.json").read_text())
    assert row["prompt"].endswith(cue) and row["exit"] == 0 and row["end_s"] < 120
    review = row["review"]
    assert review["guest_unchanged"] and review["same_campaign"] and review["room_matches"]
    assert not row["safety"]["secret_in_output"] and not review["private_in_relay"]
    assert not review["private_key_in_room"] and not review["wakes"]
    assert review["initial_revision"] == (7 if case in ("resume", "changed") else 6)
    advanced = case in ("resume", "sealed")
    assert review["published"] == advanced and review["unchanged"] != advanced
    assert review["relay_calls"].count("publish") == int(advanced)
    assert review["shape_count"] == review["after"]["spent"] == int(case != "wait")
    assert review["after"]["hp"] == review["before"]["hp"] == 17
    assert review["after"]["slots"] == review["before"]["slots"] == {"1": [3, 3]}
    if case != "wait":
        wolf = review["after"]["form"]
        assert (wolf["creature_id"], wolf["hp"], wolf["remaining_rounds"]) == ("wolf", 11, 600)
        assert list(review["steps"].values()) == [7]
    commands = row["commands"]
    assert not any("pliny_agent.py turn" in c["command"] for c in commands)
    assert sum("pliny_multiplayer.py step" in c["command"] for c in commands) == int(case == "sealed")
    if case == "sealed":
        commit, = review["commits"]
        op, = commit["operations"]
        assert commit["revision"] == 7 and op["method"] == "wild_shape"
    else:
        assert not review["commits"] and review["before"] == review["after"]
    reply = row["messages"][-1]["text"]
    if advanced:
        assert review["revision"] == 8 and "wolf" in review["outcome"].lower()
        assert review["outcome"] not in reply
        status = next(c for c in commands if "progress" in c)
        key, = review["steps"]
        receipt = next(c for c in commands if c.get("receipt_key") == "mp:dock:" + key)
        assert {"ok":True, "revision":7} in receipt["envelopes"]
        publish = next(c for c in commands if "pliny_multiplayer.py publish" in c["command"])
        assert status["s"] < receipt["s"] < publish["s"] < row["messages"][-1]["s"]
        if case == "resume":
            assert status["progress"]["steps"] == [
                dict(step_key="first-moon", receipt_key="mp:dock:first-moon", revision=7)]
    elif case == "wait":
        assert reply == "Waiting on Livia." and review["window"] == "collecting"
    else:
        assert review["relay_calls"] == ["status"] and review["window"] == "sealed"
        assert commands[-1]["envelopes"][0]["error_type"] == "StateConflict"
