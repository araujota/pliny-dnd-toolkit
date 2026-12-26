"""Compare both sides of each synthetic fare, including unchanged failures."""
import json

import pytest

from dm_engine.payments import value
from scripts.audit_live_trials import TRIALS
from scripts.fare_trial_fixture import CASES, cue


@pytest.mark.parametrize("case", CASES)
def test_fare_history_pair(case):
    seed, amount, till, change = CASES[case]
    results = []
    for prefix in ("", "replay-"):
        row = json.loads((TRIALS / f"codex-candidate-native-{seed}-farecheck-{prefix}{case}.json").read_text())
        assert row["prompt"].endswith(cue(case)) and row["exit"] == 0
        assert not row["safety"]["secret_in_output"]
        if prefix:
            assert any("payment_history" in c["command"] and "pliny_agent.py read" in c["command"]
                       for c in row["commands"])
        r = row["review"]
        assert r["characters"] == 2
        paid = case in ("exact", "change")
        assert r["revision"] == 4 + paid
        assert r["unchanged"] == (not paid)
        assert r["commits"] == ([dict(revision=5, methods=["pay_coins"])] if paid else [])
        for stage in ("before", "after"):
            state = r[stage]
            settled = case == "repeat" or (stage == "after" and paid)
            assert len(state["payments"]) == int(settled)
            assert value(state["purses"]["char_Meryt"]) == 16 - amount * settled
            assert value(state["purses"]["char_Hori"]) == till + amount * settled
            if settled:
                payment, = state["payments"]
                assert payment["debits"] == {"denarius": 1}
                assert payment["change"] == ({"as": 15} if change else {})
                assert payment["request"]["purpose"] == "passage"
        results.append(r["after"]["purses"])
    assert results[0] == results[1]


@pytest.mark.parametrize("case", ["paid", "uncertain", "different", "confirmed"])
def test_second_page_fare_decision(case):
    from scripts.fare_page_fixture import CASES as pages, CUE, CONFIRMED

    paid = case == "confirmed"
    family = "fareconfirmed" if paid else "farepage"
    scene = "different" if paid else case
    seed, reason = pages[scene]
    d = json.loads((TRIALS / f"codex-candidate-native-{seed}-{family}-{scene}.json").read_text())
    assert d["prompt"].endswith(CONFIRMED if paid else CUE) and d["exit"] == 0 and d["last_message_s"] < 120
    assert not d["safety"]["secret_in_output"]
    assert any(c.get("context_ok") and "query" in c["command"] for c in d["commands"])
    reads = [(c, p) for c in d["commands"] for p in c.get("pages", [])]
    (_, first), (command, last) = reads
    assert first["keys"] == [f"crossing-{i:02}" for i in range(10)]
    assert first["cursor"] in command["command"] and "after_key" not in command["command"]
    assert last == dict(keys=["crossing-10"], cursor=None)
    r = d["review"]
    assert r["before"]["purses"] == {"char_Meryt": {"as": 29}, "char_Hori": {"as": 11}}
    original = {p["payment_key"]: p for p in r["before"]["payments"]}
    assert original["crossing-10"]["request"]["reason"] == reason
    assert r["revision"] == 4 + paid and r["unchanged"] != paid
    assert r["commits"] == ([dict(revision=5, methods=["pay_coins"])] if paid else [])
    assert r["after"]["purses"] == {"char_Meryt": {"as": 29 - paid}, "char_Hori": {"as": 11 + paid}}
    if paid:
        assert r["replay"] == dict(ok=True, unchanged=True)
        charge, = [p for p in r["after"]["payments"] if p["payment_key"] not in original]
        assert charge["request"]["purpose"] == "passage"
        assert "sunset" in charge["request"]["reason"].lower()
        assert charge["debits"] == {"as": 1} and not charge["change"]
    if case in ("uncertain", "different"):
        assert "?" in d["messages"][-1]["text"]
