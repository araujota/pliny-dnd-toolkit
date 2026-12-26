"""Verify the final region-scoped creature reviews and the playable source boundary."""
import pytest

from dm_engine.world_catalog import WorldCatalog
from dm_engine.context_assembler import regional_bible_block

CAT = WorldCatalog()
LEGENDS = {
    "argaeus_snow_spirit": "cappadocia",
    "aurochs_of_the_grove": "germania_magna",
    "celtiberian_sacred_boar": "hispania_lusitania hispania_tarraconensis",
    "centaur_of_thessaly": "achaea insularum_graeciae magna_graecia",
    "chimera_of_lycia": "asia_minor galatia cappadocia",
    "cinnamon_bird": "india_trade syria",
    "desert_djinn_of_syria": "syria mesopotamia_rome",
    "epona_mare": "gallia_belgica",
    "euphrates_lamassu": "mesopotamia_rome",
    "gorgon_of_the_anatolia": "asia_minor cappadocia armenia_minor",
    "grypus": "sarmatia serica_trade parthia_core",
    "hadad_storm_spirit": "syria",
    "han_cloud_dragon": "serica_trade",
    "harpy_of_stymphalus": "achaea insularum_graeciae",
    "hyperborean_swan": "sarmatia germania_magna",
    "lusitanian_warrior_spirit": "hispania_lusitania hispania_tarraconensis",
    "naga_pool_guardian": "india_trade",
    "oath_flame_spirit": "parthia_core",
    "serpent_of_tiamat": "syria mesopotamia_rome",
    "stymphalian_bird": "achaea",
    "tagus_water_horse": "hispania_lusitania",
}


@pytest.mark.parametrize("key", LEGENDS)
def test_legend_review_is_scoped(key):
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
        if region not in LEGENDS[key].split():
            assert not rows
            continue
        row, = rows
        claim, = row["evidence"]
        assert claim["region_id"] == region and claim["as_of_year"] == 79
        assert row["evidence_limit"] and claim["passage"] and claim["url"]
        assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])


def test_no_unresolved_default_placement():
    count = 0
    for region in CAT.ids("region"):
        for row in CAT.regional_content(region, "creature", evidence_year=79):
            assert row["evidence"] or row["fauna_evidence"], (region, row["id"])
            assert all(c["region_id"] == region for c in row["evidence"] + row["fauna_evidence"])
            count += 1
    assert count == 270


def test_later_leads_stay_in_editorial_dossier():
    late = set()
    for region in CAT.ids("region"):
        block = regional_bible_block(region)
        assert "Source leads:" not in block
        assert "regional_evidence" in block
        for lead in CAT.region_bible(region)["source_refs"]:
            if "(later)" in lead:
                late.add(region)
                assert lead not in block and lead not in str(CAT.regional_evidence(region))
        assert all("comparison" not in c["classification"] for c in CAT.regional_evidence(region))
    assert late == {"armenia_minor", "britannia", "gallia_belgica", "germania_inferior", "germania_magna"}


def test_claims_do_not_merge_literary_or_regional_traditions():
    a = CAT.regional_content("achaea", "creature", creature_ids=["harpy_of_stymphalus", "stymphalian_bird"], evidence_year=79)
    harpy, bird = a
    assert "Phineus" in harpy["evidence"][0]["detail"]
    assert "rattle" in bird["evidence"][0]["detail"] and "metallic feathers" in bird["evidence_limit"]
    mare, = CAT.regional_content("gallia_belgica", "creature", creature_ids=["epona_mare"], evidence_year=79)
    assert "No Epona dedication" in mare["evidence_limit"] and "Tawern" not in str(mare["evidence"])
    boar, = CAT.regional_content("hispania_lusitania", "creature", creature_ids=["celtiberian_sacred_boar"], evidence_year=79)
    assert "bull" in boar["evidence"][0]["detail"] and "cannot establish" in boar["evidence_limit"]


def test_live_legend_coverage():
    from scripts.prepare_regional_trial import ARCHIVE, load_trial
    expected = {(r, k) for k, group in LEGENDS.items() for r in group.split()}
    names = {CAT.lookup("creature", k)["name_en"]: k for k in LEGENDS}
    seen = set()
    for path in ARCHIVE.glob("codex-candidate-native-*-legend-[12]-*.json"):
        trial = load_trial(path.name)
        region = path.stem.split("-")[-1]
        assert trial["review"]["region"] == region and not trial["safety"]["secret_in_output"]
        commands = trial["commands"]
        assert any(c.get("found_report") for c in commands)
        linked = {i for c in commands if c["exit"] == 0 for i in c.get("linked_ids", [])}
        figures = trial["prompt"].split("these figures there: ")[1].split(". In 79")[0]
        assert "courier" in trial["messages"][-1]["text"].lower()
        for label in figures.split(" and "):
            key = names[label]
            assert (region, key) not in seen
            seen.add((region, key))
            row, = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
            assert set(row["evidence_ids"]) <= linked
    assert seen == expected


def test_complete_dossier_ledger_separates_comparisons_and_voices():
    from dm_engine.dossier_review import FIELDS, PLAY_CLASSES, COMPARISONS
    from scripts.audit_regional_play import audit, REPORT
    ledger = audit()
    assert ledger == REPORT.read_text()
    assert "270 total, 255 with scoped reports, 15 with fauna evidence only, 0 without dated evidence" in ledger
    assert "Open exceptions by region count — late (5)." in ledger
    for region in CAT.ids("region"):
        dossier = ledger.split(f"### {region}\n", 1)[1].split("\n### ", 1)[0]
        all_claims = CAT.regional_evidence(region, include_comparisons=True)
        normal = {row["id"] for row in CAT.regional_evidence(region)}
        assert {f for row in all_claims for f in row.get("dossier_links", {})} == set(FIELDS)
        assert normal == {row["id"] for row in all_claims if row["classification"] in PLAY_CLASSES}
        assert len({row["fictional_viewpoint"] for row in all_claims}) >= 2
        for claim in all_claims:
            assert claim["classification"] in PLAY_CLASSES | COMPARISONS
            assert claim["url"].startswith("https://") and claim["passage"].strip()
            assert all(claim[field] in dossier for field in (
                "id", "passage", "url", "fictional_viewpoint", "uncertainty"))
        for kind in ("location", "people", "patron", "creature", "item", "magic_item"):
            for row in CAT.regional_content(region, kind, evidence_year=79):
                assert {c["id"] for c in row["evidence"]} <= normal
