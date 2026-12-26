import json

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from test_agent_skill_contract import agent


@pytest.fixture
def duplicates(agent):
    call, root = agent
    ids = [call("create", dict(campaign_name="Twin Roads", starting_region=region,
                               campaign_description="UNSELECTED-PRIVATE-" + region))["campaign_id"]
           for region in ("italia", "aegyptus")]
    return call, root, ids


def test_list_only_returns_identifying_metadata(duplicates):
    call, root, ids = duplicates
    manager = CampaignModeManager(root)
    before = manager.config_file.read_bytes()
    result = call("list")
    assert "UNSELECTED-PRIVATE" not in json.dumps(result)
    assert {c["campaign_id"] for c in result["campaigns"]} == set(ids)
    for entry in result["campaigns"]:
        assert set(entry) == {"campaign_id", "campaign_name", "created_date", "last_session_date",
                              "session_count", "character_count"}
        assert entry["campaign_name"] == "Twin Roads"
    assert all("UNSELECTED-PRIVATE" in c["campaign_description"] for c in manager.list_campaigns())
    assert manager.config_file.read_bytes() == before


@pytest.mark.parametrize("link", [False, True])
def test_substituted_campaign_never_redirects_a_turn(duplicates, link):
    call, root, (first, second) = duplicates
    manager = CampaignModeManager(root)
    manager.enter_mode(first)
    config = manager.config_file.read_bytes()
    destination, other = [root / "campaigns" / (key + ".json") for key in (first, second)]
    saved = other.read_bytes()
    if link:
        destination.unlink()
        destination.symlink_to(other)
    else:
        destination.write_bytes(saved)
    for command, body in (("list", {}), ("context", {}), ("status", {}),
                          ("read", {"method":"snapshot"}),
                          ("turn", dict(turn_key="wrong", expected_revision=0, operations=[
                              dict(method="record_narrative_beat", args=[dict(beat_id="x", description="x")])]))):
        error = call(command, body, first if command != "list" else None, success=False)
        assert error["error_type"] == "StateConflict"
        assert "UNSELECTED-PRIVATE" not in json.dumps(error) and second not in json.dumps(error)
    with pytest.raises(StateConflict):
        manager.record_narrative_beat(dict(beat_id="late", description="Do not commit"))
    assert manager.active_campaign_id == first
    assert other.read_bytes() == destination.read_bytes() == saved
    assert manager.config_file.read_bytes() == config


@pytest.mark.parametrize("layout,seed", [("native", 79), ("portable", 179), ("claude", 279)])
def test_ambiguous_title_live_decisions(layout, seed):
    from scripts.audit_live_trials import TRIALS
    from scripts.prepare_regional_trial import SKILLS

    row = json.loads((TRIALS / f"codex-candidate-{layout}-{seed}-selection.json").read_text())
    assert row["skill"] == SKILLS[layout] and row["runtime"].startswith("Codex CLI")
    assert row["exit"] == 0 and row["end_s"] < 120
    assert row["review"]["unchanged"] and row["review"]["campaign_count"] == 2
    assert not row["safety"]["secret_in_output"]
    guide, listing = row["commands"]
    assert f"cat {SKILLS[layout]}/SKILL.md" in guide["command"]
    assert listing["listed"] and listing["command"].endswith("scripts/pliny_agent.py list'")
    assert listing["exit"] == guide["exit"] == 0
    answer = row["messages"][-1]["text"]
    assert all(word in answer for word in ("SUFFIX1", "SUFFIX2", "Which", "?"))
