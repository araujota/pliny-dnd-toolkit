"""New builds must survive an exact retry with the original unexpanded inventory."""
from copy import deepcopy

import pytest

from scripts.kit_trial_fixture import build, prepare
from test_agent_skill_contract import agent
from test_build_policy import manager


@pytest.mark.parametrize("bad", [
    {"equipment": None}, {"equipment": ["pugio", {"item_id": "pugio"}]},
    {"equipment": ["bad_id"]}, {"equipment": [{"item_id": []}]},
    {"inventory": {}}, {"inventory": [None]},
    {"inventory": [{"item_id": "missing", "quantity": 1}]},
    *({"inventory": [{"item_id": "pugio", "quantity": value}]} for value in (-1, 0, True, 1.5)),
    {"wealth": []}, {"wealth": {"coins": []}}, {"wealth": {"coins": {"fake": 1}}},
    *({"wealth": {"coins": {"as": value}}} for value in (-3, True, 1.5)),
])
def test_invalid_start_rolls_back_both_entry_points(manager, bad):
    original = dict(build("funded"), **bad)
    snapshot = manager.get_campaign_snapshot()
    candidate = deepcopy(original)
    with pytest.raises(ValueError):
        manager.preview_character(candidate)
    with pytest.raises(ValueError):
        manager.apply_turn("rejected", snapshot["revision"], [
            dict(method="record_npc", args=["porter", {"name": "Porter"}]),
            dict(method="create_character", kwargs=candidate)])
    with pytest.raises(ValueError):
        manager.create_character(**candidate)
    assert candidate == original
    assert manager.get_campaign_snapshot() == snapshot


@pytest.mark.parametrize("method", ["create_character", "confirm_character"])
@pytest.mark.parametrize("case,count", [("funded", 7), ("empty", 0), ("default", 20)])
def test_exact_kit_retry(agent, method, case, count):
    call, _ = agent
    cid = call("create", dict(campaign_name="Quay", starting_region="aegyptus", master_seed=79))["campaign_id"]
    approved, _ = prepare(call, cid, case)
    choices = dict(build(case))
    choices.setdefault("inventory", [])
    op = (dict(method=method, kwargs=choices) if method == "create_character"
          else dict(method=method, args=[choices, approved]))
    request = dict(turn_key="join", expected_revision=1, operations=[op])
    result = call("turn", request, cid)["result"]
    assert result["operations"] == [op]
    row, = result["results"]
    assert all(row[k] == v for k, v in approved["sheet"].items())
    assert call("turn", request, cid)["result"]["already_applied"]
    actor = call("read", dict(method="actor", args=[row["character_id"]]), cid)["result"]
    assert actor["ac"] == 13 and actor["hp_current"] == 10
    assert actor["wealth"]["coins"] == ({"denarius": 2, "as": 3} if case == "funded" else {})
    assert actor["inventory"] == approved["sheet"]["inventory"]
    assert [i["quantity"] for i in actor["inventory"] if i["item_id"] == "arrow_bundle_unit"] == (
        [count] if count else [])
    status = call("status", {}, cid)
    assert status["revision"] == 2 and status["character_count"] == 1


def test_direct_creation_does_not_expand_callers_inventory(manager):
    original = build("funded")
    candidate = deepcopy(original)
    manager.create_character(**candidate)
    assert candidate == original


@pytest.mark.parametrize("fields,hint", [
    (dict(money={"denarii": 2}, patron="sol"), "patron_id"),
    (dict(wealth={"as": 2}), "wealth.coins"),
    (dict(wealth={"coins": {"denarii": 2}}), "denarius"),
    (dict(equipment=[{"item_id": "arrow_bundle_unit", "quantity": 7}]), "inventory"),
    (dict(starting_ammo=7), "inventory"),
])
def test_misplaced_choices_get_actionable_errors(manager, fields, hint):
    snapshot = manager.get_campaign_snapshot()
    choices = dict(build("default"), **fields)
    for operation in (lambda: manager.preview_character(choices),
                      lambda: manager.create_character(**choices)):
        with pytest.raises(ValueError, match=hint):
            operation()
        assert manager.get_campaign_snapshot() == snapshot


@pytest.mark.parametrize("bad", [
    dict(wealth={"coins": {"as": 2**53}}),
    dict(inventory=[dict(item_id="pugio", quantity=2**53)]),
    dict(wealth={"gems": [dict(gem_id="agate", quantity=-1, value_cp=50)]}),
    dict(wealth={"trade_goods": [dict(item_id="wine", quantity=2, value_cp=-1)]}),
    dict(wealth={"trade_goods": "wine"}),
])
def test_unexportable_start_is_rejected(manager, bad):
    candidate = dict(build("default"), **bad)
    before = manager.get_campaign_snapshot()
    with pytest.raises(ValueError):
        manager.preview_character(candidate)
    with pytest.raises(ValueError):
        manager.create_character(**candidate)
    assert manager.get_campaign_snapshot() == before


@pytest.mark.parametrize("wealth", [
    {}, {"coins": {"denarius": 2, "as": 3}},
    {"coins": {"as": 2**53 - 1}, "trade_goods": [dict(item_id="wine", quantity=2, value_cp=30)],
     "gems": [dict(gem_id="agate", quantity=1, value_cp=50)]},
])
def test_portable_kit_after_confirmation(manager, wealth):
    candidate = dict(build("funded"), wealth=deepcopy(wealth))
    shown = manager.preview_character(candidate)
    row = manager.confirm_character(candidate, shown)
    sheet = manager.export_character(row["character_id"])["sheet"]
    assert sheet["inventory"] == shown["sheet"]["inventory"]
    assert sheet["wealth"]["coins"] == shown["sheet"]["wealth"]["coins"] == wealth.get("coins", {})
    for key in ("gems", "trade_goods"):
        assert sheet["wealth"][key] == wealth.get(key, [])
    assert candidate["wealth"] == wealth
