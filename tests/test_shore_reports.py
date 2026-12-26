"""Marine encounter eligibility is neither geography nor party knowledge."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()
REPORTS = {
    "sea_hare_marvel": ("insularum_graeciae africa_proconsularis aegyptus", "32, chapter 3", "harm"),
    "dactylus_marvel": ("insularum_graeciae magna_graecia africa_proconsularis", "9, chapter 87", "moisture"),
    "torpedo_ray": ("insularum_graeciae magna_graecia africa_proconsularis", "32, chapter 2", "staff"),
    "pontic_echeneis": ("bithynia", "32, chapter 1", "Actium"),
    "sea_nereid": ("gallia_narbonensis insularum_graeciae magna_graecia bithynia", "9, chapter 4", "Gaul"),
    "giant_polypus": ("hispania_tarraconensis hispania_lusitania italia", "9, chapter 48", "Carteia"),
    "aegean_triton": ("insularum_graeciae", "9, chapter 4", "Olisipo"),
    "oracular_fish": ("insularum_graeciae", "32, chapter 7", "Chios"),
    "scylla_reef_spawn": ("magna_graecia", "12.73–100", "Circe"),
}


@pytest.mark.parametrize("key", REPORTS)
def test_named_marine_source_is_regional(key):
    regions, passage, subject = REPORTS[key]
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
        if key == "oracular_fish" and region in {"asia_minor", "syria"}:
            assert rows[0]["evidence_ids"] == [region + "-fish"]
            continue
        if region not in regions.split():
            assert not rows
            continue
        row, = rows
        claim, = row["evidence"]
        assert claim["id"] == f"{region}-{key.replace('_', '-')}-coast"
        assert claim["passage"] == passage and subject in claim["detail"]
        assert row["evidence_limit"] == claim["uncertainty"]
        assert claim["author"] == ("Homer" if key == "scylla_reef_spawn" else "Pliny the Elder")
        assert not CAT.regional_evidence(region, year=78, claim_id=claim["id"])


def test_live_marine_advice_and_placement_coverage():
    from scripts.prepare_regional_trial import ARCHIVE, load_trial
    expected = {(region, key) for key, (regions, _, _) in REPORTS.items() for region in regions.split()}
    names = {CAT.lookup("creature", key)["name_en"]: key for key in REPORTS}
    seen = set()
    for path in ARCHIVE.glob("codex-candidate-native-*-shore-[123]-*.json"):
        trial = load_trial(path.name)
        region = path.stem.split("-")[-1]
        assert trial["review"]["region"] == region
        assert not trial["safety"]["secret_in_output"]
        commands = trial["commands"]
        assert any(c.get("found_report") for c in commands)
        linked = {i for c in commands if c["exit"] == 0 for i in c.get("linked_ids", [])}
        species = trial["prompt"].split("these creatures there: ")[1].split(". Give the passages")[0]
        reply = trial["messages"][-1]["text"].lower()
        assert "courier" in reply
        for label in species.split(" and "):
            key = names[label]
            assert (region, key) not in seen
            seen.add((region, key))
            assert f"{region}-{key.replace('_', '-')}-coast" in linked
            if key in {"oracular_fish", "giant_polypus", "aegean_triton", "pontic_echeneis"}:
                assert REPORTS[key][2].lower() in reply
    assert seen == expected
