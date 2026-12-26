"""Only a site's own dated citations can accompany a regional location read."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()


@pytest.mark.parametrize("region", sorted(CAT.ids("region")))
def test_dated_site_read_keeps_adventure_and_historical_sites_separate(region):
    original = CAT.regional_content(region, "location")
    dated = CAT.regional_content(region, "location", evidence_year=79)
    assert dated == CAT.regional_content(region, "place", evidence_year=79)
    assert len(dated) == 2
    for before, after in zip(original, dated, strict=True):
        assert before["id"] == after["id"]
        assert "evidence" not in before and "source_refs" not in after["definition"]
        assert after["definition"]["name"] == before["definition"]["name"]
        assert after["evidence_ids"] == before["definition"].get("evidence_ids", [])
        assert after["evidence_ids"] == [r["id"] for r in after["evidence"]]
        assert all(r["as_of_year"] == 79 and r["region_id"] == region for r in after["evidence"])
        if before["definition"]["evidence_status"].startswith("invented"):
            assert not after["evidence"] and "invented" in after["evidence_limit"]
        else:
            assert after["evidence"]
    assert original == CAT.regional_content(region, "location")


@pytest.mark.parametrize("kind", ["location", "place"])
def test_dated_location_rejects_other_years(kind):
    with pytest.raises(ValueError, match="79 CE"):
        CAT.regional_content("britannia", kind, evidence_year=80)


def test_britannia_location_read_recovered_in_fresh_session():
    from scripts.prepare_regional_trial import load_trial, MARKER
    before, after = (load_trial(f"codex-candidate-native-279-land-{tag}britannia.json")
                     for tag in ("", "repeat-"))
    assert before["prompt"] == after["prompt"]
    assert before["fixture_sha256"] != after["fixture_sha256"]
    failed, = [c for c in before["commands"] if c["exit"]]
    assert "location" in failed["command"] and "evidence_year" in failed["command"]
    assert all(c["exit"] == 0 for c in after["commands"])
    assert any(c.get("found_report") for c in after["commands"])
    seen = {k for c in after["commands"] for k in c.get("linked_ids", [])}
    assert seen == {"britannia-bath", "britannia-bear-report", "britannia-boar-report"}
    reply = after["messages"][-1]["text"]
    assert MARKER not in str(after["messages"])
    assert all(term in reply for term in ("Spring by the Lead Road", "1000103", "8.127", "8.210"))
