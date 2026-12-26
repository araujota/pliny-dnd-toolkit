"""Date and identity boundaries for the public historical evidence read."""
import json
from pathlib import Path

import pytest

from dm_engine.context_assembler import get_turn_context
from dm_engine.world_catalog import WorldCatalog
from test_agent_skill_contract import agent

ROOT = Path(__file__).resolve().parents[1]
ROWS = json.loads((ROOT / "data/world/regional_evidence.json").read_text())["claims"]
CAT = WorldCatalog()


def test_claim_ids_unique_and_fully_scoped():
    assert {r["region_id"] for r in ROWS} == set(CAT.ids("region"))
    assert len({r["id"] for r in ROWS}) == len(ROWS)
    for row in ROWS:
        for key in ("place", "tradition", "author", "edition", "passage", "source_date",
                    "detail", "uncertainty", "fictional_viewpoint", "reviewer"):
            assert row[key].strip()
        assert row["url"].startswith("https://")
        assert row["id"].startswith(row["region_id"] + "-")
        assert row["as_of_year"] == 79


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row["id"])
def test_claim_in_only_its_region_and_period(row):
    region, key = row["region_id"], row["id"]
    comparison = row["classification"] in {"later comparison", "undated comparison"}
    assert bool(CAT.regional_evidence(region, claim_id=key)) != comparison
    match = CAT.regional_evidence(region, claim_id=key, include_comparisons=True)
    assert len(match) == 1
    assert {k: match[0][k] for k in row} == row
    match[0]["detail"] = "changed"
    assert CAT.regional_evidence(region, claim_id=key, include_comparisons=True)[0]["detail"] == row["detail"]
    assert not CAT.regional_evidence(region, year=80, claim_id=key)
    assert not CAT.regional_evidence(region, year=78, claim_id=key)
    assert not CAT.regional_evidence("italia" if region != "italia" else "achaea", claim_id=key)
    context = get_turn_context(region, starting_date="79 CE", budget_tokens=4000)
    assert (key in context) != comparison
    assert "Verify historical claims with regional_evidence" in context
    assert "Fictional local association" in context
    assert key not in get_turn_context(region, starting_date="80 CE", budget_tokens=4000)


