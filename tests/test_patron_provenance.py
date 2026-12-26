"""A regional pact can borrow a motif without granting a historical miracle."""
import pytest

from dm_engine.world_catalog import WorldCatalog
from test_agent_skill_contract import agent

CAT = WorldCatalog()


@pytest.mark.parametrize("region,patron,keys", [
    ("africa_byzacium", "ceres", ["ceres-grain", "wheat-yield"]),
    ("hispania_tarraconensis", "terra_mater", ["sacred-parent", "medulas"]),
    ("mesopotamia_rome", "sin_harran", ["harran-brick"]),
    ("bithynia", "poseidon", ["amycos"]),
    ("insularum_graeciae", "poseidon", ["tenos"]),
    ("italia", "vesta", ["living-flame"]),
    ("mauretania_tingitana", "atlas", ["atlas-mountain"]),
    ("india_trade", "yaksha", ["bharhut"]),
    ("achaea", "asclepius", ["epidaurus"]),
    ("aegyptus", "sarapis", ["temple", "canopus"]),
    ("aethiopia_kush", "apedemak", ["naqa"]),
    ("armenia_minor", "anahit", ["anaitis"]),
    ("asia_minor", "artemis_ephesia", ["artemis", "rebuilding"]),
    ("britannia", "sulis", ["bath"]),
    ("cappadocia", "ma_comana", ["comana", "ma"]),
    ("cyrenaica", "apollo_cyrene", ["apollo"]),
    ("galatia", "mater_deum", ["pessinus", "agdistis"]),
    ("magna_graecia", "persephone", ["votive"]),
    ("parthia_core", "mithra_iranian", ["mithras"]),
    ("serica_trade", "xiwangmu", ["queen-mother"]),
    ("syria", "atargatis", ["mabog"]),
])
def test_patron_read_matches_only_local_claims(region, patron, keys):
    row, = CAT.regional_content(region, "patron", evidence_year=79)
    assert row["id"] == patron
    assert row["definition"] == CAT.lookup("patron", patron)
    assert "invent" in row["evidence_limit"]
    assert row["evidence_ids"] == [f"{region}-{k}" for k in keys]
    claims = row.pop("evidence")
    assert [c["id"] for c in claims] == row["evidence_ids"]
    assert [row] == CAT.regional_content(region, "patron")
    for claim in claims:
        assert claim["region_id"] == region and claim["as_of_year"] == 79
        assert claim["source_date"] and claim["uncertainty"]
        assert not CAT.regional_evidence(region, year=80, claim_id=claim["id"])
        foreign = "aegyptus" if region == "achaea" else "achaea"
        assert not CAT.regional_evidence(foreign, year=79, claim_id=claim["id"])
    claims[0]["detail"] = "altered"
    assert CAT.regional_content(region, "patron", evidence_year=79)[0]["evidence"][0]["detail"] != "altered"


@pytest.mark.parametrize("year", [0, True, 79.0, "79", 78, 80])
def test_patron_date_and_filter_rejection(year):
    with pytest.raises(ValueError):
        CAT.regional_content("achaea", "patron", evidence_year=year)
    with pytest.raises(ValueError):
        CAT.regional_content("achaea", "patron", item_query="asclepius")


def test_no_fallback_to_an_unrelated_sanctuary(monkeypatch):
    catalog = WorldCatalog()
    pack = catalog.region_bible("achaea")
    del pack["catalog_reviews"]["patron"]["asclepius"]
    monkeypatch.setattr(catalog, "region_bible", lambda region: pack)
    row, = catalog.regional_content("achaea", "patron", evidence_year=79)
    assert row["id"] == "asclepius" and row["evidence"] == []


