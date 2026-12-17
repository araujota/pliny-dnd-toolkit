"""Final smoke test — end-to-end loot and economy integration.

Tests the full pipeline: combat encounter → defeated enemies → loot roll →
character wealth → buying/selling → campaign persistence serialization.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dm_engine.rng import RNGService
from dm_engine.loot import LootGenerator
from dm_engine.economy import EconomyMutator, WealthState
from dm_engine.loot_integration import (
    roll_loot_for_defeated_enemies,
    add_loot_to_character,
    buy_item_from_campaign,
    sell_item_from_inventory,
    get_character_wealth_summary,
)


def test_end_to_end_loot_and_economy():
    """Full pipeline: encounter → loot → wealth → buy/sell."""
    print("=== END-TO-END SMOKE TEST ===\n")

    # 1. Setup: RNG, loot generator, campaign, character
    rng = RNGService(master_seed=2026)
    loot_gen = LootGenerator(rng_service=rng)

    campaign = {
        "campaign_id": "test_campaign_001",
        "settings": {"master_seed": 2026, "starting_region": "italia"},
    }

    character = {
        "character_id": "char_test_001",
        "name": "Test Character",
        "inventory": [],
        "wealth": {
            "coins": {"as": 50, "sestertius": 20},  # 50 + 80 = 130 cp starting wealth
            "gems": [],
            "trade_goods": [],
        },
    }

    print(f"Starting character wealth: {character['wealth']['coins']}")
    print(f"Starting inventory: {len(character['inventory'])} items\n")

    # 2. Simulate combat encounter: defeat 3 enemies
    defeated_enemies = [
        {"enemy_id": "bandit_1", "cr": 2, "name": "Bandit"},
        {"enemy_id": "bandit_2", "cr": 2, "name": "Bandit"},
        {"enemy_id": "veteran_1", "cr": 5, "name": "Veteran"},
    ]

    print("Rolling loot for 3 defeated enemies...")
    aggregated_loot = roll_loot_for_defeated_enemies(
        campaign=campaign,
        rng_service=rng,
        defeated_enemies=defeated_enemies,
        region_id="italia",
        encounter_id="enc_test_001",
        loot_generator=loot_gen,
    )

    print(f"  Coins: {aggregated_loot['coins']}")
    print(f"  Items: {len(aggregated_loot['items'])}")
    print(f"  Gems: {len(aggregated_loot['gems'])}")
    print(f"  Magic items: {len(aggregated_loot['magic_items'])}\n")

    # 3. Add loot to character
    print("Adding loot to character...")
    loot_result = LootGenerator.roll_enemy_loot(  # Type hint only
        loot_gen, cr=3, region_id="italia", encounter_id="enc_test_001", enemy_id="aggregated"
    )

    # Actually use the aggregated loot directly
    from dm_engine.loot import LootResult
    aggregated_result = LootResult(
        coins=aggregated_loot["coins"],
        items=aggregated_loot["items"],
        gems=aggregated_loot["gems"],
        magic_items=aggregated_loot["magic_items"],
    )

    summary = add_loot_to_character(character, aggregated_result)
    print(f"  Coins added: {summary['coins_added']}")
    print(f"  Items added: {summary['items_added']}")
    print(f"  Gems added: {summary['gems_added']}")
    print(f"  Magic items added: {summary['magic_items_added']}\n")

    print(f"Character wealth after loot: {character['wealth']['coins']}")
    print(f"Character inventory after loot: {len(character['inventory'])} items\n")

    # 4. Test buying an item
    print("Buying potion of healing (400 cp)...")
    buy_result = buy_item_from_campaign(
        campaign=campaign,
        character=character,
        item_id="potion_of_healing",
        price_cp=400,
        region_id="italia",
    )
    print(f"  Success: {buy_result['success']}")
    print(f"  Message: {buy_result['message']}\n")

    # 5. Test selling an item (if we have one)
    if character["inventory"]:
        first_item = character["inventory"][0]
        print(f"Selling item: {first_item['item_id']}...")
        sell_result = sell_item_from_inventory(
            character=character,
            item_id=first_item["item_id"],
            value_cp=100,  # Arbitrary value
            haggle=False,
        )
        print(f"  Success: {sell_result['success']}")
        print(f"  Message: {sell_result['message']}")
        print(f"  Received: {sell_result['total_received_cp']} cp\n")

    # 6. Get wealth summary
    print("Final wealth summary:")
    wealth_summary = get_character_wealth_summary(character)
    print(wealth_summary["breakdown"])
    print(f"\nTotal value: {wealth_summary['total_value_cp']} cp")
    print(f"Gems: {wealth_summary['gems']} (value: {wealth_summary['gem_value_cp']} cp)")

    # 7. Verify serialization round-trip
    import json
    print("\n=== SERIALIZATION ROUND-TRIP ===")
    character_json = json.dumps(character, indent=2)
    character_restored = json.loads(character_json)

    assert character_restored["wealth"] == character["wealth"], "Wealth serialization failed"
    assert character_restored["inventory"] == character["inventory"], "Inventory serialization failed"
    print("Serialization round-trip: OK")

    print("\n=== END-TO-END SMOKE TEST PASSED ===")


if __name__ == "__main__":
    test_end_to_end_loot_and_economy()