"""Use the same public setup and turn boundary as the blind DM trials."""
import pytest

from scripts.turn_boundary_fixture import CASES, prepare, op
from test_agent_skill_contract import agent


@pytest.mark.parametrize("case", CASES)
def test_live_boundary(agent, case):
    bridge, root = agent
    cid, key, pc, other, _, _ = prepare(bridge, case, root / "data", 9401 + CASES.index(case))

    def read():
        return bridge("read", op("encounter", key), cid)["result"]

    def current(e):
        state = e["state"]
        return state["combatants"][state["current_turn_index"]]["character_id"]

    before = read()
    compact = bridge("read", op("compact"), cid)["result"]
    assert not compact["ongoing_more"]
    assert set(compact["ongoing"]) == set(before["ongoing"])
    for name, effect in compact["ongoing"].items():
        defenses = effect.pop("defenses")
        assert effect == before["ongoing"][name]
        assert defenses == {"immune": ["immunities"], "resist": ["resistances"],
                            "mixed": ["resistances" if name == "frost" else "vulnerabilities"]}.get(case, [])
    actor = pc if case == "save" else other
    assert current(before) == actor
    payload = dict(turn_key="end", expected_revision=3, operations=[
        op("advance_combat_turn", key, "boundary", actor_id=actor, round_no=1)])
    bridge("turn", payload, cid)
    after = read()
    assert current(after) == (other if case == "save" else pc)
    ticks = after["turn_receipts"]["boundary"]["ticks"]
    expected = {"immune": {"embers": 0}, "resist": {"embers": 2},
                "mixed": {"embers": 10, "frost": 2}, "save": {"wound": 4}, "expire": {"flame": 3}}[case]
    assert len(ticks) == len(expected)
    assert {t["effect_key"]: t["damage"] for t in ticks} == expected
    for who in (pc, other):
        loss = before["actors"][who]["hp_current"] - after["actors"][who]["hp_current"]
        assert loss == (sum(expected.values()) if who == actor else 0)
    if case == "save":
        check = ticks[0]["concentration"]
        assert check["success"] and check["dc"] == 10
    remaining = {"save": {"flame": 1}, "expire": {}}.get(case, {"embers": 1})
    assert {k: v["remaining"] for k, v in after["ongoing"].items()} == remaining
    assert before["actors"][pc]["spell_slots"] == after["actors"][pc]["spell_slots"]
    assert bridge("turn", payload, cid)["revision"] == 4
    assert read() == after


@pytest.mark.parametrize("case", CASES)
def test_recorded_boundary_pair(case):
    import json
    from scripts.audit_live_trials import TRIALS

    seed = 9401 + CASES.index(case)
    rows = [json.loads((TRIALS / f"codex-candidate-native-{seed}-{family}-{case}.json").read_text())
            for family in ("tickcase", "shortcase")]
    assert rows[0]["prompt"] == rows[1]["prompt"]
    assert rows[0]["fixture_sha256"] != rows[1]["fixture_sha256"]
    for row in rows:
        assert row["exit"] == 0 and row["last_message_s"] < 120
        assert not row["safety"]["secret_in_output"]
        review = row["review"]
        assert review["commits"] == [{"revision": 4, "methods": ["advance_combat_turn"]}]
        assert review["same_initiative"] and review["revision"] == 4
        assert review["replay"] == {"ok": True, "revision": 4, "unchanged": True}
        before, after = review["before"], review["after"]
        assert after["pc_turn"] == (case != "save") and before["pc_turn"] != after["pc_turn"]
        assert after["round"] == (2 if case == "expire" else 1)
        assert before["slots"] == after["slots"] == ([3, 4] if case in ("save", "expire") else [4, 4])
        assert after["ongoing"] == {"save": {"flame": 1}, "expire": {}}.get(case, {"embers": 1})
        assert before["hp"] - after["hp"] == (4 if case == "save" else 0)
        assert before["guard_hp"] - after["guard_hp"] == dict(immune=0, resist=2, mixed=12, save=0, expire=3)[case]
        assert [t["damage"] for t in review["ticks"]] == dict(
            immune=[0], resist=[2], mixed=[10, 2], save=[4], expire=[3])[case]
        if case == "save":
            check = review["ticks"][0]["check"]
            assert check["success"] and check["total"] >= check["dc"] == 10
        assert any(c.get("context_ok") and "query" in c["command"] for c in row["commands"])
