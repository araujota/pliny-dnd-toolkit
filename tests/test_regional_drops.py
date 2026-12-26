import json
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService


def test_threshold_gem_pools_and_isolated_special_stream(tmp_path):
    tables=LootGenerator(RNGService(1))._loot_tables
    assert tables["default_magic_rarity_distribution"]==dict(common=.5,uncommon=.3,rare=.15,very_rare=.04,legendary=.01)
    dist=tables["enemy_loot_by_cr"]["5-10"]["items"]["magic_rarity_distribution"]
    assert dist==dict(common=.4,uncommon=.3,rare=.25,very_rare=.04,legendary=.01)
    for band in tables["enemy_loot_by_cr"].values():
        band["gems"]["chance"]=1
        band["items"]["chance_magic"]=1
    path=tmp_path/"tables.json"
    seen=set()
    for region,theme in tables["regional_loot_themes"].items():
        for drop in theme["special_drops"]:
            seen.add(region)
            item=drop["item_id"]
            threshold=drop["min_cr"]
            def run(cr, chance, where=region):
                drop["chance"]=chance
                path.write_text(json.dumps(tables))
                return LootGenerator(RNGService(79),path).roll_enemy_loot(cr,where,"site","enemy",strict_region=True)
            below=run(threshold-1,1)
            off=run(threshold,0)
            on=run(threshold,1)
            for result in (below,off,run(threshold,1,"italia")):
                assert item not in [i["item_id"] for i in result.magic_items]
            assert on.magic_items[:-1]==off.magic_items and on.magic_items[-1]["item_id"]==item
            assert on.gems==off.gems and on.coins==off.coins and on.items==off.items
            assert on.gems and all(g["gem_id"] in theme["gem_bias"] for g in on.gems)
    assert len(seen)==7


def test_lugdunensis_theme_boundary_and_saved_container_tiers():
    from unittest.mock import Mock
    from dm_engine.world_catalog import WorldCatalog
    region = "gallia_lugdunensis"
    gen = LootGenerator(RNGService(79))
    theme = gen._get_region_theme(region)
    imports = set(theme["import_ids"])
    assert set(theme["magic_item_ids"]) == {
        row["id"] for row in WorldCatalog().regional_content(region, "magic_item")
    }
    for rarity in ("common", "uncommon", "rare", "very_rare", "legendary"):
        tier, candidates = gen._regional_rarity_candidates(rarity, region, True, enemy=True)
        assert tier == {"rare": "uncommon", "legendary": "very_rare"}.get(rarity, rarity)
        assert not gen._special_ids.intersection(candidates)
        rng = Mock()
        rng.choice.side_effect = lambda pool: pool[0]
        for draw, imported in ((0, False), (0.399999, False), (0.4, True), (0.999, True)):
            rng.random.return_value = draw
            assert (gen._pick_magic(rng, candidates, region) in imports) == imported
    for rarity in ("common", "uncommon", "rare", "very_rare"):
        items = [gen.roll_container_loot("small_chest", region, "altar", str(i),
                 strict_region=True, planned_rarity=rarity).magic_items[0] for i in range(40)]
        assert {i["rarity"] for i in items} == {rarity}
        assert {i["item_id"] in imports for i in items} == {True, False}


def test_reviewed_item_references_do_not_present_invented_quotes():
    items = LootGenerator(RNGService(79))._magic_items
    for key, locator in {
        "mole_ear_amulet": "30.7", "swallow_stone": "30.27",
        "serpent_tooth_pouch": "30.30", "vulture_lung_charm": "30.49",
        "emerald_of_vitality": "37.63", "adamant_wardstone": "37.61",
        "sapphire_of_divine_favor": "37.119", "druidic_mist_veil": "16.95",
        "phoenix_feather_pendant": "10.2", "phoenix_ash_vial": "10.2",
    }.items():
        ref = items[key]["pliny_ref"]
        assert f"NH {locator}" in ref and "game" in ref and ": '" not in ref
    assert items["nile_sapphire_pendant"]["pliny_ref"].startswith("Game invention")
    assert "bones and marrow" in items["phoenix_ash_vial"]["pliny_ref"]


def test_british_treasures_retain_legacy_ids_without_late_attribution():
    from dm_engine.world_catalog import WorldCatalog
    catalog = WorldCatalog()
    regional = {row["id"]: row["definition"] for row in catalog.regional_content("britannia", "magic_item")}
    for key in ("otherworld_apple_branch", "mist_thread_spool"):
        item = regional[key]
        assert item == catalog.lookup("magic_item", key)
        assert "game invention" in item["pliny_ref"].lower()
        assert "Avalon" not in json.dumps(item)
