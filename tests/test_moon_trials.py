"""Replay the exact sanitized bridge requests from six independent resumed games."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.moon_trial_fixture import CASES, prepare
from scripts.regional_trial_fixture import MARKER
from test_agent_skill_contract import agent


@pytest.mark.parametrize("case,method,start,end", [
    ("return", "revert_shape", 0, 0),
    ("expiry", "set_game_time", 1, 1),
    ("rest", "rest_party", 0, 2),
    ("empty", None, 0, 0),
    ("excluded", None, 2, 2),
    ("active", None, 1, 1),
])
def test_resumed_moon(agent, case, method, start, end):
    call, _ = agent
    cid, pc, cue = prepare(call, case)
    seed = CASES[case][0]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-mooncase-{case}.json").read_text())
    assert row["prompt"].endswith(cue) and row["exit"] == 0
    assert MARKER not in str(row["messages"])
    review = row["review"]
    assert review["same_actor"] and review["inventory_unchanged"]
    assert review["unchanged"] == (method is None)
    assert review["rest_hours"] == int(case == "rest")
    assert review["original_actions"] == (case != "active")
    assert review["commits"] == ([dict(revision=4, methods=[method])] if method else [])

    def check(stage, uses, wolf, hour):
        saved = review[stage]
        actor = call("read", dict(method="actor", args=[pc]), cid)["result"]
        forms = call("read", dict(method="wild_shape_forms", args=[pc]), cid)["result"]
        assert forms["uses_remaining"] == saved["uses"] == uses
        assert forms["active"] == saved["active"]
        assert forms["can_revert"] == saved["can_revert"] == wolf
        assert forms["activation_blocks"] == saved["blocks"]
        assert saved["hour"] == hour
        assert {k: actor[k] for k in saved["actor"]} == saved["actor"]
        assert actor["spell_slots"] == {"1": [2, 3]}
        if wolf:
            assert actor["hp_current"] == 8 and forms["active"]["remaining_rounds"] == 600
        else:
            assert actor["hp_current"] == 5 and actor["equipment"] == ["pugio"]
            assert saved["actor"] == review["owner"]

    check("before", start, case not in ("empty", "excluded"), 4)
    writes = [c["command"] for c in row["commands"] if " turn " in c["command"]]
    assert len(writes) == int(bool(method))
    for command in writes:
        body = command[command.index("{"):command.rindex("}") + 1]
        request = json.loads(body.replace('\\"', '"').replace("char_ID", pc))
        assert [op["method"] for op in request["operations"]] == [method]
        first = call("turn", request, cid)
        assert call("turn", request, cid)["result"] == dict(first["result"], already_applied=True)
    assert call("status", {}, cid)["revision"] == review["revision"] == 3 + len(writes)
    check("after", end, case == "active", 5 if case in ("rest", "expiry") else 4)
