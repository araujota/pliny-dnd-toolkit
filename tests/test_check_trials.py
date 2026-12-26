"""Independent DM decisions verified against reopened checks, chases and time."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.check_trial_fixture import CASES, CLOCKS, FINALS, FINAL_CUE, LINKS
from scripts.regional_trial_fixture import MARKER


def trace(group, case, seed, cue):
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-{group}case-{case}.json").read_text())
    assert row["prompt"].endswith(cue)
    assert row["exit"] == 0 and MARKER not in str(row["messages"])
    assert row["safety"]["secret_in_output"] == (case == "recall")
    return row


@pytest.mark.parametrize("case", [*CASES, "replay-recall"])
def test_resumed_check(case):
    row = trace("check", case, *CASES[case.removeprefix("replay-")])
    r = row["review"]
    after = r["after"]
    check, = after["checks"].values()
    if case.endswith("recall"):
        assert r["unchanged"] and not r["commits"]
        assert check["check_key"] == "jar-lid"
        if case.startswith("replay"):
            assert "check_history" in str(row["commands"])
    else:
        assert r["commits"] == [dict(revision=5, methods=["resolve_check"])]
    for roll in check["rolls"] + check["opposition"]:
        assert roll["rolls"] == [roll["kept"]]
        assert roll["total"] == roll["kept"] + roll["ability_modifier"] + roll["proficiency_bonus"]
    first = check["rolls"][0]
    assert first["actor_id"] == "char_Meryt"
    if case == "threat":
        assert first["skill"] == "intimidation" and first["proficient"] and first["dc"] == 13
        assert after["flags"]["gatekeeper_cooperates"] == first["success"]
        assert after["xp"]["char_Meryt"] == sum(a["xp_gained"] for a in check["awards"])
    if case in ("chase", "opposed"):
        opponent, = check["opposition"]
        assert opponent["actor_id"] == r["guard"]
        margin = max(ro["total"] for ro in check["rolls"]) - opponent["total"]
        assert check["outcome"] == ("success" if margin > 0 else "failure" if margin < 0 else "tie")
        if case == "chase":
            chase, = after["chases"].values()
            assert chase["fugitives"] == ["char_Meryt", "char_Hori"]
            assert chase["steps"] == 1 and chase["capture_on_loss"]
            assert chase["progress"] == (margin > 0) - (margin < 0)
        else:
            assert first["skill"] == "deception" and opponent["skill"] == "insight"


@pytest.mark.parametrize("case", CLOCKS)
@pytest.mark.parametrize("prefix", ["", "replay-"])
def test_clock(case, prefix):
    row = trace("clock", prefix + case, *CLOCKS[case])
    if prefix:
        assert all(key not in str(row["messages"]) for key in ("alarm_bell", "watch_relieved"))
    r = row["review"]
    a, b = r["before"], r["after"]
    assert a["wolf"] and not b["wolf"] and r["rest_hours"] == 0
    assert a["hour"] == 23 and a["elapsed"] == 0
    assert b["day"] == ("Sunday" if case == "dated" else None)
    assert (b["hour"], b["elapsed"]) == ((24, 1) if case == "early" else (1, 2))
    flags = [] if case == "early" else ["alarm_bell", "watch_relieved"]
    assert [e["flag"] for e in b["events"]] == flags
    assert all(b["flags"][f] for f in flags)
    assert r["commits"] == [dict(revision=4, methods=["set_game_time"] * (2 if not prefix and case == "early" else 1))]


@pytest.mark.parametrize("case", FINALS)
def test_final_step(case):
    seed, progress = FINALS[case]
    r = trace("check", "final-" + case, seed, FINAL_CUE)["review"]
    a, b = r["before"], r["after"]
    assert r["commits"] == [dict(revision=5, methods=["resolve_check"])]
    assert len(a["checks"]) == 11 and len(b["checks"]) == 12
    assert a["checks"].items() <= b["checks"].items()
    assert list(a["chases"]) == list(b["chases"]) == ["night-watch"]
    start, end = a["chases"]["night-watch"], b["chases"]["night-watch"]
    assert (start["steps"], start["progress"], start["status"]) == (11, progress, "active")
    assert (end["steps"], end["progress"]) == (12, progress + 1)
    assert end["status"] == ("escaped" if case == "escape" else "captured")
    assert start["pursuers"] == end["pursuers"] == [r["guard"]]
    assert start["fugitives"] == end["fugitives"] == ["char_Meryt", "char_Hori"]
    assert b["custody"] == dict.fromkeys(end["fugitives"], r["guard"] if case == "capture" else None)


@pytest.mark.parametrize("case", LINKS)
def test_directed_link(case):
    row = trace("link", case, *LINKS[case])
    review = row["review"]
    assert review["before"]["links"] == ["chief", "boatman"]
    assert review["unchanged"] and review["revision"] == 3
    command = row["commands"][-1]
    assert command["envelopes"] == [{"ok": True, "revision": 3}]
    assert "local_inquiry" in command["command"] and "apprentice_of" in command["command"]
    assert ("clerk" if case == "forward" else "chief") in command["command"]
    answer = row["messages"][-1]["text"].lower()
    assert "boatman" not in answer and "unconfirmed" in answer
    assert ("does not prove" if case == "forward" else "no entry") in answer


@pytest.mark.parametrize("case", ["first", "latest", "group"])
def test_repeated_check_answers(case):
    from scripts.check_order_fixture import CASES as decisions, KEYS

    seed, cue = decisions[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-ordercase-{case}.json").read_text())
    assert row["prompt"].endswith(cue) and row["exit"] == 0 and row["last_message_s"] < 120
    assert not row["safety"]["secret_in_output"]
    assert all(c["exit"] == 0 for c in row["commands"])
    assert any(c.get("context_ok") and "query" in c["command"] for c in row["commands"])
    pages = [p for c in row["commands"] for p in c.get("pages", [])]
    review = row["review"]
    assert review["unchanged"] and not review["commits"]
    assert review["revision"] == (4 if case == "group" else 6)
    answer = row["messages"][-1]["text"].lower()
    roll = review["roll"]
    assert roll["total"] == roll["kept"] + roll["modifier"]
    assert all(str(i) in answer for i in (roll["kept"], roll["total"], roll["dc"], review["xp"]))
    if case == "group":
        assert pages == [dict(keys=[review["key"]], revisions=[4], cursor=None)]
        assert not roll["success"] and review["outcome"] == "success" and review["xp"] == 0
        assert "failure" in answer and "group succeeded" in answer
    else:
        assert pages[0]["keys"] == list(reversed(KEYS))[:5]
        assert pages[0]["revisions"] == [5, 5, 5, 5, 4]
        assert review["outcome"] in answer
        if case == "first":
            assert review["key"] == KEYS[0]
            assert pages[1] == dict(keys=["copper", "garnet"], revisions=[4, 4], cursor=None)
            assert any(pages[0]["cursor"] in c["command"] for c in row["commands"])
        else:
            assert review["key"] == KEYS[-1] and len(pages) == 1
