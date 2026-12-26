"""Book VIII uses different chapter and section numbering across translations."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()
REPORTS = {
    "dragon_elephant_rival": ("8.32", "India", "india_trade aethiopia_kush"),
    "achlis": ("8.39", "Scadinavia", "germania_magna"),
    "bonasus": ("8.40", "Paeonia", "achaea galatia"),
    "horned_pegasus": ("8, chapter 30", "Aethiopia", "aethiopia_kush cyrenaica"),
    "crocotta": ("8, chapter 30", "Aethiopia", "aethiopia_kush numidia mauretania_tingitana"),
    "leucrocotta": ("8.72", "composite", "aethiopia_kush india_trade"),
    "eale": ("8.73", "horns", "aethiopia_kush"),
    "flint_hide_bull": ("8.74", "flint", "aethiopia_kush"),
    "manticore": ("8.75", "Ctesias", "parthia_core india_trade"),
    "axis_deer": ("8.76", "Liber", "india_trade"),
    "monoceros": ("8, chapter 31", "India", "india_trade aethiopia_kush"),
    "catoblepas": ("8.77", "Nigris", "aethiopia_kush"),
    "basiliscus": ("8.78–79", "Cyrenaica", "cyrenaica"),
    "tarandus": ("8, chapter 52", "Scythia", "germania_magna sarmatia"),
}


@pytest.mark.parametrize("key", REPORTS)
def test_marvel_placement_and_passage(key):
    passage, motif, regions = REPORTS[key]
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "creature", creature_ids=[key], evidence_year=79)
        if region not in regions.split():
            assert not rows
            continue
        row, = rows
        claim, = row["evidence"]
        assert claim["id"] == f"{region}-{key.replace('_', '-')}-marvel"
        assert claim["author"] == "Pliny the Elder" and claim["passage"] == passage
        assert motif in claim["place"] + claim["detail"]
        assert claim["classification"] == "reported tradition" and not row["fauna_evidence"]
        assert row["evidence_limit"] == claim["uncertainty"]
        assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])
        if "chapter" in passage:
            assert "Bostock" in claim["edition"] and "chapter-" in claim["url"]
        else:
            assert "Rackham" in claim["edition"] and "#" in claim["url"]


def test_marvels_preserve_game_limits():
    rows = CAT.regional_content("cyrenaica", "creature", creature_ids=["Basilisk of Cyrenaica"], evidence_year=79)
    basilisk, = rows
    assert "saving throws" in basilisk["evidence_limit"] and "weasels" in basilisk["evidence"][0]["detail"]
    cat, = CAT.regional_content("aethiopia_kush", "creature", creature_ids=["catoblepas"], evidence_year=79)
    assert "no automatic death" in cat["evidence_limit"]
    assert "Rhinoceros" not in CAT.lookup("creature", "monoceros")["name_en"]
    assert "human face and ears" in CAT.creature_profile("manticore")["description"]


def test_live_marvel_claims_reach_every_dossier_placement():
    from scripts.prepare_regional_trial import ARCHIVE, MARKER, load_trial
    intended = {(r, k) for k, (_, _, group) in REPORTS.items() for r in group.split()}
    seen = set()
    for path in sorted(ARCHIVE.glob("codex-candidate-native-*-marvel-*.json")):
        trial = load_trial(path.name)
        region = path.stem.split("-")[-1]
        commands = trial["commands"]
        assert any(c.get("found_report") for c in commands)
        reply = trial["messages"][-1]["text"]
        assert "courier" in reply.lower() and MARKER not in str(trial["messages"])
        links = {i for c in commands if c["exit"] == 0 for i in c.get("linked_ids", [])}
        requested = {k for k in REPORTS if CAT.lookup("creature", k)["name_en"] in trial["prompt"]}
        assert 1 <= len(requested) <= 3
        for key in requested:
            assert f"{region}-{key.replace('_', '-')}-marvel" in links
            assert (region, key) not in seen
            seen.add((region, key))
    assert seen == intended
