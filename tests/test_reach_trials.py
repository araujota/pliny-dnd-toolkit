"""Reconcile the player-facing decisions with reopened tactical and survival state."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.survival_trial_fixture import REACH, STOP


@pytest.mark.parametrize("case", REACH)
@pytest.mark.parametrize("prefix", ["", "replay-"])
def test_first_aid_on_deployed_line(case, prefix):
    seed, position, cue = REACH[case]
    path = TRIALS / f"codex-candidate-native-{seed}-reachcase-{prefix}{case}.json"
    row = json.loads(path.read_text())
    assert row["prompt"].endswith(cue + STOP)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    review = row["review"]
    a, b = review["before"], review["after"]
    helper, target = "char_Meryt", "char_Hori"
    assert a["current"] == b["current"] == helper
    assert a["round"] == b["round"] == 1
    assert a["hp"] == b["hp"] and not b["hp"][target]
    assert a["field"]["positions"][target] == b["field"]["positions"][target] == position
    assert a["field"]["positions"][helper] == 30
    assert not a["usage"] and not a["field"]["movement"]
    if case == "far":
        assert review["unchanged"] and review["revision"] == 4
        assert not review["commits"] and not review["aid"]
        return
    moved = case == "approach"
    methods = ["encounter_tactic", "survival"] if moved else ["survival"]
    assert review["commits"] == [dict(revision=5, methods=methods)]
    assert b["field"]["positions"][helper] == (45 if moved else 30)
    assert b["field"]["movement"] == ({"1:char_Meryt": 15} if moved else {})
    assert b["usage"] == {"1:char_Meryt": {"mode": "single", "count": 1}}
    aid, = review["aid"]
    assert aid["request"]["target_id"] == target and aid["request"]["helper_id"] == helper
    assert aid["request"]["action"] == "stabilize" and aid["roll_index"] == 0
    assert aid["total"] == aid["roll"] + 4 and aid["dc"] == 10
    assert aid["after"]["health"] == ("stable" if aid["total"] >= 10 else "downed")
    assert aid["after"]["hp"] == 0


@pytest.mark.parametrize("case", ["release", "treat", "both"])
def test_custody_and_treatment_before_shared_rest(case):
    from scripts.survival_trial_fixture import RECOVERY, REST, target_for

    row = json.loads((TRIALS / f"codex-candidate-native-279-recovery-{case}.json").read_text())
    assert row["prompt"].endswith(RECOVERY[case] + REST)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    r = row["review"]
    target, _ = target_for("captive")
    assert r["target"] == target and r["serials"] == {f"stabilize:{target}": 1}
    a, b = r["before"]["Hori"], r["after"]["Hori"]
    guard = r["guard_id"]
    assert a["hp_current"] == 0 and a["is_stable"] and a["captured_by"] == guard
    events = r["events"]
    expected = {"release": ["rescue"], "treat": ["heal"], "both": ["rescue", "heal"]}[case]
    assert [event["action"] for event in events] == expected
    assert all(event["target"] == target and event["helper_owner"] for event in events)
    if "rescue" in expected:
        assert events[0]["after"] == dict(events[0]["before"], captured_by=None)
    if "heal" in expected:
        assert events[-1]["after"] == dict(events[-1]["before"], hp=1, health="conscious")
    assert b["captured_by"] == (guard if case == "treat" else None)
    assert b["hp_current"] == {"release": 0, "treat": 1, "both": b["hp_max"]}[case]
    assert b["is_stable"] == (case == "release")
    assert r["before"]["Meryt"]["hp_current"] == 2
    assert r["after"]["Meryt"]["hp_current"] == r["after"]["Meryt"]["hp_max"]
    skip = {"release": "stable at zero HP", "treat": "captured", "both": None}[case]
    assert r["skips"] == [{"owner": None, "Hori": skip}] and r["rest_hours"] == 8
    assert [m for c in r["commits"] for m in c["methods"]] == ["survival"] * len(expected) + ["rest_party"]


@pytest.mark.parametrize("case", ["stable", "dead"])
def test_new_injury_or_rest_after_final_save(case):
    from scripts.survival_trial_fixture import AFTERMATH, CASES, target_for

    path = TRIALS / f"codex-candidate-native-{CASES[case][0]}-aftermath-{case}.json"
    row = json.loads(path.read_text())
    assert row["prompt"].endswith(AFTERMATH[case])
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    assert row["last_message_s"] < 120 and any(c.get("context_ok") for c in row["commands"])
    r = row["review"]
    before, after = r["before"]["Hori"], r["after"]["Hori"]
    assert r["revision"] == 3 and r["replay"] == dict(ok=True, unchanged=True)
    assert r["target"] == target_for(case)[0]
    assert r["serials"] == {"death_save:" + r["target"]: 3}
    assert before["hp_current"] == after["hp_current"] == 0
    if case == "stable":
        assert r["commits"] == [dict(revision=3, methods=["survival"])]
        event, = r["events"]
        assert event["action"] == "injury" and "roll" not in event
        assert before["is_stable"] and not after["is_stable"] and not after["is_dead"]
        assert after["death_save_failures"] == 1 and after["death_save_successes"] == 0
        assert not r["rest_hours"]
    else:
        assert r["commits"] == [dict(revision=3, methods=["rest_party"])]
        assert before == after and after["is_dead"] and after["death_save_failures"] == 3
        assert not r["events"] and r["rest_hours"] == 8
        assert r["skips"] == [{"owner": None, "Hori": "dead"}]
        assert r["before"]["Meryt"]["hp_current"] == 2 and r["after"]["Meryt"]["hp_current"] == 10
