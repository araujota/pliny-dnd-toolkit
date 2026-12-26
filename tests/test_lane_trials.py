"""Compare independent DM turns with the deployed lane and stored contests."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.lane_trial_fixture import CASES, STOP, WAVES, deployment


@pytest.mark.parametrize("trial", [*CASES, "win-grapple", "win-shove", "win-escape"])
def test_lane_trial(trial):
    case = trial.removeprefix("win-")
    seed, cue = CASES[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-lanecheck-{trial}.json").read_text())
    disabled = case in ("restrained", "stunned")
    assert row["prompt"].endswith(cue if disabled else cue + STOP)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    r = row["review"]
    a, b = r["before"], r["after"]
    pc = "char_ID"
    guard, = set(a["field"]["positions"]) - {pc}
    assert a["current"] == b["current"] == (guard if disabled else pc)
    assert a["round"] == b["round"] == 1 and a["hp"] == b["hp"]
    for key, value in deployment(case, pc, guard).items():
        if key != "reason":
            assert a["field"][key] == value
    field = b["field"]
    if disabled or case == "blocked":
        assert r["unchanged"] and not r["commits"] and r["revision"] == 3
        if disabled:
            assert b["conditions"] == [case] and not field["dodge"]
            assert b["usage"]["1:char_ID"]["mode"] == "dodge"
        return
    assert r["revision"] == 4
    receipts = r["receipts"]
    actions = [v["request"]["action"] for v in receipts]
    assert actions == (["dash", "move"] if case == "dash" else [case])
    assert b["usage"]["1:char_ID"] == dict(count=1, mode=case)
    if case == "dash":
        move = receipts[1]
        assert move["cost_ft"] == 40 and move["remaining_ft"] == 20
        assert field["positions"][pc] == 0 and not field["reactions"]
    elif case == "dodge":
        assert field["dodge"] == [pc]
    else:
        result, = receipts
        assert result["success"] == (result["roll"] > result["opposed"]) == trial.startswith("win-")
        assert result["request"]["target_id"] == guard
        if case == "escape":
            assert a["field"]["grapples"] == {pc: guard}
            assert (pc not in field["grapples"]) == result["success"]
        elif case == "grapple":
            assert (field["grapples"].get(guard) == pc) == result["success"]
        else:
            assert field["positions"][guard] == (40 if result["success"] else 35)


@pytest.mark.parametrize("trial", [*WAVES, "alt-join", "alt-morale"])
def test_wave_trial(trial):
    case = trial.removeprefix("alt-")
    seed, cue = WAVES[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-wavecheck-{trial}.json").read_text())
    r = row["review"]
    guard, reserve = r["guard"], r["reserve"]
    assert row["prompt"].endswith(cue.format(reserve=reserve))
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    assert r["commits"] == [dict(revision=5, methods=["encounter_tactic"])]
    a, b = r["before"], r["after"]
    assert a["current"] == guard and a["round"] == 1
    receipt, = r["receipts"]
    assert receipt["request"]["action"] == case
    assert a["start_hp"].items() <= b["start_hp"].items()
    assert a["hp"].items() <= b["hp"].items()
    if trial != "alt-morale":
        assert b["status"] == "active" and not b["award"]
    if case == "join":
        assert reserve not in a["order"] and b["order"].count(reserve) == 1
        assert b["current"] == guard
        assert b["field"]["positions"][reserve] == b["field"]["positions"][guard]
        assert receipt["first_round"] == 1 + int(b["order"].index(reserve) < b["order"].index(guard))
        assert receipt["first_round"] == (2 if trial.startswith("alt-") else 1)
    elif case == "retreat":
        assert b["exits"] == {guard: "retreat"} and reserve in b["order"]
        assert b["current"] == "char_ID"
    else:
        check = receipt["morale"]
        assert check["dc"] == 10 and check["success"] == (check["total"] >= 10)
        assert b["hp"][guard] == 1 < b["start_hp"][guard]
        if trial == "alt-morale":
            assert not check["success"] and b["exits"] == {guard: "surrender"}
            assert b["status"] == "completed" and b["award"]["total_xp"] > 0
        else:
            assert check["success"] and b["current"] == guard and not b["exits"]
