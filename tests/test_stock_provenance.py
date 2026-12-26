"""Stock availability is distinct from local manufacture or a price in antiquity."""
import pytest

from dm_engine.world_catalog import WorldCatalog

CAT = WorldCatalog()
SUPPLIES = {"sling", "rope_hempen", "waterskin", "torch", "rations", "dagger"}


@pytest.mark.parametrize("region", sorted(CAT.ids("region")))
def test_all_stock_retains_order_identity_and_limited_provenance(region):
    rows = CAT.regional_content(region, "item")
    assert [row["id"] for row in rows] == CAT.region_bible(region)["trade_good_ids"]
    for row in rows:
        identifier = row["id"]
        assert row["definition"] == CAT.lookup("item", identifier)
        assert row["evidence_limit"].strip()
        if "evidence_ids" in row:
            review = CAT.region_bible(region)["catalog_reviews"]["item"][identifier]
            expected = "provenance caution" if review.get("caution_only") else "reviewed association"
            assert row["stock_basis"] == expected
            for key in row["evidence_ids"]:
                assert CAT.regional_evidence(region, claim_id=key)
                assert not CAT.regional_evidence(region, year=80, claim_id=key)
        elif identifier in SUPPLIES:
            assert row["stock_basis"] == "game supply"
        else:
            assert row["stock_basis"] == "unverified association"


def test_shared_crystal_does_not_inherit_indian_origin():
    def crystal(region):
        return next(r for r in CAT.regional_content(region, "item") if r["id"] == "rock_crystal")
    reviewed = crystal("india_trade")
    other = crystal("serica_trade")
    assert reviewed["definition"] == other["definition"]
    assert reviewed["evidence_ids"] == ["india_trade-crystal"]
    assert other["evidence_ids"] == ["serica_trade-hepu-glass"]
    assert other["stock_basis"] == "provenance caution"
    assert "glass" in other["evidence_limit"]
    assert reviewed["definition"]["value_cp"] == 250
    reviewed["evidence_ids"].clear()
    assert crystal("india_trade")["evidence_ids"] == ["india_trade-crystal"]


@pytest.mark.parametrize("region,ordinary,enchanted,shared", [
    ("aegyptus", "papyrus_roll", "papyrus_witness", "aegyptus-paper"),
    ("germania_magna", "amber_bead", "amber_oath_bead", "germania_magna-amber"),
    ("hispania_tarraconensis", "gold_dust", "asturian_gold_nugget", "hispania_tarraconensis-medulas"),
    ("india_trade", "pepper_pouch", "pearl_of_tides", "india_trade-pearls"),
])
def test_material_anchor_does_not_authenticate_magic(region, ordinary, enchanted, shared):
    stock = next(r for r in CAT.regional_content(region, "item") if r["id"] == ordinary)
    charm = next(r for r in CAT.regional_content(region, "magic_item") if r["id"] == enchanted)
    assert shared in stock["evidence_ids"] and shared in charm["evidence_ids"]
    assert charm["evidence_limit"] != stock["evidence_limit"]
    assert "fiction" in charm["evidence_limit"] or "invent" in charm["evidence_limit"]
    assert charm["definition"] == CAT.lookup("magic_item", enchanted)
    assert "effect" not in stock["definition"]


@pytest.mark.parametrize("region,item,price,claim,locator", [
    ("achaea", "olive_oil", 20, "achaea-prize-oil", "56.171.4"),
    ("achaea", "olive_oil_jar", 80, "achaea-prize-oil", "56.171.4"),
    ("italia", "olive_oil_jar", 80, "italia-licinian-oil", "15, chapter 3"),
    ("aegyptus", "fine_linen", 250, "aegyptus-flax", "19, chapter 2"),
    ("aegyptus", "glass_bead_string", 50, "aegyptus-glassworkers", "16.2.25"),
])
def test_market_comparison_stays_with_the_reviewed_listing(region, item, price, claim, locator):
    record = next(r for r in CAT.regional_content(region, "item") if r["id"] == item)
    assert record["definition"]["value_cp"] == price and record["evidence_ids"] == [claim]
    source, = CAT.regional_evidence(region, claim_id=claim)
    assert source["passage"] == locator
    for other in CAT.ids("region"):
        if other != region:
            assert not CAT.regional_evidence(other, claim_id=claim)
            assert all(claim not in row.get("evidence_ids", [])
                       for row in CAT.regional_content(other, "item"))


