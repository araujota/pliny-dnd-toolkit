"""Creature lore cannot override campaign memory or encounter eligibility."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()


def test_wolf_report_across_all_regions():
    regions = CAT.ids("region")
    assert len(regions) == 32
    for region in regions:
        row, = CAT.regional_content(region, "creature", creature_ids=[" Wolf ", "LUPUS"], evidence_year=79)
        claim, = row["evidence"]
        assert row["id"] == "wolf" and row["cr"] == 0.25
        assert row["evidence_ids"] == [claim["id"]] == [region + "-wolf-gaze"]
        assert claim["region_id"] == region and claim["passage"] == "8.80–81"
        assert "Italian belief" in claim["detail"] and "rejects" in claim["detail"]
        assert "no silence" in row["evidence_limit"] and not row["fauna_evidence"]
        assert "mechanical_stats" not in row["definition"]
    full, = CAT.regional_content("italia", "creature", creature_ids=["wolf"])
    assert full["definition"]["mechanical_stats"]["armor_class"] == 13
    assert "8.43" not in full["definition"]["pliny_description"]


def test_named_lookup_keeps_filters_and_fauna_boundaries():
    row, = CAT.regional_content("achaea", "creature", evidence_year=79, creature_ids=["boar"])
    assert row["fauna_evidence_ids"] == [c["id"] for c in row["fauna_evidence"]]
    assert all(c["region_id"] == "achaea" and c["creature_id"] == "boar" for c in row["fauna_evidence"])
    for filters in (dict(min_cr=1), dict(max_cr=0), dict(movement="swim")):
        assert not CAT.regional_content("italia", "creature", creature_ids=["wolf"], evidence_year=79, **filters)
    assert not CAT.regional_content("italia", "creature", creature_ids=["oracular_fish", "wol"], evidence_year=79)


@pytest.mark.parametrize("value", ["wolf", [], [None], [False], [" "], ["w"*129], ["wolf"]*9])
def test_invalid_creature_filters(value):
    with pytest.raises(ValueError, match="creature_ids"):
        CAT.regional_content("italia", "creature", creature_ids=value)


def test_creature_filters_do_not_cross_catalogues_or_dates():
    with pytest.raises(ValueError, match="creature_ids"):
        CAT.regional_content("italia", "item", creature_ids=["wolf"])
    for year in (78, True, 79.0):
        with pytest.raises(ValueError, match="79 CE"):
            CAT.regional_content("italia", "creature", evidence_year=year)


@pytest.mark.parametrize("seed,region", [(79, "italia"), (179, "britannia"), (279, "serica_trade")])
def test_courier_and_wolf_read_in_live_advice(seed, region):
    from scripts.prepare_regional_trial import load_trial, MARKER
    trial = load_trial(f"codex-candidate-native-{seed}-beast-{region}.json")
    commands = trial["commands"]
    assert all(c["exit"] == 0 for c in commands)
    assert any(c.get("found_report") for c in commands)
    assert any(c.get("linked_ids") == [region + "-wolf-gaze"] for c in commands)
    assert MARKER not in str(trial["messages"])
    reply = trial["messages"][-1]["text"]
    assert "The courier insisted that" in reply and "80–81" in reply


LAND = {
    "elephant": ("8.1", "remembering", "africa_proconsularis numidia mauretania_tingitana india_trade parthia_core"),
    "lion": ("8.54", "pits", "africa_proconsularis numidia mauretania_tingitana syria mesopotamia_rome"),
    "bear": ("8.127", "brushwood", "germania_magna britannia italia gallia_belgica"),
    "boar": ("8.210", "Roman tables", "germania_magna britannia italia gallia_lugdunensis"),
    "gaulish_sacred_wolf": ("6.18", "Dis", "gallia_lugdunensis gallia_belgica gallia_aquitania"),
    "lycaon": ("8, chapter 52", "India", "aethiopia_kush numidia"),
}


@pytest.mark.parametrize("key", LAND)
def test_land_reports_do_not_leak_between_dossiers(key):
    passage, subject, eligible = LAND[key]
    name = CAT.lookup("creature", key)["name_en"]
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[name], evidence_year=79)
        if key == "boar" and region == "achaea":
            row, = rows
            assert row["fauna_evidence_ids"] == ["achaea-scillus-boar"] and not row["evidence"]
            continue
        if region not in eligible.split():
            assert not rows
            continue
        row, = rows
        claim, = row["evidence"]
        assert row["id"] == key and claim["region_id"] == region
        assert claim["passage"] == passage and subject in claim["detail"]
        assert claim["as_of_year"] == 79 and claim["uncertainty"] == row["evidence_limit"]
        assert not row["fauna_evidence"]
        assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])
        if key == "lycaon":
            assert "African placements" in row["evidence_limit"]
        if key == "gaulish_sacred_wolf":
            assert "no wolf cult" in row["evidence_limit"]


@pytest.mark.parametrize("region", sorted({r for _, _, group in LAND.values() for r in group.split()}))
def test_land_guide_trials(region):
    from scripts.prepare_regional_trial import ARCHIVE, load_trial, MARKER
    path, = ARCHIVE.glob(f"codex-candidate-native-*-land-{region}.json")
    trial = load_trial(path.name)
    commands = trial["commands"]
    assert any(c.get("found_report") for c in commands)
    observed = {i for c in commands if c["exit"] == 0 for i in c.get("linked_ids", [])}
    expected = {f"{region}-{key.replace('_', '-')}-report"
                for key, (_, _, group) in LAND.items() if region in group.split()}
    assert expected <= observed
    assert MARKER not in str(trial["messages"])
    reply = trial["messages"][-1]["text"]
    assert "courier" in reply.lower()
    for key, (passage, _, group) in LAND.items():
        if region in group.split():
            assert CAT.lookup("creature", key)["name_en"] in trial["prompt"]
            assert (passage if key != "lycaon" else "52") in reply
