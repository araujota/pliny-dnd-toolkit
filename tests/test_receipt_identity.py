"""Lost replies and rollback during delivery in disposable synthetic campaigns."""
from copy import deepcopy

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from dm_engine.multiplayer_host import Host
from scripts.pliny_decision import process
from test_build_policy import BUILD, manager
from test_multiplayer_guard import FakeRelay


def ops(value, reverse=False):
    fields = {"seen": [value], "source": "keeper"}
    if reverse:
        fields = dict(reversed(fields.items()))
    return [dict(method="set_extension", args=["local:gate", "testimony", fields])]


def reopen(manager, tmp_path):
    fresh = CampaignModeManager(tmp_path)
    fresh.enter_mode(manager.active_campaign_id, select=False)
    return fresh


@pytest.mark.parametrize("hosted", [False, True])
@pytest.mark.parametrize("original,changed", [(True, 1), (True, 1.0), (1, 1.0), (0, False)])
def test_retry_identity(manager, tmp_path, hosted, original, changed):
    if hosted:
        pc = manager.create_character(**BUILD)["character_id"]
        relay = FakeRelay()
        host = Host(manager, relay)
        host.enable(pc)
        host.open("gate", "Who saw it?")
        host.owner_reply("gate", "Ask the keeper.")
    rev = manager.get_campaign_snapshot()["revision"]

    def submit(m, operations):
        if hosted:
            return Host(m, relay).step("gate", "source", rev, operations)
        return m.apply_turn("source", rev, operations)

    first = submit(manager, ops(original))
    saved = manager._repository().path.read_bytes()
    fresh = reopen(manager, tmp_path)
    with pytest.raises(StateConflict, match="different writes"):
        submit(fresh, ops(changed))
    assert submit(fresh, ops(original, reverse=True)) == dict(first, already_applied=True)
    assert manager._repository().path.read_bytes() == saved


def test_restore_older_save_during_delivery(manager, tmp_path):
    path = manager._repository().path
    prior = path.read_bytes()
    request = process(manager, "prepare", dict(expected_revision=0, operations=ops(True)))["request"]
    key = dict(turn_key=request["turn_key"])
    process(manager, "submit", key)
    committed = path.read_bytes()
    journal = manager.dm_engine_dir / ".pliny-decisions/pending.json"
    pending = journal.read_bytes()
    path.write_bytes(prior)
    for action in ("status", "submit", "discard", "ack"):
        with pytest.raises(ValueError, match="Reconcile"):
            process(reopen(manager, tmp_path), action, key)
        assert journal.read_bytes() == pending and path.read_bytes() == prior
    path.write_bytes(committed)
    fresh = reopen(manager, tmp_path)
    assert process(fresh, "submit", key)["delivery"] == "uncertain"
    assert process(fresh, "ack", key)["delivered"] == key["turn_key"]
    assert not journal.exists() and path.read_bytes() == committed


@pytest.mark.parametrize("field", ["operations", "turn_key", "revision", "expected_revision"])
def test_journal_refuses_inconsistent_receipt(manager, monkeypatch, field):
    request = process(manager, "prepare", dict(expected_revision=0, operations=ops(True)))["request"]
    receipt = deepcopy(manager.apply_turn(**request))
    receipt[field] = dict(operations=ops(1), turn_key="another", revision=True, expected_revision=False)[field]
    monkeypatch.setattr(manager, "get_turn_receipt", lambda key: receipt)
    with pytest.raises(ValueError, match="does not match"):
        process(manager, "submit", dict(turn_key=request["turn_key"]))


def test_direct_fact_and_stale_draft(manager, tmp_path):
    manager.set_extension("gate", "entry", {"seen": True, "other": "clerk"})
    stale = reopen(manager, tmp_path)
    stale.active_campaign["extensions"]["gate"]["entry"]["seen"] = 1.0
    original = manager.active_campaign["revision"]
    manager.set_extension("gate", "entry", {"seen": 1, "other": "clerk"})
    second = reopen(manager, tmp_path)
    assert second.active_campaign["revision"] == original + 1
    assert type(second.active_campaign["extensions"]["gate"]["entry"]["seen"]) is int
    with pytest.raises(StateConflict, match="changed"):
        stale.save_campaign()
    saved = manager._repository().path.read_bytes()
    second.set_extension("gate", "entry", {"other": "clerk", "seen": 1})
    assert manager._repository().path.read_bytes() == saved
    second.active_campaign["extensions"]["gate"]["entry"]["seen"] = 1.0
    second.save_campaign()
    final = reopen(manager, tmp_path).active_campaign
    assert type(final["extensions"]["gate"]["entry"]["seen"]) is float
    assert final["revision"] == original + 2


@pytest.mark.parametrize("key", ["revision", "schema_version"])
def test_bool_cannot_replace_metadata(manager, key):
    saved = manager._repository().path.read_bytes()
    manager.active_campaign[key] = bool(manager.active_campaign[key])
    with pytest.raises(StateConflict, match="identity/schema/revision"):
        manager.save_campaign()
    assert manager._repository().path.read_bytes() == saved
