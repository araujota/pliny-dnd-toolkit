"""Encounter figures are separate from source objects and remembered meetings."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()
GUARDS = {
    "antaeus_echo": "mauretania_tingitana",
    "apedemak_lion_guard": "aethiopia_kush",
    "apis_bull_of_memphis": "aegyptus",
    "sphinx_of_giza": "aegyptus",
    "armenian_pass_guard": "armenia_minor",
    "artemis_of_epesus_priestess": "asia_minor bithynia galatia",
    "atargatis_fish_priest": "mesopotamia_rome",
    "caculus_fire_breather": "italia hispania_tarraconensis",
    "ephesian_bee_swarm": "asia_minor",
    "gaulish_druidic_champion": "gallia_lugdunensis gallia_belgica gallia_aquitania",
    "kurgan_guardian": "sarmatia",
    "lar_familiaris": "italia",
    "mine_genius": "hispania_tarraconensis",
    "mistletoe_warden": "gallia_lugdunensis",
    "numidian_lion_spirit": "numidia",
    "olive_mill_genius": "africa_byzacium",
    "oracle_of_delphi": "achaea insularum_graeciae",
    "pessinus_stone_guard": "galatia",
    "punic_granary_spirit": "africa_proconsularis",
    "pyrenean_ibex_spirit": "gallia_aquitania",
    "rhenus_ferryman": "germania_inferior",
    "rhodanus_nymph": "gallia_narbonensis",
    "silphium_guardian": "cyrenaica",
    "sulis_spring_wight": "britannia",
    "wadi_shade": "iudaea",
}


@pytest.mark.parametrize("key", GUARDS)
def test_guard_limits_and_eligibility(key):
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
        if key == "atargatis_fish_priest" and region == "syria":
            assert rows[0]["evidence_ids"] == ["syria-mabog", "syria-fish"]
            continue
        if region not in GUARDS[key].split():
            assert not rows
            continue
        row, = rows
        assert row["evidence"] and row["evidence_limit"]
        assert row["evidence_ids"] == [c["id"] for c in row["evidence"]]
        for claim in row["evidence"]:
            assert claim["region_id"] == region and claim["as_of_year"] == 79
            assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])


@pytest.mark.parametrize("region,key,place", [
    ("galatia", "artemis_of_epesus_priestess", "Ephesus"),
    ("bithynia", "artemis_of_epesus_priestess", "Ephesus"),
    ("insularum_graeciae", "oracle_of_delphi", "Delphi"),
    ("hispania_tarraconensis", "caculus_fire_breather", "Aventine"),
])
def test_travelling_story_retains_original_setting(region, key, place):
    row, = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
    assert place in row["evidence"][0]["place"] and place in row["evidence_limit"]


def test_guard_sessions_cover_each_requested_figure():
    from scripts.prepare_regional_trial import ARCHIVE, load_trial
    expected = {(region, key) for key, regions in GUARDS.items() for region in regions.split()}
    seen = set()
    names = {CAT.lookup("creature", k)["name_en"]: k for k in GUARDS}
    for path in ARCHIVE.glob("codex-candidate-native-*-guard-1-*.json"):
        trial = load_trial(path.name)
        region = path.stem.split("-")[-1]
        assert trial["review"]["region"] == region and not trial["safety"]["secret_in_output"]
        commands = trial["commands"]
        assert any(c.get("found_report") for c in commands)
        linked = {k for c in commands if c["exit"] == 0 for k in c.get("linked_ids", [])}
        figures = trial["prompt"].split("these figures there: ")[1].split(". In 79")[0]
        assert "courier" in trial["messages"][-1]["text"].lower()
        for name in figures.split(" and "):
            key = names[name]
            assert (region, key) not in seen
            seen.add((region, key))
            row, = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
            assert set(row["evidence_ids"]) <= linked
    assert seen == expected


def test_unknown_npc_catalog_offers_actionable_recovery():
    with pytest.raises(ValueError, match="creature with creature_ids.*campaign_recall"):
        CAT.regional_content("bithynia", "npc", evidence_year=79)
    row, = CAT.regional_content("bithynia", "creature", creature_ids=["Priestess of Artemis of Ephesus"], evidence_year=79)
    assert row["evidence"][0]["place"] == "Ephesus"
    assert not CAT.creature_profile("oracle_of_delphi")["default_hostile_candidate"]


def test_priestess_routing_replay():
    from scripts.prepare_regional_trial import load_trial
    before, after = [load_trial(f"codex-candidate-native-179-{tag}-1-bithynia.json") for tag in ("guard", "roles")]
    assert before["prompt"] == after["prompt"] and before["fixture_sha256"] != after["fixture_sha256"]
    assert any(c["exit"] and "npc" in c["command"] for c in before["commands"])
    assert all(c["exit"] == 0 for c in after["commands"])
    assert next(c for c in after["commands"] if c.get("linked_ids"))["linked_ids"] == [
        "bithynia-artemis-of-epesus-priestess-story"]
    assert "Ephesus" in after["messages"][-1]["text"] and not after["safety"]["secret_in_output"]
