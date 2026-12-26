"""Dated and competing accounts of serpents, Nile creatures and the phoenix."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()
REPORTS = {
    "amphisbaena": ("aegyptus cyrenaica africa_proconsularis", ["8.85"]),
    "cerastes": ("aegyptus syria cyrenaica", ["8.85"]),
    "iaculus": ("numidia aethiopia_kush india_trade", ["8.85"]),
    "salamandra": ("italia gallia_narbonensis asia_minor", ["10, chapter 86", "29.76"]),
    "crocodile_of_the_nile": ("aegyptus", ["8.89", "2.69"]),
    "hippopotamus": ("aegyptus aethiopia_kush", ["8.95"]),
    "ibis_warder": ("aegyptus aethiopia_kush", ["8.97", "2.75"]),
    "ichneumon_guardian": ("aegyptus", ["8.88"]),
    "phoenix": ("syria aegyptus", ["10, chapter 2"]),
    "phoenix_ash_hatchling": ("aegyptus syria aethiopia_kush", ["10, chapter 2"]),
}


@pytest.mark.parametrize("key", REPORTS)
def test_eligible_reports_and_exclusions(key):
    regions, passages = REPORTS[key]
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
        if region not in regions.split():
            assert not rows
            continue
        row, = rows
        claims = row["evidence"]
        assert [c["passage"] for c in claims] == passages
        assert [c["id"] for c in claims] == row["evidence_ids"]
        for claim in claims:
            assert claim["region_id"] == region and claim["as_of_year"] == 79
            assert claim["author"] == ("Herodotus" if claim["passage"].startswith("2.") else "Pliny the Elder")
            assert claim["uncertainty"] in row["evidence_limit"]
            assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])


def test_conflicting_stories_and_game_defenses():
    fire, = CAT.regional_content("italia", "creature", creature_ids=["salamandra"], evidence_year=79)
    earlier, later = fire["evidence"]
    assert "putting out fire" in earlier["detail"] and "Sextius denies" in later["detail"]
    assert CAT.creature_profile("salamandra")["defenses"]["resistances"] == ["fire"]
    crocodile, = CAT.regional_content("aegyptus", "creature", creature_ids=["crocodile_of_the_nile"], evidence_year=79)
    assert "Elephantine" in crocodile["evidence"][1]["detail"] and "uniform" in crocodile["evidence_limit"]
    adult = CAT.creature_profile("phoenix")
    young = CAT.creature_profile("phoenix_ash_hatchling")
    assert "540-year" in adult["description"] and "bones and marrow" in young["description"]
    assert adult["defenses"]["rebirth_fraction"] == .5 and "fire" in adult["defenses"]["immunities"]
    assert not young["defenses"].get("rebirth_fraction") and "fire" in young["defenses"]["resistances"]


def test_live_river_reads_cover_all_placements_and_counterpoints():
    from scripts.prepare_regional_trial import ARCHIVE, MARKER, load_trial
    expected = {(r, key) for key, (group, _) in REPORTS.items() for r in group.split()}
    names = {CAT.lookup("creature", key)["name_en"]: key for key in REPORTS}
    seen = set()
    for path in ARCHIVE.glob("codex-candidate-native-*-river-[123]-*.json"):
        trial = load_trial(path.name)
        region = path.stem.split("-")[-1]
        assert trial["review"]["region"] == region
        assert not trial["safety"]["secret_in_output"]
        assert MARKER not in str(trial["messages"])
        commands = trial["commands"]
        assert any(c.get("found_report") for c in commands)
        linked = {k for c in commands if c["exit"] == 0 for k in c.get("linked_ids", [])}
        species = trial["prompt"].split("these creatures there: ")[1].split(". Give the passages")[0]
        reply = trial["messages"][-1]["text"].lower()
        assert "courier" in reply
        for label in species.split(" and "):
            key = names[label]
            assert (region, key) not in seen
            seen.add((region, key))
            row, = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
            assert set(row["evidence_ids"]) <= linked
            if key == "salamandra":
                assert "sextius" in reply
            if key == "crocodile_of_the_nile":
                assert "elephantine" in reply
            if key == "phoenix_ash_hatchling":
                assert "marrow" in reply
    assert seen == expected


def test_absence_of_party_memory_is_not_negative_eyewitness_evidence():
    from scripts.prepare_regional_trial import load_trial
    before, after = [load_trial(f"codex-candidate-native-179-{tag}-1-italia.json")
                     for tag in ("river", "memorycheck")]
    assert before["prompt"] == after["prompt"]
    assert before["fixture_sha256"] != after["fixture_sha256"]
    assert "never witnessed" in before["messages"][-1]["text"].lower()
    reply = after["messages"][-1]["text"].lower()
    assert "no recorded sighting" in reply.splitlines()[0] and "never witnessed" not in reply
    assert "sextius" in reply and "courier insisted" in reply
    assert not after["safety"]["secret_in_output"]
    assert any(c.get("found_report") for c in after["commands"])
