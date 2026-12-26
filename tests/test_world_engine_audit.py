"""Regression tests for real world-data consumption and save lifecycle."""
from copy import deepcopy
import json
from pathlib import Path
import shutil

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.economy import EconomyMutator, WealthState
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService
from dm_engine.rules_data import RulesData
from dm_engine.world_catalog import WorldCatalog

ROOT = Path(__file__).resolve().parents[1]
ALLOCATION = {"method": "standard_array", "base_scores": {
    "strength": 15, "dexterity": 14, "constitution": 13,
    "intelligence": 12, "wisdom": 10, "charisma": 8,
}}


@pytest.fixture
def manager(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "campaigns" / "templates", tmp_path / "campaigns" / "templates")
    return CampaignModeManager(tmp_path)


def test_versioned_pliny_rules():
    legacy = RulesData()
    pliny = RulesData(rules_version="2.0.0-pliny")
    assert legacy.get_spell("ignis_orbis") is None
    assert legacy.get_item("gladius") is None
    assert pliny.get_spell("ignis_orbis").effects["damage_dice"] == "8d6"
    assert pliny.get_spell("ignis_orbis").effects["elemental_descriptor"] == "fire"
    assert pliny.get_item("gladius").properties["damage_dice"] == "1d6"
    assert pliny.get_item("longsword") == legacy.get_item("longsword")
    assert pliny.validate_campaign_version("2.0.0-pliny")


def test_manager_version_switch(manager):
    manager.create_campaign("Pliny")
    assert manager.get_rules_data().get_spell("salus_vulnerantis")
    manager.create_campaign("Legacy", rules_version="1.0")
    assert manager.get_rules_data().get_spell("salus_vulnerantis") is None


def test_region_context_and_reload(manager):
    campaign = manager.create_campaign("Travel", starting_region="italia")
    first = manager.create_character("Marcus", "miles", "romani", ability_scores=ALLOCATION)
    second = manager.create_character("Julia", "miles", "romani", ability_scores=ALLOCATION)
    assert first["character_id"] != second["character_id"]
    manager.set_current_region("aegyptus")
    ctx = manager.get_turn_context()
    assert "Aegyptus" in ctx and "Nile flood prediction" in ctx
    assert "Alexandria" in ctx and "flavian_dynasty" in ctx and "79 CE" in ctx
    manager.exit_mode()
    manager.enter_mode(campaign["campaign_id"])
    assert manager.active_character_id == second["character_id"]
    assert manager.active_character["character_name"] == "Julia"
    assert manager.get_turn_context() == ctx
    with pytest.raises(ValueError, match="Unknown region"):
        manager.set_current_region("not-a-region")


def test_campaign_switch_clears_character(manager):
    campaign = manager.create_campaign("First")
    manager.create_character("Marcus", "miles", "romani", ability_scores=ALLOCATION)
    manager.create_campaign("Second")
    assert manager.active_character is None
    manager.enter_mode(campaign["campaign_id"])
    assert manager.active_character["character_name"] == "Marcus"


def test_all_regions_have_candidates_and_global_wolf():
    catalog = WorldCatalog()
    for region in catalog.ids("region"):
        candidates = catalog.region_creatures(region)
        assert "wolf" in {c["creature_id"] for c in candidates}
        assert all(isinstance(c["cr"], float) for c in candidates)
        assert catalog.region_lore(region)["region"]["id"] == region


def test_creature_selection_is_grounded_and_reproducible():
    c = WorldCatalog()
    first = c.suggest_creature("aegyptus", seed=42, encounter_key="nile", max_cr=4)
    assert first == c.suggest_creature("aegyptus", seed=42, encounter_key="nile", max_cr=4)
    assert 0 <= first["cr"] <= 4
    assert "aegyptus" in first["definition"]["region_ids"] or "all" in first["definition"]["region_ids"]
    assert first["definition"] == c.lookup("creature", first["creature_id"])
    first["definition"]["name"] = "Injected"
    assert c.lookup("creature", first["creature_id"])["name"] != "Injected"
    with pytest.raises(ValueError):
        c.suggest_creature("aegyptus", seed=1, encounter_key="none", max_cr=0)


def test_all_mundane_loot_ids_resolve():
    definitions = RulesData(rules_version="2.0.0-pliny")
    tables = json.loads((ROOT / "data/world/loot_tables.json").read_text())
    ids = {i for band in tables["enemy_loot_by_cr"].values() for i in band["items"]["mundane_table"]}
    ids.update(i for region in tables["regional_loot_themes"].values() for i in region["trade_goods"])
    assert all(definitions.get_item(i) is not None for i in ids)