@pytest.mark.parametrize("region,item,price,claim,basis", [
    ("britannia", "lead_ingot", 100, "britannia-wookey-lead", "reviewed association"),
    ("britannia", "jet_bead", 80, "britannia-jet-name", "provenance caution"),
    ("hispania_tarraconensis", "lead_ingot", 100, "hispania_tarraconensis-lead-scope", "provenance caution"),
    ("hispania_tarraconensis", "cinnabar_pigment", 220, "hispania_tarraconensis-sisapo", "provenance caution"),
])
def test_metal_sources_do_not_imply_local_mines(region, item, price, claim, basis):
    record = next(r for r in CAT.regional_content(region, "item") if r["id"] == item)
    assert record["definition"]["value_cp"] == price
    assert record["stock_basis"] == basis and claim in record["evidence_ids"]
    source, = CAT.regional_evidence(region, claim_id=claim)
    assert source["uncertainty"] and record["evidence_limit"]
    assert not CAT.regional_evidence(region, year=78, claim_id=claim)
    other = "britannia" if region != "britannia" else "hispania_tarraconensis"
    assert not CAT.regional_evidence(other, claim_id=claim)


@pytest.mark.parametrize("marker", [1, None, "false", [], {}])
def test_invalid_caution_marker_is_rejected(marker):
    from scripts.validate_rules_data import validate_catalog_reviews

    key = "britannia-jet-name"
    pack = {"catalog_reviews": {"item": {"jet_bead": dict(
        evidence_ids=[key], evidence_limit="Geographical limit", caution_only=marker)}}}
    errors = []
    validate_catalog_reviews("britannia", pack, CAT, {key: "britannia"}, errors)
    assert errors == ["Invalid regional review britannia/item/jet_bead"]


def test_claudian_dispute_is_not_attached_to_the_vespasianic_ingot():
    lead = next(r for r in CAT.regional_content("britannia", "item") if r["id"] == "lead_ingot")
    assert lead["evidence_ids"] == ["britannia-wookey-lead", "britannia-mendip-lead"]
    first, second = [CAT.regional_evidence("britannia", claim_id=k)[0] for k in lead["evidence_ids"]]
    assert first["passage"] == "RIB 2404.1" and "plaque" in first["uncertainty"]
    assert second["passage"] == "RIB 2404.4" and "VEB" in second["uncertainty"]
    assert "plaque" in lead["evidence_limit"]


def test_provenance_caution_is_exclusive_to_stock():
    from scripts.validate_rules_data import validate_catalog_reviews

    pack = CAT.region_bible("syria")
    review = pack["catalog_reviews"]["patron"]["atargatis"]
    review["caution_only"] = True
    errors = []
    validate_catalog_reviews("syria", pack, CAT, {k: "syria" for k in review["evidence_ids"]}, errors)
    assert "Invalid regional review syria/patron/atargatis" in errors


@pytest.mark.parametrize("region,item,price,keys,positive", [
    ("magna_graecia", "fish_sauce_jar", 75, ["thurii-brine"], True),
    ("magna_graecia", "purple_dye_lot", 600, ["tarentine-red"], True),
    ("magna_graecia", "coral_bead", 160, ["neapolis-coral"], True),
    ("insularum_graeciae", "wine_amphora", 100, ["island-wines"], True),
    ("insularum_graeciae", "coral_bead", 160, ["coral-geography"], False),
    ("insularum_graeciae", "fish_sauce_jar", 75, ["garum-geography"], False),
    ("india_trade", "myrrh_resin", 180, ["resin-name", "barbaricum-resins"], False),
])
def test_shipping_evidence_stays_with_specific_markets(region, item, price, keys, positive):
    row = next(r for r in CAT.regional_content(region, "item") if r["id"] == item)
    assert row["definition"]["value_cp"] == price
    assert row["stock_basis"] == ("reviewed association" if positive else "provenance caution")
    assert row["evidence_ids"] == [f"{region}-{k}" for k in keys]
    for key in row["evidence_ids"]:
        claim, = CAT.regional_evidence(region, claim_id=key)
        assert claim["region_id"] == region and claim["as_of_year"] == 79
        assert not CAT.regional_evidence(region, claim_id=key, year=80)
        for other in ("magna_graecia", "insularum_graeciae", "india_trade", "syria"):
            if other != region:
                assert not CAT.regional_evidence(other, claim_id=key)


def test_barbaricum_commodity_directions_and_trade_name_remain_distinct():
    port, = CAT.regional_evidence("india_trade", claim_id="india_trade-barbaricum-resins")
    name, = CAT.regional_evidence("india_trade", claim_id="india_trade-resin-name")
    assert port["passage"] == "section 39"
    assert "frankincense among incoming goods" in port["detail"]
    assert "bdellium among exports" in port["detail"]
    assert name["passage"] == "12, chapter 35" and "adulterant" in name["detail"]
    assert "cannot identify" in name["uncertainty"]


