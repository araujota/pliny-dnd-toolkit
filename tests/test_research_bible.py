"""Integration checks for the source-indexed 79 CE expansion."""
from pathlib import Path
import json
import shutil
import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.context_assembler import get_turn_context
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService
from dm_engine.rules_data import RulesData
from dm_engine.world_catalog import WorldCatalog

ROOT = Path(__file__).resolve().parents[1]
CAT = WorldCatalog()
ALLOC = {"method": "standard_array", "base_scores": {
    "strength": 15, "dexterity": 14, "constitution": 13, "intelligence": 12,
    "wisdom": 10, "charisma": 8,
}}


def test_bible_covers_every_region_and_book():
    assert CAT.ids("bible") == CAT.ids("region")
    assert len(CAT.ids("bible")) == 32
    assert [CAT.lookup("book", key)["book"] for key in CAT.ids("book")] == list(range(1, 38))
    assert sum(len(CAT.lookup("book", key).get("chapter_index", {})) for key in CAT.ids("book")) > 2500
    assert "basilisk" in " ".join(CAT.lookup("book", "nh_08")["chapter_index"].values()).lower()
    assert CAT.search("book", "basilisks")[0]["id"] in {"nh_08", "nh_29"}


@pytest.mark.parametrize("region", CAT.ids("region"))
def test_regional_content_is_resolvable_and_injected(region):
    bible = CAT.region_bible(region)
    assert bible["as_of_year"] == 79
    assert bible["source_refs"]
    for kind in ("creature", "patron", "spell", "magic_item", "item", "location", "faction"):
        rows = CAT.regional_content(region, kind)
        assert rows and all(x["definition"] == CAT.lookup(kind, x["id"]) for x in rows)
    ctx = get_turn_context(region, starting_date="79 CE", budget_tokens=4000)
    assert CAT.lookup("region", region)["description"] not in ctx
    assert bible["historical_baseline"] in ctx
    assert bible["adventure_seeds"] in ctx
    # Regional trade goods actually enter the roll, not just the prose index.
    gen = LootGenerator(RNGService(4))
    chest = gen.roll_container_loot("small_chest", region, "encounter-1", "chest-1")
    assert chest.items
    assert all(entry["item_id"] in bible["trade_good_ids"] for entry in chest.items)
    # Each region's original local authored creature can instantiate a combatant.
    cid = bible["creature_ids"][0]
    npc, spec = CAT.creature_combatant(region, cid, f"npc-{region}", "sample")
    assert npc.hp_current == spec["hp_at_start"] > 0
    action_id = next(iter(CAT.lookup("creature", cid)["actions"]))
    attack = CAT.resolve_creature_attack(region, cid, action_id, target_ac=12,
                                         distance_ft=5, seed=3, action_key="round-1")
    assert attack == CAT.resolve_creature_attack(region, cid, action_id, target_ac=12,
                                                  distance_ft=5, seed=3, action_key="round-1")
    assert attack["raw_damage"] >= 0 and attack["state_mutated"] is False


def test_previous_year_does_not_import_post_70_judaea():
    ctx = get_turn_context("iudaea", starting_date="50 CE")
    assert "Regional Bible (79 CE" not in ctx
    assert CAT.region_bible("iudaea")["historical_baseline"] not in ctx


def test_late_legacy_creature_stays_queryable_but_is_not_default_candidate():
    assert CAT.lookup("creature", "annwn_hound")["default_candidate"] is False
    assert "annwn_hound" not in {c["creature_id"] for c in CAT.region_creatures("britannia")}
    assert "annwn_hound" in {c["creature_id"] for c in CAT.region_creatures("britannia", include_speculative=True)}


def test_spells_and_patron_references_resolve_to_active_rules():
    rules = RulesData(rules_version="2.0.0-pliny")
    for pid in CAT.ids("patron"):
        for spell in CAT.lookup("patron", pid).get("spells", []):
            assert rules.get_spell(spell) is not None
    assert rules.get_spell("lux_solis").effects["damage_dice"] == "2d6"
    assert RulesData().get_spell("lux_solis") is None


def test_attack_rejects_wrong_region_range_and_unknown_action():
    kw = dict(target_ac=12, distance_ft=5, seed=3, action_key="turn1")
    with pytest.raises(ValueError):
        CAT.resolve_creature_attack("italia", "han_cloud_dragon", "cloud_sweep", **kw)
    with pytest.raises(ValueError):
        CAT.resolve_creature_attack("serica_trade", "han_cloud_dragon", "fake", **kw)
    with pytest.raises(ValueError):
        CAT.resolve_creature_attack("serica_trade", "han_cloud_dragon", "cloud_sweep",
                                     **{**kw, "distance_ft": 500})


