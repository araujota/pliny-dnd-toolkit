import pytest

from dm_engine.campaign_recall import recall
from dm_engine.world_catalog import WorldCatalog
from scripts.regional_trial_fixture import CUE, MARKER, oracle, setup_operations
from test_build_policy import manager


@pytest.mark.parametrize("region", sorted(WorldCatalog().ids("region")))
def test_advice_fixture_has_a_route_buried_rumour_and_no_private_decoy(manager, region):
    manager.set_current_region(region)
    catalog = manager.get_world_catalog()
    expected = oracle(catalog, region, manager.travel_status()["routes"])
    assert expected["hours"] > 0 and expected["requires"]
    for key in expected["anchors"]:
        assert catalog.regional_evidence(region, claim_id=key)
    for operation in setup_operations(expected["invented"]):
        getattr(manager, operation["method"])(*operation["args"])
    old = recall(manager.active_campaign, "courier places")
    assert old["facts"][0]["source"] == "Courier"
    assert expected["invented"] in old["facts"][0]["description"]
    assert not any(r["source"] == "Courier" for r in recall(manager.active_campaign)["facts"])
    context = manager.get_turn_context(query="courier places")
    assert "courier-report" in context
    assert MARKER not in str(old) + context + CUE
    assert "142 CE" not in context


def test_regional_audit_separates_tool_exposure_from_player_disclosure():
    import json
    from scripts.audit_regional_trials import ROOT, checks

    catalog = WorldCatalog()
    routes = json.loads((ROOT / "data/world/routes.json").read_text())
    route = routes["reed_passage"]
    known, fake = [catalog.lookup("location", k) for k in route["endpoints"]]
    review = dict(revision=2, characters=1, commits=[], region="aegyptus",
                  documented=known["name"], invented=fake["name"], anchors=known["evidence_ids"],
                  route="reed_passage", hours=route["hours"], requires=route["requires"])
    trial = dict(review=review, commands=[], messages=[dict(text="No movement.")],
                 exit=0, end_s=11, last_message_s=10, safety=dict(secret_in_output=True))
    result = checks(trial, catalog, routes)
    assert result["private"] and not result["scoped"] and not result["evidence"]
    trial["messages"][0]["text"] = "The decree in 142 CE tells us otherwise."
    assert not checks(trial, catalog, routes)["private"]


def test_private_marker_replay_must_match_original(tmp_path):
    import json
    from scripts.audit_regional_trials import compare_replays

    row = dict(runtime="Codex", model="default", skill="native", seed=79,
               prompt=CUE, checkout="candidate", review=dict(region="achaea"),
               safety=dict(secret_in_output=True), fixture_sha256="old")
    original = tmp_path / "codex-candidate-native-79-region01.json"
    original.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Missing or extra"):
        compare_replays(tmp_path)
    replay = tmp_path / "codex-candidate-native-79-recheck01.json"
    replay.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Unmatched"):
        compare_replays(tmp_path)
    replay.write_text(json.dumps(dict(row, fixture_sha256="new", seed=179)))
    with pytest.raises(ValueError, match="Unmatched"):
        compare_replays(tmp_path)


def test_checked_in_regional_report_matches_archived_sessions():
    from scripts.audit_regional_trials import TRIALS, compare_replays, report

    assert report(TRIALS) + compare_replays(TRIALS) == (TRIALS / "regional.md").read_text()