@pytest.mark.parametrize("region,item,price,key,positive", [
    ("aethiopia_kush", "sorghum_sack", 40, "butana-sorghum", True),
    ("aethiopia_kush", "glass_bead_string", 50, "meroe-glass", False),
    ("aethiopia_kush", "frankincense_resin", 170, "malao-incense", False),
    ("africa_proconsularis", "grain_sack", 50, "african-wheat", True),
    ("africa_proconsularis", "fish_sauce_jar", 75, "leptis-garum", False),
    ("africa_proconsularis", "glass_bead_string", 50, "punic-bead", True),
    ("africa_byzacium", "olive_oil_jar", 80, "wheat-yield", False),
    ("numidia", "furs", 150, "skin-cloaks", False),
    ("cyrenaica", "olive_oil_jar", 80, "theophrastus-oil", True),
    ("mauretania_tingitana", "olive_oil_jar", 80, "tangier-pits", False),
])
def test_african_merchant_provenance(region, item, price, key, positive):
    row = next(r for r in CAT.regional_content(region, "item") if r["id"] == item)
    claim = f"{region}-{key}"
    assert row["evidence_ids"] == [claim] and row["definition"]["value_cp"] == price
    assert row["stock_basis"] == ("reviewed association" if positive else "provenance caution")
    source, = CAT.regional_evidence(region, claim_id=claim)
    assert source["region_id"] == region and source["uncertainty"] and row["evidence_limit"]
    assert not CAT.regional_evidence(region, year=78, claim_id=claim)
    assert not CAT.regional_evidence(region, year=80, claim_id=claim)
    for other in CAT.ids("region"):
        if other != region:
            assert not CAT.regional_evidence(other, claim_id=claim)


def test_focused_stock_is_local_exact_and_independent():
    def stock(query, region="africa_byzacium"):
        return CAT.regional_content(region, "item", item_query=query, evidence_year=79)

    result, = stock("oil jar")
    assert result["id"] == "olive_oil_jar" and result["definition"]["value_cp"] == 80
    assert result["stock_basis"] == "provenance caution"
    assert [r["id"] for r in result["evidence"]] == ["africa_byzacium-wheat-yield"]
    assert stock("OLIVE_OIL_JAR") == [result]
    assert stock("oil", "achaea")[0]["evidence"][0]["id"] == "achaea-prize-oil"
    assert [r["id"] for r in stock("olive_oil", "achaea")] == ["olive_oil"]
    assert not stock("oil", "numidia") and not stock("oils") and not stock("oil rope")
    assert stock("rope")[0]["evidence"] == []
    result["evidence"][0]["detail"] = "changed"
    assert stock("oil")[0]["evidence"][0]["detail"] != "changed"
    assert "evidence" not in CAT.regional_content("africa_byzacium", "item", item_query="oil")[0]


@pytest.mark.parametrize("kwargs", [
    {"item_query": ""}, {"item_query": "..."}, {"item_query": []}, {"item_query": "x" * 129},
    {"evidence_year": True}, {"evidence_year": 79.0}, {"evidence_year": 80}, {"evidence_year": 78},
])
def test_reject_ambiguous_or_undated_stock_queries(kwargs):
    with pytest.raises(ValueError):
        CAT.regional_content("africa_byzacium", "item", **kwargs)
    with pytest.raises(ValueError):
        CAT.regional_content("africa_byzacium", "creature", **kwargs)


def test_singular_fur_search_only_filters_local_rows():
    rows = CAT.regional_content("numidia", "item", item_query="fur", evidence_year=79)
    assert [r["id"] for r in rows] == ["furs"]
    assert rows[0]["evidence"][0]["id"] == "numidia-skin-cloaks"
    assert not CAT.regional_content("numidia", "item", item_query="fu")
    assert not CAT.regional_content("aegyptus", "item", item_query="fur")
    with pytest.raises(KeyError):
        CAT.lookup("item", "fur")


@pytest.mark.parametrize("region,key,passage,term", [
    ("armenia_minor", "armoured-horses", "11.14.9", "six thousand"),
    ("parthia_core", "winter", "16.1.16", "winter residence"),
    ("sarmatia", "hide-armour", "7.3.17", "oxhide"),
])
def test_tack_uses_local_limits_only(region, key, passage, term):
    row, = CAT.regional_content(region, "item", item_query="leather tack", evidence_year=79)
    assert row["id"] == "horse_tack" and row["definition"]["value_cp"] == 170
    assert row["stock_basis"] == "provenance caution"
    source, = row["evidence"]
    assert source["id"] == f"{region}-{key}" and source["passage"] == passage
    assert term in source["detail"] and source["author"] == "Strabo"
    assert not CAT.regional_evidence("aegyptus", year=79, claim_id=source["id"])
    assert not CAT.regional_evidence(region, year=78, claim_id=source["id"])