def test_restarted_evidence_read_distinguishes_sanctuaries(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Canal", starting_region="aegyptus"), None)["campaign_id"]
    def read(**kwargs):
        r = call("read", dict(method="regional_evidence", args=["aegyptus"], kwargs=kwargs), cid)
        assert r["revision"] == 0
        return r["result"]
    assert read(claim_id="aegyptus-canopus")[0]["passage"] == "17.1.17"
    assert read(claim_id="aegyptus-temple")[0]["passage"] == "17.1.10"
    assert not read(year=80)
    with pytest.raises(ValueError):
        CAT.regional_evidence("aegyptus", year=True)


def test_dossier_links_are_scoped_and_expire_after_edits():
    from copy import deepcopy
    from dm_engine.dossier_review import FIELDS, verified_fields

    register = json.loads((ROOT / "data/world/regional_evidence.json").read_text())
    for region, links in register["paragraph_reviews"].items():
        dossier = CAT.region_bible(region)
        assert set(verified_fields(dossier, ROWS, links)) == set(FIELDS)
        for field in FIELDS:
            key = links[field]["claims"][0]
            record, = CAT.regional_evidence(region, claim_id=key, include_comparisons=True)
            assert record["dossier_links"][field] == links[field]["limit"]
            assert field not in verified_fields({**dossier, field: "changed"}, ROWS, links)
            assert field not in verified_fields(dossier, ROWS, {k:v for k,v in links.items() if k != field})
            for change in ({"detail":"changed"}, {"region_id":"elsewhere"}, {"as_of_year":80}):
                altered = deepcopy(ROWS)
                next(r for r in altered if r["id"] == key).update(change)
                assert field not in verified_fields(dossier, altered, links)


def test_validator_rejects_dossier_drift_and_missing_provenance(monkeypatch):
    from scripts import validate_rules_data as validator
    load = validator.load_json

    def changed(path):
        data = load(path)
        if path.name == "research_bible.json":
            data["regions_79"]["achaea"]["daily_life"] += " Added unsupported detail."
        if path.name == "regional_evidence.json":
            del data["paragraph_reviews"]["aegyptus"]
            data["claims"][0]["reviewer"] = ""
            data["claims"].append(data["claims"][0])
        return data

    monkeypatch.setattr(validator, "load_json", changed)
    errors = []
    validator.validate_regional_evidence(errors)
    assert any("coverage must match" in err for err in errors)
    assert any("review for achaea" in err for err in errors)
    assert any("missing reviewer" in err for err in errors)
    assert any("duplicate regional evidence" in err for err in errors)


def test_later_mirror_is_editorial_only(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Silk", starting_region="serica_trade"))["campaign_id"]

    def read(**options):
        payload = dict(method="regional_evidence", args=["serica_trade"],
                       kwargs=dict(claim_id="serica_trade-mirror", **options))
        response = call("read", payload, cid)
        assert response["revision"] == 0
        return response["result"]

    assert not read()
    assert read(include_comparisons=True)[0]["classification"] == "later comparison"
    assert not read(include_comparisons=True, year=80)
    with pytest.raises(ValueError, match="boolean"):
        CAT.regional_evidence("serica_trade", include_comparisons="false")


def test_every_primary_destination_has_playable_local_support():
    for region in CAT.ids("region"):
        places = CAT.regional_content(region, "location")
        anchored = [p["definition"] for p in places if p["definition"].get("evidence_ids")]
        fictional = [p["definition"] for p in places if p["definition"]["evidence_status"].startswith("invented")]
        assert len(anchored) == len(fictional) == 1
        assert len(places) == len(anchored) + len(fictional)
        assert not fictional[0].get("evidence_ids")
        for key in anchored[0]["evidence_ids"]:
            row, = CAT.regional_evidence(region, claim_id=key)
            assert row["region_id"] == region and row["id"] == key


def test_location_audit_rejects_comparators_inventions_and_foreign_claims(monkeypatch):
    from scripts import validate_rules_data as validator
    load = validator.load_json

    def changed(path):
        data = load(path)
        if path.name == "research_bible.json":
            sites = data["locations"]
            sites["meroe"]["evidence_ids"] = ["achaea-oracle"]
            sites["han_western_routes"]["evidence_ids"] = ["serica_trade-mirror"]
            sites["nilometer_reed_jetty"]["evidence_ids"] = ["aegyptus-gauge"]
            del sites["misenum"]["evidence_ids"]
        return data

    monkeypatch.setattr(validator, "load_json", changed)
    errors = []
    validator.validate_regional_evidence(errors)
    for key in ("meroe", "han_western_routes", "nilometer_reed_jetty", "misenum"):
        assert any(key in error for error in errors)


def test_editorial_review_is_read_only_and_old_prose_is_outside_runtime(tmp_path):
    from scripts.review_dossier import WORLD, inspect_field

    leads = json.loads((ROOT / "openspec/changes/improve-dm-readiness/research-leads.json").read_text())
    assert set(leads["regions"]) == set(CAT.ids("region"))
    assert len(leads["places"]) == 32
    evidence = (WORLD / "regional_evidence.json").read_bytes()
    assert set(json.loads(evidence)) == {"claims", "paragraph_reviews"}
    (tmp_path / "regional_evidence.json").write_bytes(evidence)
    bible = json.loads((WORLD / "research_bible.json").read_text())
    bible["regions_79"]["aegyptus"]["daily_life"] += " Unreviewed edit."
    path = tmp_path / "research_bible.json"
    path.write_text(json.dumps(bible))
    original = path.read_bytes()
    result = inspect_field("aegyptus", "daily_life", tmp_path)
    assert not result["unchanged"] and result["proposed"] != result["recorded"]
    assert result["sources"][0]["id"] == "aegyptus-canopus"
    assert inspect_field("aegyptus", "religion_and_myth", tmp_path)["unchanged"]
    assert path.read_bytes() == original
    assert (tmp_path / "regional_evidence.json").read_bytes() == evidence


def test_fish_traditions_do_not_travel_with_the_actor():
    for region in ("syria", "asia_minor", "insularum_graeciae", "syria"):
        fish = next(r for r in CAT.regional_content(region, "creature")
                    if r["id"] == "oracular_fish")
        raw = next(r for r in CAT.region_creatures(region)
                   if r["creature_id"] == "oracular_fish")
        assert raw["definition"] == fish["definition"]
        assert raw.get("evidence_ids") == fish.get("evidence_ids")
        if region == "insularum_graeciae":
            assert fish["evidence_ids"] == ["insularum_graeciae-oracular-fish-coast"]
            claim, = CAT.regional_evidence(region, claim_id=fish["evidence_ids"][0])
            assert "Chios" in claim["detail"] and "hand" in claim["detail"]
            assert "flute" not in claim["detail"] and "attendants" not in claim["detail"]
            assert "island oracle is invented" in fish["evidence_limit"]
            continue
        assert fish["evidence_ids"] == [region + "-fish"]
        claim, = CAT.regional_evidence(region, claim_id=fish["evidence_ids"][0])
        assert ("flute" in claim["detail"]) == (region == "asia_minor")
        assert ("attendants" in claim["detail"]) == (region == "syria")
        fish["evidence_ids"].clear()
    assert "evidence_ids" not in CAT.lookup("creature", "oracular_fish")


@pytest.mark.parametrize("key", ["asia_minor-fish", "unknown", None, ["syria-mabog"]])
def test_catalog_review_rejects_foreign_or_broken_anchor(key):
    from scripts.validate_rules_data import validate_catalog_reviews
    pack = CAT.region_bible("syria")
    review = pack["catalog_reviews"]["patron"]["atargatis"]
    anchors = {row["id"]: row["region_id"] for row in ROWS}
    errors = []
    validate_catalog_reviews("syria", pack, CAT, anchors, errors)
    assert not errors
    review["evidence_ids"] = [key]
    validate_catalog_reviews("syria", pack, CAT, anchors, errors)
    assert errors == ["Invalid regional review syria/patron/atargatis"]


def test_named_treasures_have_scoped_limits_without_changing_effects():
    for kind, entries in CAT.region_bible("syria")["catalog_reviews"].items():
        records = {row["id"]: row for row in CAT.regional_content("syria", kind)}
        for key, link in entries.items():
            scoped = records[key]
            assert scoped.pop("evidence_ids") == link["evidence_ids"]
            assert scoped.pop("evidence_limit") == link["evidence_limit"]
            assert scoped["definition"] == CAT.lookup(kind, key)
    # A possible origin does not put the item into another region's curated stock.
    assert "asia_minor" in CAT.lookup("magic_item", "galli_eunuch_dagger")["region_origin"]
    assert all(r["id"] != "galli_eunuch_dagger"
               for r in CAT.regional_content("asia_minor", "magic_item"))
    priest = next(r for r in CAT.regional_content("mesopotamia_rome", "creature")
                  if r["id"] == "atargatis_fish_priest")
    assert priest["evidence_ids"] == ["mesopotamia_rome-chabura-feeding"]
    claim, = CAT.regional_evidence("mesopotamia_rome", claim_id=priest["evidence_ids"][0])
    assert "Chabura" in claim["detail"] and "Atargatis" not in claim["detail"]
    assert "Hierapolis in Syria" in priest["evidence_limit"]


@pytest.mark.parametrize("fault", ["empty", "duplicate", "unreachable", "missing_limit", "unknown_kind"])
def test_catalog_review_requires_reachable_record_and_precise_limit(fault):
    from scripts.validate_rules_data import validate_catalog_reviews
    pack = CAT.region_bible("syria")
    reviews = pack["catalog_reviews"]
    link = reviews["patron"]["atargatis"]
    if fault == "empty":
        link["evidence_ids"] = []
    elif fault == "duplicate":
        link["evidence_ids"] *= 2
    elif fault == "unreachable":
        reviews["patron"]["sol"] = reviews["patron"].pop("atargatis")
    elif fault == "missing_limit":
        link["evidence_limit"] = "  "
    else:
        reviews["god"] = reviews.pop("patron")
    errors = []
    validate_catalog_reviews("syria", pack, CAT,
                             {row["id"]: row["region_id"] for row in ROWS}, errors)
    assert len(errors) == 1


def test_misplaced_treasure_id_explains_correct_kind_without_resolving_it():
    key = "hierapolis_silver_fish"
    with pytest.raises(ValueError, match="kind magic_item"):
        CAT.lookup("treasure", key)
    with pytest.raises(KeyError, match="kind magic_item"):
        CAT.lookup("item", key)
    with pytest.raises(KeyError, match="kind item"):
        CAT.lookup("magic_item", "dagger")
    with pytest.raises(KeyError) as error:
        CAT.lookup("item", "missing_silver_fish")
    assert error.value.args == ("missing_silver_fish",)
    assert CAT.lookup("magic_item", key)["value_cp"] == 2400


def test_regional_treasure_gives_both_supported_paths():
    with pytest.raises(ValueError, match="magic_item.*item for ordinary goods"):
        CAT.regional_content("syria", "treasure")


def test_anatolian_game_region_does_not_assign_a_province_or_move_the_party():
    claim, = CAT.regional_evidence("asia_minor", claim_id="asia_minor-fish")
    row = next(r for r in CAT.regional_content("asia_minor", "creature")
               if r["id"] == "oracular_fish")
    assert row["evidence_limit"] == claim["uncertainty"]
    assert "outside the Roman province of Asia" in claim["uncertainty"]
    assert "Ephesus" in claim["uncertainty"]


@pytest.mark.parametrize("year", ["79 CE", "50 CE"])
def test_campaign_header_omits_undated_british_description(year):
    from dm_engine.context_assembler import assemble_region_context

    description = CAT.lookup("region", "britannia")["description"]
    assert description in assemble_region_context("britannia")
    for budget in (350, 4000):
        context = get_turn_context("britannia", starting_date=year, budget_tokens=budget)
        assert "Britannia" in context and description not in context
    assert ("britannia-wookey-lead" in context) == (year == "79 CE")
    assert "Setting leads only, no proven origin" in context


@pytest.mark.parametrize("region", sorted(CAT.ids("region")))
def test_short_campaign_context_identifies_catalog_key_before_any_dossier(region):
    for date in ("79 CE", "50 CE"):
        text = get_turn_context(region, starting_date=date, budget_tokens=350)
        header = text.split("## Region\n", 1)[1].split("## ", 1)[0]
        assert f"Region ID: {region}\n" in header
        assert CAT.lookup("region", region)["name"] in header


def test_unknown_market_directs_reader_to_exact_key_without_aliasing():
    with pytest.raises(KeyError, match="Region ID from context"):
        CAT.regional_content("india", "item")
    with pytest.raises(KeyError, match="Region ID from context"):
        CAT.regional_evidence("india")
    assert CAT.regional_content("india_trade", "item")


def test_focused_merchant_read_returns_only_local_evidence_after_restart(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Oil", starting_region="africa_byzacium"))["campaign_id"]
    request = dict(method="regional_content", args=["africa_byzacium", "item"],
                   kwargs=dict(item_query="olive oil", evidence_year=79))
    result = call("read", request, cid)
    assert result["revision"] == 0
    oil, = result["result"]
    assert oil["id"] == "olive_oil_jar" and oil["definition"]["value_cp"] == 80
    passage, = oil["evidence"]
    assert passage["id"] == "africa_byzacium-wheat-yield"
    assert "150" in passage["detail"] and "wheat" in passage["detail"]
    request["kwargs"]["item_query"] = "furs"
    assert call("read", request, cid)["result"] == []
    request["kwargs"]["evidence_year"] = 80
    call("read", request, cid, success=False)
    assert call("status", campaign=cid)["revision"] == 0


@pytest.mark.parametrize("region", sorted(CAT.ids("region")))
def test_people_read_keeps_roster_and_scopes_claims(region):
    rows = CAT.regional_content(region, "people", evidence_year=79)
    assert [r["id"] for r in rows] == [r["id"] for r in CAT.regional_content(region, "people")]
    for row in rows:
        assert row["evidence"] and row["evidence_limit"] and row["individual_limit"]
        assert all(c["region_id"] == region for c in row["evidence"])
        assert set(row["definition"]) <= {"id", "name", "name_en", "region_ids", "evidence_status"}
    with pytest.raises(ValueError, match="79 CE"):
        CAT.regional_content(region, "people", evidence_year=80)


def test_ascetic_practice_and_fictional_marvels_are_distinct():
    from dm_engine.context_assembler import regional_lore_block

    rows = {r["id"]: r for r in CAT.regional_content("india_trade", "people", evidence_year=79)}
    for key, passage in (("monopyres", "7.10"), ("sciapodes", "7.23"), ("gymnosophistae", "7.22")):
        assert rows[key]["evidence"][0]["passage"] == passage
        assert ("Fictional" in rows[key]["definition"]["evidence_status"]) == (key != "gymnosophistae")
    context = regional_lore_block("india_trade", use_79_bible=True)
    assert context.count("Fictional playable marvel") == 2
    assert "Reported philosophical background" in context and "Local peoples:" not in context
    assert "Local peoples:" in regional_lore_block("india_trade")


def test_all_people_links_excluded_outside_local_roster():
    seen = set()
    count = 0
    for region in sorted(CAT.ids("region")):
        rows = CAT.regional_content(region, "people", evidence_year=79)
        keys = {key for row in rows for key in row["evidence_ids"]}
        assert seen.isdisjoint(keys)
        seen.update(keys)
        for row in rows:
            assert [c["id"] for c in row["evidence"]] == row["evidence_ids"]
            assert all(c["as_of_year"] == 79 for c in row["evidence"])
        count += len(rows)
    assert count == 62


def test_euphrates_boundary_is_not_the_fictional_crossing():
    claim = next(c for c in CAT.regional_evidence("armenia_minor") if c["id"] == "armenia_minor-boundary")
    assert claim["passage"] == "6.23–26"
    assert "between Cappadocia and Greater Armenia" in claim["detail"]
    assert set(claim["dossier_links"]) == {"historical_baseline", "daily_life"}
    assert "crossing is fictional" in CAT.region_bible("armenia_minor")["historical_baseline"]


MOTIFS = {"crystal_starlens": "37.23", "gagates_seal": "36, chapter 34",
          "mistletoe_locket": "16, chapter 95", "coral_child_ward": "32, chapter 11",
          "magnet_lodestone": "36, chapter 25"}


def test_dated_magic_preserves_game_rules_and_separates_provenance():
    placements = []
    for region in CAT.ids("region"):
        default = CAT.regional_content(region, "magic_item")
        rows = CAT.regional_content(region, "magic_item", evidence_year=79)
        assert [r["id"] for r in rows] == [r["id"] for r in default]
        for row in rows:
            assert row["definition"] == CAT.lookup("magic_item", row["id"])
            assert [c["id"] for c in row["evidence"]] == row.get("evidence_ids", [])
            assert all(c["region_id"] == region and c["as_of_year"] == 79 for c in row["evidence"])
            if row.get("magic_basis") == "comparison only":
                assert not row["evidence"] and "No dated 79 CE support" in row["evidence_limit"]
            elif not row["evidence"]:
                assert "Unreviewed" in row["evidence_limit"]
            if row["id"] in MOTIFS:
                placements.append(region)
                assert row["definition"]["effect_status"] == "narrator_adjudicated"
                assert row["evidence"][0]["passage"] == MOTIFS[row["id"]]
                assert "fictional" in row["evidence_limit"]
    assert len(placements) == 34 and len(set(placements)) == 26


def test_magic_reviews_reject_foreign_stock_and_wrong_dates():
    assert "gagates_seal" not in {r["id"] for r in CAT.regional_content("aegyptus", "magic_item", evidence_year=79)}
    with pytest.raises(ValueError, match="79 CE"):
        CAT.regional_content("britannia", "magic_item", evidence_year=80)
    with pytest.raises(ValueError, match="item_query"):
        CAT.regional_content("britannia", "magic_item", evidence_year=79, item_query="jet")


def test_named_treasure_read_is_scoped_and_preserves_full_browse():
    region = "achaea"
    full = CAT.regional_content(region, "magic_item", evidence_year=79)
    names = ["Amethyst Cup Token", " torpedo_GLASS ", "Torpedo Glass", "Gagates Jet Seal"]
    matches = CAT.regional_content(region, "magic_item", evidence_year=79, magic_names=names)
    assert matches == [r for r in full if r["id"] in {"amethyst_cup_token", "torpedo_glass"}]
    assert len(full) > len(matches) == 2
    matches[0]["definition"].clear()
    assert CAT.regional_content(region, "magic_item", evidence_year=79) == full
    for missing in ("glass", "Gagates Jet Seal"):
        assert not CAT.regional_content(region, "magic_item", magic_names=[missing])
    with pytest.raises(ValueError, match="magic_names"):
        CAT.regional_content(region, "item", magic_names=names)


@pytest.mark.parametrize("names", ["Glass", [], [" "], ["x" * 129], [3], [None], ["glass"] * 9])
def test_invalid_treasure_selection_never_defaults_to_full_roster(names):
    with pytest.raises(ValueError, match="magic_names"):
        CAT.regional_content("achaea", "magic_item", magic_names=names)


def test_second_treasure_placements_and_trade_boundaries():
    expected = {"torpedo_glass": "9, chapter 67", "amethyst_cup_token": "37.121–122",
                "amber_oath_bead": "37.48", "purple_standard": "9, chapter 60",
                "frankincense_censer": "12, chapter 32"}
    rows = {}
    for region in CAT.ids("region"):
        for row in CAT.regional_content(region, "magic_item", evidence_year=79, magic_names=list(expected)):
            rows[region, row["id"]] = row
            assert row["evidence"][0]["passage"] == expected[row["id"]]
            assert "fictional" in row["evidence_limit"]
            assert row["definition"]["effect_status"] == "narrator_adjudicated"
    assert len(rows) == 24
    assert len({r for r, _ in rows}) == 22
    for region, item, local in [
        ("aethiopia_kush", "frankincense_censer", "malao-incense"),
        ("india_trade", "frankincense_censer", "barbaricum-resins"),
        ("syria", "frankincense_censer", "gaza-route"),
        ("asia_minor", "purple_standard", "tyrian-purple"),
        ("germania_magna", "amber_oath_bead", "amber"),
    ]:
        assert rows[region, item]["evidence"][1]["id"] == f"{region}-{local}"


@pytest.mark.parametrize("region,key,links", [
    ("aethiopia_kush", "meroitic_lion_plaque", ["king-plaque", "naqa"]),
    ("serica_trade", "han_bronze_mirror", ["knobs-swirls"]),
    ("parthia_core", "mithra_oath_seal", ["susa-hall", "mithras"]),
    ("india_trade", "yaksha_votive", ["bharhut"]),
    ("magna_graecia", "locrian_votive_tablet", ["votive"]),
    ("cappadocia", "comana_votive_disk", ["comana", "ma"]),
    ("galatia", "pessinus_black_pebble", ["pessinus", "agdistis"]),
    ("cyrenaica", "silphium_impression", ["silphium"]),
    ("gallia_narbonensis", "massaliot_anchor", ["rhone-canal", "ephesium"]),
    ("mesopotamia_rome", "star_calendar_tablet", ["scholars"]),
])
def test_regional_objects_keep_source_and_replica_separate(region, key, links):
    query = dict(magic_names=[CAT.lookup("magic_item", key)["display_name"]], evidence_year=79)
    row, = CAT.regional_content(region, "magic_item", **query)
    assert [c["id"] for c in row["evidence"]] == [region + "-" + suffix for suffix in links]
    assert "fictional" in row["evidence_limit"]
    assert not CAT.regional_content("britannia", "magic_item", **query)
    with pytest.raises(ValueError, match="79 CE"):
        CAT.regional_content(region, "magic_item", magic_names=[key], evidence_year=78)


@pytest.mark.parametrize("key,suffix,total", [
    ("papyrus_witness", "paper-making", 3), ("pearl_of_tides", "pearl-ocean", 4),
    ("theophrastus_rock", "touchstone", 2), ("remora_votive", "ship-stopper", 3),
])
def test_fourth_material_placements_and_preexisting_evidence(key, suffix, total):
    placements = 0
    for region in CAT.ids("region"):
        rows = CAT.regional_content(region, "magic_item", evidence_year=79, magic_names=[key])
        if not rows:
            continue
        row, = rows
        if region == "aegyptus" and key == "papyrus_witness":
            assert row["evidence_ids"] == ["aegyptus-paper"]
        elif region == "india_trade" and key == "pearl_of_tides":
            assert row["evidence_ids"] == ["india_trade-pearls"]
        else:
            assert row["evidence_ids"] == [region + "-" + suffix]
            placements += 1
        if key == "theophrastus_rock":
            assert row["evidence"][0]["author"] == "Theophrastus"
            assert "gold" in row["evidence"][0]["detail"]
            assert "game invention" in row["definition"]["pliny_ref"]
            assert "as a reaction" in row["definition"]["effect"]
            assert row["definition"]["attunement"]
    assert placements == total


@pytest.mark.parametrize("region,item,ref", [
    ("africa_proconsularis", "caelestis_crescent", "severan-lion"),
    ("gallia_aquitania", "spring_votive", "dedications"),
    ("gallia_belgica", "cavalry_votive", "tawern-relief"),
    ("hispania_lusitania", "endovelicus_votive", "augurinus-altar"),
])
def test_undated_treasure_is_playable_without_importing_later_evidence(region, item, ref):
    key = region + "-" + ref
    row, = CAT.regional_content(region, "magic_item", magic_names=[item], evidence_year=79)
    assert row["magic_basis"] == "comparison only" and not row["evidence"]
    assert row["definition"]["effect"] and key not in str(row)
    assert "comparison_ids" not in row and "evidence_ids" not in row
    assert not CAT.regional_evidence(region, claim_id=key)
    comparison, = CAT.regional_evidence(region, include_comparisons=True, claim_id=key)
    assert comparison["classification"] in {"later comparison", "undated comparison"}
    assert not CAT.regional_evidence(region, year=80, claim_id=key, include_comparisons=True)
    assert not CAT.regional_evidence("italia", claim_id=key, include_comparisons=True)


@pytest.mark.parametrize("change", [
    {"comparison_ids": ["africa_proconsularis-severan-lion"] * 2},
    {"comparison_ids": ["gallia_belgica-tawern-relief"]},
    {"comparison_ids": ["africa_proconsularis-carthage"]},
    {"evidence_ids": ["africa_proconsularis-carthage"]}, {"patron_basis": "comparison only"},
])
def test_magic_comparison_cannot_mix_periods_regions_or_kinds(change):
    from scripts.validate_rules_data import validate_catalog_reviews
    region = "africa_proconsularis"
    review = CAT.region_bible(region)["catalog_reviews"]["magic_item"]["caelestis_crescent"]
    review.update(change)
    errors = []
    validate_catalog_reviews(region, {"catalog_reviews": {"magic_item": {"caelestis_crescent": review}}},
                             CAT, {}, errors, {"africa_proconsularis-severan-lion": region,
                                               "gallia_belgica-tawern-relief": "gallia_belgica"})
    assert errors == ["Invalid magic_item comparison africa_proconsularis/caelestis_crescent"]


def test_iberian_inscriptions_cannot_move_sites_or_authenticate_game_powers():
    region = "hispania_tarraconensis"
    torc, water = CAT.regional_content(region, "magic_item", magic_names=[
        "bandua_warrior_torc", "Water of Endovelicus"], evidence_year=79)
    assert torc["id"] == "bandua_warrior_torC"
    assert "wheel" in torc["evidence_limit"] and torc["definition"]["attunement"]
    assert "Lusitania" in water["evidence_limit"]
    for row in (torc, water):
        assert not row["evidence"] and row["magic_basis"] == "comparison only"
        assert "comparison_ids" not in row
    refs = {x["id"]: x for x in CAT.regional_evidence(region, include_comparisons=True)}
    assert "granite" in refs[region + "-sarreaus"]["detail"]
    assert "Lusitania" in refs[region + "-lusitanian-altar"]["place"]
    assert "Belenus" not in water["definition"]["pliny_ref"]


def test_magic_names_keep_individual_motifs_for_distinct_game_effects():
    rows = CAT.regional_content("gallia_lugdunensis", "magic_item", evidence_year=79,
                                magic_names=["Ring of Taranis", "Golden Sickle of Gaul", "Emerald of Vitality"])
    passages = {row["id"]: row["evidence"][0]["passage"] for row in rows}
    assert passages == {"golden_sickle_of_gaul": "16, chapter 95",
                        "taranis_thunder_ring": "1.444–446", "emerald_of_vitality": "37.62–63"}


def test_comparison_item_ids_scope_one_editorial_read():
    region = "hispania_tarraconensis"
    requested = ["endovelicus_healing_spring_water", "bandua_warrior_torC", "bandua_warrior_torC",
                 "celtiberian_oath_bracelet", "cavalry_votive"]
    opts = dict(include_comparisons=True, comparison_item_ids=requested)
    rows = CAT.regional_evidence(region, **opts)
    assert [c["id"] for c in rows] == [region + "-sarreaus", region + "-lusitanian-altar"]
    assert not CAT.regional_evidence(region, year=80, **opts)
    assert not CAT.regional_evidence("achaea", **opts)
    assert not CAT.regional_evidence(region, include_comparisons=True, comparison_item_ids=["cavalry_votive"])
    rows[0]["detail"] = "mutated"
    assert CAT.regional_evidence(region, **opts)[0]["detail"] != "mutated"
    assert all("comparison" not in c["classification"] for c in CAT.regional_evidence(region))


@pytest.mark.parametrize("kwargs", [
    {"comparison_item_ids": ["cavalry_votive"]},
    {"comparison_item_ids": ["cavalry_votive"], "include_comparisons": True, "claim_id": "a"},
    *[{"comparison_item_ids": value, "include_comparisons": True}
      for value in ([], "id", [" "], [None], ["x" * 129], ["x"] * 9)],
])
def test_invalid_comparison_filter_never_falls_back_to_whole_register(kwargs):
    with pytest.raises(ValueError, match="comparison_item_ids"):
        CAT.regional_evidence("gallia_belgica", **kwargs)


def test_all_magic_placements_have_a_local_scope_and_date_boundary():
    universe = set(CAT.ids("magic_item"))
    total = withheld = 0
    for region in CAT.ids("region"):
        pack = CAT.region_bible(region)
        expected = pack["magic_item_ids"]
        assert set(expected) == set(pack["catalog_reviews"]["magic_item"])
        rows = CAT.regional_content(region, "magic_item", evidence_year=79)
        assert [r["id"] for r in rows] == expected
        for row in rows:
            assert row["evidence_limit"] and row["definition"]["effect"]
            assert row["definition"] == CAT.lookup("magic_item", row["id"])
            if not row["evidence"]:
                assert row["magic_basis"] == "comparison only"
                withheld += 1
            total += 1
        excluded = sorted(universe.difference(expected))
        for start in range(0, len(excluded), 8):
            assert not CAT.regional_content(region, "magic_item", magic_names=excluded[start:start+8], evidence_year=79)
        with pytest.raises(ValueError, match="79 CE"):
            CAT.regional_content(region, "magic_item", evidence_year=80)
    assert (total, withheld) == (136, 6)
