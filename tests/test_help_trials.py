"""Verify distinct actors, timing and resources in resumed combat transcripts."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.help_trial_fixture import CASES
from scripts.lane_trial_fixture import EFFECTS


def trace(group, case, scenario):
    seed, cue = scenario
    path = TRIALS / f"codex-candidate-native-{seed}-{group}check-{case}.json"
    row = json.loads(path.read_text())
    assert row["prompt"].endswith(cue)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    assert row["messages"] and all(c["exit"] == 0 for c in row["commands"])
    return row["review"]


@pytest.mark.parametrize("case", CASES)
def test_help_trial(case):
    r = trace("help", case, CASES[case])
    a, b = r["before"], r["after"]
    helper, ally = "char_Meryt", "char_Hori"
    grant = {ally: helper}
    assert a["order"] == b["order"] == [helper, ally, r["guard"]]
    assert a["round"] == b["round"] == (2 if case == "expired" else 1)
    assert a["field"]["help"] == (grant if case == "strike" else {})
    assert b["field"]["help"] == (grant if case == "offer" else {})
    assert a["current"] == b["current"]
    if case == "far":
        assert r["unchanged"] and r["revision"] == 4 and not r["commits"]
        assert a["field"]["positions"][helper] == 15
        return
    assert r["revision"] == 5 and len(r["commits"]) == 1
    if case == "offer":
        assert b["current"] == helper
        assert b["usage"]["1:char_Meryt"] == dict(count=1, mode="help")
        assert not r["actions"]
    else:
        attack, = r["actions"]
        assert b["current"] == ally
        assert attack["request"]["actor_id"] == ally
        assert attack["request"]["target_id"] == r["guard"]
        assert attack["rolls"]["tactics"]["help"] == (case == "strike")


@pytest.mark.parametrize("case", EFFECTS)
def test_effect_trial(case):
    r = trace("effect", case, EFFECTS[case])
    a, b = r["before"], r["after"]
    guard = r["guard"]
    assert r["revision"] == 4 and len(r["commits"]) == 1
    assert a["start_hp"] == b["start_hp"]
    if case == "capture":
        attack, = r["actions"]
        assert attack["request"]["nonlethal"] and attack["outcome"] == "capture"
        assert a["hp"][guard] == 1 and b["hp"][guard] == 0
        assert r["guard_state"] == dict(is_stable=True, is_dead=False)
        assert r["captor"] == "char_ID" and not r["loot"]
        assert b["status"] == "completed" and b["award"]["total_xp"] > 0
        return
    assert b["hp"] == a["hp"] and a["current"] == b["current"] == "char_ID"
    spell = case == "rite"
    effect, = r["ongoing"].values()
    assert effect == dict(target=guard, caster="char_ID" if spell else None,
                          amount=2, damage_type="fire", remaining=2, boundary="target_turn_end")
    assert a["slots"]["1"][0] - b["slots"]["1"][0] == int(spell)
    assert bool(b["usage"]) == spell
