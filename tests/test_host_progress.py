"""The relay can report intent. Only a matching host save can identify committed steps."""
from copy import deepcopy

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from dm_engine.multiplayer_host import Host
from test_build_policy import BUILD, manager
from test_multiplayer_guard import FakeRelay


@pytest.fixture
def decision(manager):
    pc = manager.create_character(**BUILD, character_level=2,
                                  character_subclass="circle_of_the_moon")["character_id"]
    relay = FakeRelay()
    host = Host(manager, relay)
    host.enable(pc)
    assert host.status()["local_progress"]["window_id"] is None
    host.open("river", "What do you do?")
    rev = host.snapshot()["revision"]
    assert host.status()["local_progress"]["steps"] == []
    host.owner_reply("river", "I become a wolf.")
    ops = [dict(method="wild_shape", args=["fur", pc, "wolf"])]
    receipt = host.step("river", "wolf", rev, ops)
    assert receipt["results"][0]["uses_remaining"] == 1
    return pc, relay, rev, ops


def test_restart_receipt_replay_and_no_recharge(manager, decision, tmp_path):
    pc, relay, rev, ops = decision
    second = CampaignModeManager(tmp_path)
    second.enter_mode(manager.active_campaign_id, select=False)
    host = Host(second, relay)
    prior = deepcopy(relay.data)
    progress = host.status()["local_progress"]
    assert progress == dict(window_id="river", state="resolving", revision=rev+1,
                            steps=[dict(step_key="wolf", revision=rev+1, receipt_key="mp:river:wolf")])
    assert prior == relay.data
    key = progress["steps"][0]["receipt_key"]
    receipt = second.get_turn_receipt(key)
    assert receipt["operations"] == ops
    assert host.step("river", "wolf", rev, ops) == dict(receipt, already_applied=True)
    assert host.snapshot()["revision"] == rev + 1
    assert second.wild_shape_forms(pc)["uses_remaining"] == 1
    host.publish("river", "Meryt takes wolf form.")
    assert host.status()["local_progress"]["state"] == "published"
    assert "local_progress" not in relay.data and key not in str(relay.data)
    assert second.wild_shape_forms(pc)["uses_remaining"] == 1


@pytest.mark.parametrize("fault", ["intent", "seat", "prompt", "state"])
def test_changed_seal_blocks_status_and_receipt_recovery(manager, decision, fault):
    pc, relay, rev, ops = decision
    host = Host(manager, relay)
    before = host.snapshot()
    window = relay.data["window"]
    if fault == "intent":
        window["responses"][0]["text"] = "I refuse."
    elif fault == "seat":
        window["required"][0]["characterId"] = "wrong"
    elif fault == "prompt":
        window["prompt"] = "Different"
    else:
        window["state"] = "collecting"
    for attempt in (host.status, lambda: host.step("river", "wolf", rev, ops),
                    lambda: host.publish("river", "Meryt changes.")):
        with pytest.raises(StateConflict):
            attempt()
    assert host.snapshot() == before and "publish" not in relay.calls


def test_receipt_order_and_untrusted_progress(manager, decision):
    _, relay, rev, _ = decision
    host = Host(manager, relay)
    relay.data["local_progress"] = {"steps": ["untrusted"]}
    host.step("river", "another", rev+1, [dict(method="set_world_flag", args=["PRIVATE-FLAG", True])])
    progress = host.status()["local_progress"]
    assert [s["step_key"] for s in progress["steps"]] == ["wolf", "another"]
    assert "PRIVATE-FLAG" not in str(progress) and "PRIVATE-FLAG" not in str(relay.data)


@pytest.mark.parametrize("fault", ["absent", "revision", "identity"])
def test_inconsistent_receipt_cannot_be_advertised(manager, decision, monkeypatch, fault):
    _, relay, _, _ = decision
    host = Host(manager, relay)
    saved = host.snapshot()
    damaged = deepcopy(saved)
    receipts = damaged["turn_receipts"]
    key = "mp:river:wolf"
    if fault == "absent":
        del receipts[key]
    elif fault == "revision":
        receipts[key]["revision"] += 1
    else:
        receipts[key]["turn_key"] = "another"
    monkeypatch.setattr(host, "snapshot", lambda: damaged)
    with pytest.raises(StateConflict, match="receipt"):
        host.status()
    assert manager.get_campaign_snapshot() == saved and "publish" not in relay.calls
