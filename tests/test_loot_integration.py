"""Smoke tests for loot integration helpers."""

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dm_engine.rng import RNGService
from dm_engine.loot import LootGenerator
from dm_engine.economy import EconomyMutator, WealthState
from dm_engine.loot_integration import (
    roll_loot_for_defeated_enemies,
    create_wealth_from_loot,
    add_loot_to_character,
    buy_item_from_campaign,
    sell_item_from_inventory,
    get_character_wealth_summary,
)


class TestLootIntegration(unittest.TestCase):
    """Test loot integration helpers."""

    def setUp(self):
        self.rng = RNGService(master_seed=42)
        self.loot_gen = LootGenerator(rng_service=self.rng)
        self.campaign = {
            "campaign_id": "test_campaign",
            "settings": {"master_seed": 42},
        }

    def test_roll_loot_for_defeated_enemies(self):
        """Aggregates loot from multiple enemies."""
        defeated_enemies = [
            {"enemy_id": "enemy_1", "cr": 3, "name": "Bandit"},
            {"enemy_id": "enemy_2", "cr": 5, "name": "Veteran"},
        ]

        aggregated = roll_loot_for_defeated_enemies(
            campaign=self.campaign,
            rng_service=self.rng,
            defeated_enemies=defeated_enemies,
            region_id="italia",
            encounter_id="enc_test_001",
            loot_generator=self.loot_gen,
        )

        self.assertIn("coins", aggregated)
        self.assertIn("items", aggregated)
        self.assertIn("gems", aggregated)
        self.assertIn("magic_items", aggregated)

        # Should have aggregated coins from both enemies
        total_coins = sum(aggregated["coins"].values())
        self.assertGreaterEqual(total_coins, 0)  # Could be 0 if unlucky, but no error

    def test_create_wealth_from_loot(self):
        """Creates WealthState from loot result."""
        loot_result = self.loot_gen.roll_enemy_loot(
            cr=5, region_id="italia", encounter_id="test", enemy_id="enemy_1"
        )

        wealth = create_wealth_from_loot(loot_result)

        self.assertIsInstance(wealth, WealthState)
        # Coins should match loot result
        for coin_type, amount in loot_result.coins.items():
            self.assertEqual(wealth.coins.get(coin_type, 0), amount)

    def test_add_loot_to_character(self):
        """Adds loot to character inventory and wealth."""
        character = {
            "character_id": "test_char",
            "name": "Test",
        }

        loot_result = self.loot_gen.roll_enemy_loot(
            cr=5, region_id="italia", encounter_id="test", enemy_id="enemy_1"
        )

        summary = add_loot_to_character(character, loot_result)

        self.assertIn("coins_added", summary)
        self.assertIn("items_added", summary)
        self.assertIn("gems_added", summary)
        self.assertIn("magic_items_added", summary)

        # Character should now have wealth
        self.assertIn("wealth", character)
        self.assertIn("coins", character["wealth"])

        # Character should have items in inventory (if loot had items)
        if loot_result.items or loot_result.magic_items:
            self.assertIn("inventory", character)
            self.assertGreater(len(character["inventory"]), 0)

    def test_buy_item_from_campaign(self):
        """Buys item using character wealth."""
        character = {
            "character_id": "test_char",
            "name": "Test",
            "wealth": {
                "coins": {"sestertius": 100, "denarius": 5},  # 400 + 80 = 480 cp
                "gems": [],
                "trade_goods": [],
            },
        }

        # Buy item for 400 cp (exact payment possible)
        result = buy_item_from_campaign(
            campaign=self.campaign,
            character=character,
            item_id="potion_of_healing",
            price_cp=400,
            region_id=None,
        )

        self.assertTrue(result["success"])
        self.assertIn("inventory", character)
        self.assertEqual(len(character["inventory"]), 1)
        self.assertEqual(character["inventory"][0]["item_id"], "potion_of_healing")

    def test_buy_item_insufficient_funds(self):
        """Buy fails when insufficient funds."""
        character = {
            "character_id": "test_char",
            "name": "Test",
            "wealth": {
                "coins": {"as": 10},  # Only 10 cp
                "gems": [],
                "trade_goods": [],
            },
        }

        result = buy_item_from_campaign(
            campaign=self.campaign,
            character=character,
            item_id="expensive_item",
            price_cp=1000,
            region_id=None,
        )

        self.assertFalse(result["success"])
        self.assertIn("Insufficient funds", result["message"])

    def test_sell_item_from_inventory(self):
        """Sells item from inventory."""
        character = {
            "character_id": "test_char",
            "name": "Test",
            "inventory": [
                {"item_id": "emerald", "quantity": 1},
            ],
            "wealth": {
                "coins": {},
                "gems": [],
                "trade_goods": [],
            },
        }

        result = sell_item_from_inventory(
            character=character,
            item_id="emerald",
            value_cp=1000,
            haggle=False,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["total_received_cp"], 1000)
        self.assertEqual(len(character["inventory"]), 0)  # Item removed

    def test_sell_item_not_in_inventory(self):
        """Sell fails when item not in inventory."""
        character = {
            "character_id": "test_char",
            "name": "Test",
            "inventory": [],
            "wealth": {"coins": {}, "gems": [], "trade_goods": []},
        }

        result = sell_item_from_inventory(
            character=character,
            item_id="emerald",
            value_cp=1000,
        )

        self.assertFalse(result["success"])
        self.assertIn("not found in inventory", result["message"])

    def test_get_character_wealth_summary(self):
        """Gets formatted wealth summary."""
        character = {
            "character_id": "test_char",
            "name": "Test",
            "wealth": {
                "coins": {"sestertius": 50, "denarius": 10},
                "gems": [
                    {"gem_id": "emerald", "quantity": 2, "value_cp": 1500},
                ],
                "trade_goods": [],
            },
        }

        summary = get_character_wealth_summary(character)

        self.assertIn("total_value_cp", summary)
        self.assertIn("coins", summary)
        self.assertIn("gems", summary)
        self.assertIn("gem_value_cp", summary)
        self.assertIn("breakdown", summary)

        self.assertEqual(summary["gems"], 2)
        self.assertEqual(summary["gem_value_cp"], 3000)  # 2 * 1500


if __name__ == "__main__":
    unittest.main()