@pytest.mark.parametrize("region,older,newer", [
    ("italia", "wine", "campanian-wines"),
    ("gallia_narbonensis", "vineyards", "gallic-wines"),
])
def test_two_local_wine_accounts(region, older, newer):
    wine, = CAT.regional_content(region, "item", item_query="wine", evidence_year=79)
    assert wine["definition"]["value_cp"] == 100
    first, second = wine["evidence"]
    assert first["id"] == f"{region}-{newer}" and first["passage"] == "14, chapter 8"
    assert second["id"] == f"{region}-{older}" and second["author"] == "Strabo"
    assert ("smoke" in first["detail"]) == (region == "gallia_narbonensis")


def test_italian_marble_has_two_forms_and_one_account():
    rows = CAT.regional_content("italia", "item", item_query="marble", evidence_year=79)
    assert {r["id"]: r["definition"]["value_cp"] for r in rows} == {"marble_small": 100, "marble_offcut": 80}
    for row in rows:
        source, = row["evidence"]
        assert source["passage"] == "36, chapter 7" and "Nepos" in source["detail"]
        assert "Carystus or Luna" in source["detail"]
        assert not CAT.regional_evidence("gallia_narbonensis", year=79, claim_id=source["id"])


@pytest.mark.parametrize("region,item,price,keys,positive", [
    ("britannia", "wool_cloth", 90, ["welsh-clothing"], True),
    ("galatia", "wool_cloth", 90, ["wool-comparison"], False),
    ("gallia_aquitania", "wool_cloth", 90, ["gallic-cloaks"], False),
    ("germania_inferior", "wool_cloth", 90, ["rhine-flax"], False),
    ("gallia_belgica", "salt_cake", 12, ["brine-wood"], False),
    ("gallia_lugdunensis", "honey_jar", 30, ["comb-quality"], False),
    ("hispania_lusitania", "iron_ingot", 100, ["turdetanian-metals"], False),
    ("germania_magna", "iron_ingot", 100, ["engsbachtal-furnace"], True),
    ("germania_magna", "honey_jar", 30, ["great-comb"], True),
    ("germania_magna", "furs", 150, ["hide-cloaks"], True),
    ("italia", "wax_tablets", 30, ["pompeian-tablet"], True),
    ("italia", "grain_sack", 50, ["campanian-wheat"], True),
    ("italia", "bronze_votive_blank", 75, ["campanian-bronze"], True),
    ("serica_trade", "glass_bead_string", 50, ["hepu-glass"], True),
    ("serica_trade", "rock_crystal", 250, ["hepu-glass"], False),
    ("bithynia", "timber_bundle", 120, ["ship-timber"], False),
    ("cappadocia", "salt_cake", 12, ["salt-cubes"], True),
    ("mesopotamia_rome", "reed_mat", 25, ["reed-boats"], False),
    ("iudaea", "olive_oil_jar", 80, ["olive-warning"], True),
    ("syria", "incense", 50, ["gaza-route"], False),
    ("syria", "frankincense_resin", 170, ["gaza-route"], False),
    ("syria", "myrrh_resin", 180, ["myrrh-trees"], False),
    ("asia_minor", "incense", 50, ["artemis", "rebuilding"], False),
    ("asia_minor", "fine_linen", 250, ["dark-wool"], False),
    ("asia_minor", "purple_dye_lot", 600, ["tyrian-purple"], False),
    ("asia_minor", "bronze_votive_blank", 75, ["didyma-bronze"], False),
])
def test_local_market_evidence_is_scoped(region, item, price, keys, positive):
    row, = CAT.regional_content(region, "item", item_query=item, evidence_year=79)
    assert row["id"] == item and row["definition"]["value_cp"] == price
    assert row["stock_basis"] == ("reviewed association" if positive else "provenance caution")
    assert [e["id"] for e in row["evidence"]] == [f"{region}-{key}" for key in keys]
    for source in row["evidence"]:
        assert source["region_id"] == region and source["as_of_year"] == 79
        assert not CAT.regional_evidence(region, year=78, claim_id=source["id"])
        other = "asia_minor" if region == "syria" else "syria"
        assert not CAT.regional_evidence(other, year=79, claim_id=source["id"])


def test_current_special_goods_all_have_explicit_review():
    for region in CAT.ids("region"):
        for row in CAT.regional_content(region, "item", evidence_year=79):
            if row["id"] not in SUPPLIES:
                assert row["evidence"], (region, row["id"])


def test_missing_review_still_falls_back_without_borrowing_evidence(monkeypatch):
    catalog = WorldCatalog()
    pack = catalog.region_bible("serica_trade")
    del pack["catalog_reviews"]["item"]["rock_crystal"]
    monkeypatch.setattr(catalog, "region_bible", lambda region: pack)
    row, = catalog.regional_content("serica_trade", "item", item_query="rock_crystal", evidence_year=79)
    assert row["stock_basis"] == "unverified association"
    assert row["evidence"] == [] and "evidence_ids" not in row
    assert "no local origin" in row["evidence_limit"]
