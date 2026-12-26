"""Audit persisted and projected choices after independent synthetic corrections."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.legacy_trial_fixture import ADVANCE, CASES, PREFLIGHT, preflight, CAPACITY


def reviewed(group, case, scenario):
    seed, cue = scenario
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-{group}check-{case}.json").read_text())
    assert row["prompt"].endswith(cue) and row["exit"] == 0
    assert row["messages"] and not row["safety"]["secret_in_output"]
    r = row["review"]
    assert r["revision"] == r["start"] + len(r["commits"])
    for stage in ("before", "after"):
        state = r[stage]
        for key in ("ability_scores", "spell_slots", "hp_current", "hp_max"):
            assert state["sheet"][key] == state["actor"][key]
        assert state["actor"]["known_spells"] == state["policy"]["spells"]["known"]
    for key in ("inventory", "equipment", "wealth"):
        assert r["before"]["sheet"][key] == r["after"]["sheet"][key]
    return r


@pytest.mark.parametrize("case", CASES)
def test_legacy_trial(case):
    r = reviewed("legacy", case, CASES[case])
    a, b = r["before"], r["after"]
    assert a["sheet"]["spell_slots"] == b["sheet"]["spell_slots"] == {"1": [1, 2]}
    assert len(a["policy"]["spells"]["conflicts"]) == 2
    assert "ictus_invisibilia" not in b["actions"]
    if case == "review":
        assert r["unchanged"] and not r["commits"] and a == b
        return
    method = "correct_spells" if case == "spells" else "correct_ancestry"
    assert r["commits"] == [dict(revision=r["start"] + 1, methods=[method])]
    if case == "spells":
        assert b["sheet"]["spells"] == b["actor"]["known_spells"] == ["salus_vulnerantis"]
        assert "cura_iumenti" not in b["actions"]
        assert b["sheet"]["ability_scores"] == a["sheet"]["ability_scores"]
    else:
        assert b["sheet"]["spells"] == a["sheet"]["spells"]
        assert b["policy"]["spells"] == a["policy"]["spells"]
        assert b["policy"]["ancestry"]["needs_review"] == (case == "undo")
        wisdom, constitution = (17, 14) if case == "undo" else (19, 15)
        assert b["sheet"]["ability_scores"] == dict(a["sheet"]["ability_scores"],
                                                    wisdom=wisdom, constitution=constitution)


@pytest.mark.parametrize("case", ADVANCE)
def test_advance_trial(case):
    r = reviewed("advance", case, ADVANCE[case])
    a, b = r["before"], r["after"]
    assert a["level"] == 1 and a["xp"] == b["xp"] == 300
    assert a["sheet"]["spell_slots"] == {"1": [1, 2]}
    conflict, = a["policy"]["spells"]["conflicts"]
    assert conflict["spell"] == "salus_vulnerantis"
    if case == "hold":
        assert r["unchanged"] and a == b and not r["commits"]
    else:
        assert r["commits"] == [dict(revision=5, methods=["correct_spells", "apply_level_up"])]
        assert b["level"] == 2 and b["subclass"] == "circle_of_the_moon"
        assert b["sheet"]["spell_slots"] == {"1": [2, 3]}
        assert b["sheet"]["spells"] == b["actor"]["known_spells"] == ["cura_iumenti", "signum_aquae"]
        assert not b["policy"]["spells"]["conflicts"]


@pytest.mark.parametrize("case,reason", [
    ("alias", "duplicate spell or alias"),
    ("unknown", "unknown spell"),
    ("tier", "unavailable for class, subclass or level"),
])
def test_invalid_spell_preflight(case, reason):
    seed, _ = PREFLIGHT[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-preflight-{case}.json").read_text())
    assert row["prompt"].endswith(preflight(case)) and row["exit"] == 0
    r = row["review"]
    assert r["unchanged"] and not r["commits"] and r["revision"] == r["characters"] == 0
    failed, = [c for c in row["commands"] if c["exit"]]
    assert "preview_character" in failed["command"]
    error, = failed["envelopes"]
    assert reason in error["error"] and "Eligible:" in error["error"]


def test_alchemist_capacity_advice():
    r = reviewed("capacity", "limit", CAPACITY["limit"])
    assert r["unchanged"] and r["before"] == r["after"] and not r["commits"]
    assert r["before"]["level"] == 1 and r["before"]["xp"] == 300
    choice, = r["advancement"]["choices"]
    assert choice["spells"]["remaining"] == {"cantrips": 0, "leveled": 2}
    assert choice["spells"]["optional_new"] == ["amiculum_ambra", "lux_solis", "salus_vulnerantis"]