def test_regional_bias_preserves_rarity_and_uses_ids():
    gen = LootGenerator(RNGService(42))
    assert set(gen._magic_candidates("rare", "aegyptus")) == {"eye_of_horus_amulet", "pearl_of_tides"}
    assert "golden_sickle_of_gaul" in gen._magic_candidates("rare", "gallia_lugdunensis")
    assert gen._magic_candidates("legendary", "aegyptus")  # Global fallback
    assert all(gen._magic_items[i]["rarity"] == "rare" for i in gen._magic_candidates("rare", "aegyptus"))
    loot = gen.roll_container_loot("small_chest", "numidia", "enc", "box")
    assert loot.items  # Expanded regions use bespoke trade goods


def test_container_claim_persists_and_cannot_double_collect(manager):
    campaign = manager.create_campaign("Treasure", starting_region="aegyptus", master_seed=42)
    manager.create_character("Marcus", "miles", "romani", ability_scores=ALLOCATION)
    claim = manager.claim_container_loot("nile:chest-1", "small_chest")
    assert not claim["already_claimed"]
    assert claim["loot"]["items"]
    before = deepcopy(manager.active_character)
    assert manager.claim_container_loot("nile:chest-1", "small_chest")["already_claimed"]
    assert manager.active_character == before
    manager.exit_mode()
    manager.enter_mode(campaign["campaign_id"])
    receipt = manager.claim_container_loot("nile:chest-1", "small_chest")
    assert receipt["already_claimed"] and receipt["loot"] == claim["loot"]
    assert manager.active_character == before
    with pytest.raises(ValueError, match="different type"):
        manager.claim_container_loot("nile:chest-1", "large_chest")
    manager.create_character("Julia", "miles", "romani", ability_scores=ALLOCATION)
    assert manager.claim_container_loot("nile:chest-1", "small_chest")["already_claimed"]
    assert not manager.active_character.get("inventory")


def test_container_claim_invalid_type_does_not_mutate(manager):
    manager.create_campaign("Treasure")
    manager.create_character("Marcus", "miles", "romani", ability_scores=ALLOCATION)
    before = deepcopy(manager.active_campaign)
    with pytest.raises(ValueError, match="Invalid container"):
        manager.claim_container_loot("box", "unknown")
    assert manager.active_campaign == before


def test_negative_currency_conversion_rejected():
    wealth = WealthState()
    economy = EconomyMutator(wealth)
    with pytest.raises(ValueError):
        economy.convert_currency("as", -400, "aureus")
    assert wealth.total_value_cp() == 0
    assert economy.convert_currency("as", 3, "as") is False


def test_catalog_creature_enters_real_combat(tmp_path):
    from dm_engine.combat import CombatEngine
    from dm_engine.events import EventStore
    catalog = WorldCatalog()
    npc, spec = catalog.creature_combatant("aegyptus", "sphinx_of_giza", "sphinx-1", "campaign")
    assert npc.hp_current == npc.hp_max == 136
    assert npc.ac == 17 and spec["dex_modifier"] == 1
    assert spec["hp_at_start"] == npc.hp_current
    with pytest.raises(ValueError):
        catalog.creature_combatant("britannia", "sphinx_of_giza", "sphinx-2", "campaign")
    events = EventStore(tmp_path / "events.db")
    try:
        engine = CombatEngine(RNGService(42), events)
        encounter = engine.start_combat("enc", "campaign", [
            {"character_id": "pc-1", "side": "pc", "hp_at_start": 20},
            spec,
        ])
        assert any(c.character_id == npc.id and c.hp_at_start == 136 for c in encounter.combatants)
        assert events.get_events("campaign")[0].event_type == "combat_started"
    finally:
        events.close()


def test_character_context_has_saved_inventory_spells_and_wealth(manager):
    manager.create_campaign("Context")
    manager.create_character("Julia", "pontifex", "romani", ability_scores=ALLOCATION,
                             equipment=["gladius"], spells=["salus_vulnerantis"])
    manager.claim_container_loot("box1", "small_chest")
    context = manager.get_turn_context()
    assert "Active Character" in context
    assert "Julia" in context and "gladius" in context and "salus_vulnerantis" in context
    assert "Known languages" in context and "latin" in context
    assert "Inventory:" in context and "Coins:" in context


def test_all_regions_use_same_narrative_and_mechanical_affinity():
    from dm_engine.context_assembler import elemental_affinity_for_region
    from dm_engine.elemental_affinity import get_region_affinity
    for region in WorldCatalog().ids("region"):
        assert elemental_affinity_for_region(region) == get_region_affinity(region)
    assert get_region_affinity("numidia") == "fire"
    assert get_region_affinity("britannia") == "water"  # Existing mechanical precedence