def test_playable_ancestry_and_cultural_languages_and_patron_persist(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "campaigns" / "templates", tmp_path / "campaigns" / "templates")
    mgr = CampaignModeManager(tmp_path)
    campaign = mgr.create_campaign("Han border", starting_region="serica_trade")
    c = mgr.create_character("Traveler", "rerum_investigator", "cloud_serpent_kin",
                             ability_scores=ALLOC, patron_id="xiwangmu")
    assert c["ability_scores"]["charisma"] == 9
    assert c["patron_id"] == "xiwangmu"
    assert "Fictional bargain:" in mgr.get_turn_context()
    assert "Ancestry (fictional)" in mgr.get_turn_context()
    mgr.exit_mode()
    mgr.enter_mode(campaign["campaign_id"])
    assert mgr.active_character["patron_id"] == "xiwangmu"
    h = mgr.create_character("Merchant", "mercator", "han_trade", ability_scores=ALLOC)
    assert {x["language_id"] for x in h["languages"]} == {"han_chinese", "bactrian"}


def test_all_expansion_creature_attacks_and_critical_dice():
    authored = [(cid, CAT.lookup("creature", cid)) for cid in CAT.ids("creature")]
    authored = [(cid, row) for cid, row in authored if row.get("actions")]
    assert len(authored) == len(CAT.ids("creature")) >= 168
    for cid, row in authored:
        region = next((r for r in row["region_ids"] if r != "all"), "italia")
        for action_id, action in row["actions"].items():
            if action["resolution"] != "single_attack_roll":
                continue  # Save-based signatures are exercised by the director suite.
            result = CAT.resolve_creature_attack(region, cid, action_id, target_ac=12,
                                                 distance_ft=action["range_ft"], seed=79,
                                                 action_key="verification")
            assert result["damage_type"] == action["damage_type"]
            assert result["state_mutated"] is False
    results = [CAT.resolve_creature_attack("aethiopia_kush", "eale", "turning_horn",
                                           target_ac=1000, distance_ft=5, seed=n,
                                           action_key="critical") for n in range(200)]
    crit = next(x for x in results if x["resolution"]["outcome"] == "critical_success")
    assert len(crit["damage_roll"]["individual_rolls"]) == 4
    assert all(x["raw_damage"] == 0 for x in results if x["resolution"]["outcome"] in {"miss", "critical_failure"})


def test_cyrenaican_report_and_later_british_fantasy_stay_separate():
    basilisk=CAT.creature_profile("basiliscus")
    assert basilisk["regions"]==["cyrenaica"]
    assert "NH 8.33" in basilisk["source_refs"]
    assert "game adaptations" in basilisk["description"]
    optional={"mist_spirit_of_britannia","sea_serpent_of_st_goes","annwn_hound"}
    assert optional <= {c["creature_id"] for c in CAT.region_creatures("britannia",include_speculative=True)}
    for cid in optional:
        assert not CAT.creature_profile(cid)["default_hostile_candidate"]
        assert "Pliny" not in CAT.creature_profile(cid)["description"]
    for region,excluded in [("britannia",optional),("africa_byzacium",{"basiliscus"})]:
        assert excluded.isdisjoint(c["creature_id"] for c in CAT.region_creatures(region))
        assert excluded.isdisjoint(CAT.region_bible(region)["creature_ids"])
        for kind in ("location","dungeon_type"):
            for row in CAT.regional_content(region,kind):
                assert excluded.isdisjoint(row["definition"].get("creature_ids",[]))


def test_regional_place_query_uses_existing_locations():
    for region in CAT.ids("region"):
        assert CAT.regional_content(region, "place") == CAT.regional_content(region, "location")
    with pytest.raises(ValueError, match="location"):
        CAT.regional_content("aegyptus", "landmark")


def test_egypt_site_claims_and_catalog_recovery():
    sites = {row["id"]: row["definition"] for row in CAT.regional_content("aegyptus", "location")}
    assert sites["alexandria_serapeum"]["source_refs"] == ["Strabo 17.1.10"]
    jetty = sites["nilometer_reed_jetty"]
    assert jetty["source_refs"] == ["Strabo 17.1.48"]
    assert "invented" in jetty["evidence_status"]
    for guess, expected in [("spells", "spell"), ("classes", "class"), ("race", "people")]:
        with pytest.raises(ValueError) as error:
            CAT.ids(guess)
        assert expected in str(error.value).split("Choose one of ")[1].split(", ")