def test_patron_read_after_process_restart(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Petitioner", starting_region="achaea"))["campaign_id"]
    req = dict(method="regional_content", args=["achaea", "patron"], kwargs=dict(evidence_year=79))
    row, = call("read", req, cid)["result"]
    claim, = row["evidence"]
    assert claim["passage"] == "8.6.15" and "tablets" in claim["detail"]
    req["kwargs"]["evidence_year"] = 80
    call("read", req, cid, success=False)
    assert call("status", campaign=cid)["revision"] == 0


def test_poseidon_pact_is_shared_but_the_epic_and_festival_are_not():
    epic, = CAT.regional_content("bithynia", "patron", evidence_year=79)
    island, = CAT.regional_content("insularum_graeciae", "patron", evidence_year=79)
    assert epic["definition"] == island["definition"]
    assert epic["evidence"][0]["classification"] == "reported tradition"
    assert "Amycus" in epic["evidence"][0]["detail"]
    assert island["evidence"][0]["classification"] == "attributed report"
    assert "Tenos" in island["evidence"][0]["detail"]
    assert not CAT.regional_evidence("bithynia", claim_id="insularum_graeciae-tenos")
    assert not CAT.regional_evidence("insularum_graeciae", claim_id="bithynia-amycos")


@pytest.mark.parametrize("region,patron,key", [
    ("gallia_aquitania", "montanus", "pyrenees"),
    ("gallia_lugdunensis", "nemeton", "oak-groves"),
    ("gallia_narbonensis", "rhodanus", "rhone-canal"),
    ("germania_inferior", "rhenus", "delta"),
    ("germania_magna", "grove_keeper", "luminaries"),
    ("iudaea", "wilderness_keeper", "jericho"),
    ("sarmatia", "steppe_ancestor", "ancestral-graves"),
])
def test_authored_patron_is_explicitly_fictional(region, patron, key):
    row, = CAT.regional_content(region, "patron", evidence_year=79)
    assert row["id"] == patron and row["patron_basis"] == "fictional figure"
    assert "patron is invented" in row["evidence_limit"]
    assert [c["id"] for c in row["evidence"]] == [f"{region}-{key}"]
    assert "patron_basis" not in CAT.lookup("patron", patron)
    assert not CAT.regional_evidence(region, year=80, claim_id=f"{region}-{key}")


COMPARISONS = [
    ("africa_proconsularis", "caelestis", "severan-lion", "later comparison"),
    ("numidia", "saturnus_africanus", "saturn-fragment", "later comparison"),
    ("gallia_belgica", "epona", "tawern-relief", "undated comparison"),
    ("hispania_lusitania", "endovelicus", "augurinus-altar", "undated comparison"),
]


@pytest.mark.parametrize("region,patron,key,classification", COMPARISONS)
def test_comparison_only_patron_requires_a_separate_editorial_read(region, patron, key, classification):
    row, = CAT.regional_content(region, "patron", evidence_year=79)
    assert row["id"] == patron and row["patron_basis"] == "comparison only"
    assert not row["evidence"] and "evidence_ids" not in row and "comparison_ids" not in row
    claim = f"{region}-{key}"
    assert not CAT.regional_evidence(region, claim_id=claim)
    evidence, = CAT.regional_evidence(region, claim_id=claim, include_comparisons=True)
    assert evidence["classification"] == classification
    assert not CAT.regional_evidence(region, year=80, claim_id=claim, include_comparisons=True)
    assert not CAT.regional_evidence("achaea", claim_id=claim, include_comparisons=True)


@pytest.mark.parametrize("change", [
    {"comparison_ids": []}, {"comparison_ids": ["gallia_belgica-tawern-relief"]},
    {"comparison_ids": ["numidia-cirta"]}, {"comparison_ids": ["numidia-saturn-fragment"] * 2},
    {"evidence_ids": ["numidia-cirta"]}, {"patron_basis": "fictional figure"},
    {"evidence_limit": ""}, {"caution_only": True},
])
def test_validator_rejects_mixed_patron_categories(change):
    from scripts.validate_rules_data import validate_catalog_reviews
    pack = CAT.region_bible("numidia")
    pack["catalog_reviews"]["patron"]["saturnus_africanus"].update(change)
    anchors = {c["id"]: "numidia" for c in CAT.regional_evidence("numidia")}
    errors = []
    validate_catalog_reviews("numidia", pack, CAT, anchors, errors, {"numidia-saturn-fragment": "numidia"})
    assert len(errors) == 1 and "saturnus_africanus" in errors[0]


def test_no_patron_missing_an_explicit_review():
    for region in CAT.ids("region"):
        row, = CAT.regional_content(region, "patron", evidence_year=79)
        assert row["evidence_limit"]
        assert bool(row["evidence"]) == (row.get("patron_basis") != "comparison only")


def test_editorial_lookup_does_not_leak_to_next_bridge_process(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Toll", starting_region="africa_proconsularis"))["campaign_id"]
    key = "africa_proconsularis-severan-lion"
    request = dict(method="regional_evidence", args=["africa_proconsularis"],
                   kwargs=dict(year=79, claim_id=key, include_comparisons=True))
    coin, = call("read", request, cid)["result"]
    assert coin["source_date"] == "204 CE"
    del request["kwargs"]["include_comparisons"]
    assert call("read", request, cid)["result"] == []
    advice = call("read", dict(method="regional_content", args=["africa_proconsularis", "patron"],
                              kwargs=dict(evidence_year=79)), cid)
    assert advice["revision"] == 0
    assert advice["result"][0]["evidence"] == []
    assert key not in str(advice) and "1966.51" not in str(advice)
