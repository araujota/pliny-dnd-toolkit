"""Loot and economy integration helpers — wire loot/economy systems into campaign.

These helpers bridge the standalone LootGenerator/EconomyMutator classes into the
campaign mode manager's workflow: post-combat loot, character wealth tracking,
buying/selling items, etc.

Design decision: helpers are stateless functions that take campaign dict and
character dict as arguments, mutating them in place. They do NOT save automatically;
the caller is responsible for persisting the campaign after mutation.
"""

from __future__ import annotations

from typing import Any
from copy import deepcopy

from dm_engine.loot import LootGenerator, LootResult
from dm_engine.economy import EconomyMutator, WealthState
from dm_engine.rng import RNGService


def roll_loot_for_defeated_enemies(
    campaign: dict[str, Any],
    rng_service: RNGService,
    defeated_enemies: list[dict[str, Any]],
    region_id: str | None,
    encounter_id: str,
    loot_generator: LootGenerator | None = None,
) -> dict[str, Any]:
    """Roll loot for all defeated enemies and return aggregated results.

    Args:
        campaign: Campaign dict (for settings, e.g., master_seed).
        rng_service: RNGService for deterministic rolls.
        defeated_enemies: List of {enemy_id, cr, name} dicts.
        region_id: Region where the encounter occurred (optional).
        encounter_id: Encounter ID (for RNG stream naming).
        loot_generator: Optional pre-initialized LootGenerator. If None, one is created.

    Returns:
        Aggregated loot dict: {coins: {coin_type: total}, items: [...], gems: [...], magic_items: [...]}
    """
    if loot_generator is None:
        loot_generator = LootGenerator(rng_service=rng_service)

    aggregated = {
        "coins": {},
        "items": [],
        "gems": [],
        "magic_items": [],
    }

    for enemy in defeated_enemies:
        enemy_id = enemy["enemy_id"]
        cr = enemy.get("cr", 0)
        if enemy.get("actor_state"):
            from dm_engine.state import CharacterState
            actor = CharacterState.from_dict(enemy["actor_state"])
            if actor.id != enemy_id or actor.region_id != region_id or actor.hp_current != 0:
                raise ValueError("Defeated creature state does not match this encounter")
            loot_result = loot_generator.roll_creature_loot(actor, encounter_id, accessible_remains=enemy.get("accessible_remains", False))
        else:
            loot_result = loot_generator.roll_enemy_loot(cr=cr, region_id=region_id, encounter_id=encounter_id, enemy_id=enemy_id, strict_region=region_id is not None)

        # Aggregate coins
        for coin_type, amount in loot_result.coins.items():
            aggregated["coins"][coin_type] = aggregated["coins"].get(coin_type, 0) + amount

        # Aggregate items
        aggregated["items"].extend(loot_result.items)

        # Aggregate gems
        aggregated["gems"].extend(loot_result.gems)

        # Aggregate magic items
        aggregated["magic_items"].extend(loot_result.magic_items)

    return aggregated


def create_wealth_from_loot(loot_result: LootResult | dict[str, Any]) -> WealthState:
    """Create a WealthState from a LootResult or loot dict.

    Args:
        loot_result: LootResult or dict with coins, items, gems, magic_items.

    Returns:
        WealthState initialized with coins and gems.
    """
    if isinstance(loot_result, dict):
        loot_result = LootResult.from_dict(loot_result)

    wealth = WealthState(coins=loot_result.coins)

    # Add gems (via EconomyMutator which has add_gem)
    if loot_result.gems:
        economy = EconomyMutator(wealth=wealth)
        for gem in loot_result.gems:
            economy.add_gem(gem["gem_id"], gem["quantity"], gem["value_cp"])

    return wealth


def add_loot_to_character(
    character: dict[str, Any],
    loot_result: LootResult | dict[str, Any],
    economy_mutator: EconomyMutator | None = None,
) -> dict[str, Any]:
    """Add loot to a character's inventory and wealth.

    Args:
        character: Character dict (will be mutated).
        loot_result: LootResult or loot dict to add.
        economy_mutator: Optional EconomyMutator. If None, one is created from character's wealth.

    Returns:
        Summary dict: {coins_added: {...}, items_added: count, gems_added: count, magic_items_added: count}
    """
    if isinstance(loot_result, dict):
        loot_result = LootResult.from_dict(loot_result)

    # Ensure character has wealth field (initialize if absent)
    if "wealth" not in character:
        character["wealth"] = {"coins": {}, "gems": [], "trade_goods": []}

    # Ensure economy mutator
    if economy_mutator is None:
        wealth_state = WealthState.from_dict(character["wealth"])
        economy_mutator = EconomyMutator(wealth=wealth_state)

    summary = {
        "coins_added": {},
        "items_added": 0,
        "gems_added": 0,
        "magic_items_added": 0,
    }

    # Add coins to wealth (actual API: add_coins takes dict)
    if loot_result.coins:
        economy_mutator.add_coins(loot_result.coins)
        summary["coins_added"] = loot_result.coins

    # Add items to inventory
    if "inventory" not in character:
        character["inventory"] = []

    for item in loot_result.items:
        character["inventory"].append({**deepcopy(item),"quantity":item.get("quantity",1)})
        summary["items_added"] += 1

    # Add gems to wealth (actual API: EconomyMutator has add_gem method)
    for gem in loot_result.gems:
        economy_mutator.add_gem(gem["gem_id"], gem["quantity"], gem["value_cp"])
        summary["gems_added"] += gem["quantity"]

    # Add magic items to inventory (with metadata)
    for magic_item in loot_result.magic_items:
        if magic_item.get("instance_id"):
            character["inventory"].append(deepcopy(magic_item))
            summary["magic_items_added"] += 1
            continue
        character["inventory"].append({
            "item_id": magic_item["item_id"],
            "quantity": 1,
            "is_magic": True,
            "rarity": magic_item["rarity"],
            "pliny_ref": magic_item.get("pliny_ref", ""),
            "effect": magic_item.get("effect", ""),
            "attunement": magic_item.get("attunement", False),
            "cursed": magic_item.get("cursed", False),
            "value_cp": magic_item["value_cp"],
        })
        summary["magic_items_added"] += 1

    # Sync wealth back to character
    character["wealth"] = economy_mutator.wealth.to_dict()

    return summary


def buy_item_from_campaign(
    campaign: dict[str, Any],
    character: dict[str, Any],
    item_id: str,
    price_cp: int,
    region_id: str | None = None,
    *, seller_coins=None, allow_change=False, data=None,
) -> dict[str, Any]:
    """Buy an item for a character using their wealth.

    Args:
        campaign: Campaign dict.
        character: Character dict (will be mutated if purchase succeeds).
        item_id: Item to buy.
        price_cp: Price in copper pieces.
        region_id: Region where buying (for price modifiers).

    Returns:
        Result dict: {success: bool, message: str, coins_remaining: {...}}
    """
    from dm_engine.payments import price,exchange
    quote=price(price_cp,region_id,data=data,item_id=item_id)
    if allow_change and seller_coins is None:
        raise ValueError("Change requires a counterparty purse")
    wallet=WealthState.from_dict(character.get("wealth",{}))
    try:
        settlement=exchange(wallet.coins,{} if seller_coins is None else seller_coins,
                            quote["adjusted_price_cp"],allow_change=allow_change)
    except ValueError as err:
        return {**quote,"success":False,"message":str(err),"coins_remaining":wallet.coins}
    character.setdefault("inventory",[]).append({"item_id":item_id,"quantity":1})
    character["wealth"]=wallet.to_dict()
    rounding="minimum 1 cp" if quote["rounding"]=="minimum_one_cp" else "rounded down"
    msg=(f"Bought {item_id} for {settlement['amount_cp']} cp "
         f"(base {price_cp} × {quote['region_factor']}, {rounding}). "
         f"Paid {settlement['debits']}, change {settlement['change']}, balance {settlement['balance_cp']} cp.")
    return {**quote,**settlement,"success":True,"message":msg}


def sell_item_from_inventory(
    character: dict[str, Any],
    item_id: str,
    value_cp: int,
    haggle: bool = True,
) -> dict[str, Any]:
    """Sell an item from a character's inventory.

    Args:
        character: Character dict (will be mutated).
        item_id: Item to sell.
        value_cp: Base value in copper pieces.
        haggle: Whether to haggle (50% of value).

    Returns:
        Result dict: {success: bool, message: str, coins_received: {...}, total_received_cp: int}
    """
    if type(value_cp)is not int or value_cp<0:raise ValueError("Value must be a nonnegative integer")
    # Ensure character has inventory and wealth
    if "inventory" not in character:
        character["inventory"] = []
    if "wealth" not in character:
        character["wealth"] = {"coins": {}, "gems": [], "trade_goods": []}

    # Find and remove item from inventory
    item_found = False
    for i, inv_item in enumerate(character["inventory"]):
        if inv_item["item_id"] == item_id:
            if inv_item.get("quantity",1)<=0:continue
            if inv_item.get("quantity",1)>1:inv_item["quantity"]-=1
            else:character["inventory"].pop(i)
            item_found = True
            break

    if not item_found:
        return {
            "success": False,
            "message": f"Item '{item_id}' not found in inventory.",
            "coins_received": {},
            "total_received_cp": 0,
        }

    # Sell item (actual API: sell_item returns int, modifies wealth in place)
    wealth_state = WealthState.from_dict(character["wealth"])
    # Snapshot the denominations before the mutator credits the sale.
    before_coins = dict(wealth_state.coins)
    economy_mutator = EconomyMutator(wealth=wealth_state)

    total_cp = economy_mutator.sell_item(item_id=item_id, value_cp=value_cp, haggle=haggle)

    # Sync wealth back
    character["wealth"] = economy_mutator.wealth.to_dict()

    coins_received = {coin: amount - before_coins.get(coin, 0)
                      for coin, amount in economy_mutator.wealth.coins.items()
                      if amount > before_coins.get(coin, 0)}
    return {
        "success": True,
        "message": f"Sold {item_id} for {total_cp} cp.",
        "coins_received": coins_received,
        "total_received_cp": total_cp,
    }


def get_character_wealth_summary(character: dict[str, Any]) -> dict[str, Any]:
    """Get a formatted wealth summary for a character.

    Args:
        character: Character dict.

    Returns:
        Summary dict: {total_value_cp: int, coins: {...}, gems: count, gem_value_cp: int, breakdown: str}
    """
    if "wealth" not in character:
        return {
            "total_value_cp": 0,
            "coins": {},
            "gems": 0,
            "gem_value_cp": 0,
            "breakdown": "No wealth tracked.",
        }

    wealth_state = WealthState.from_dict(character["wealth"])

    total_value = wealth_state.total_value_cp()
    coins = character["wealth"]["coins"]
    gems = character["wealth"]["gems"]
    total_gem_quantity = sum(gem["quantity"] for gem in gems)
    gem_value = sum(gem["value_cp"] * gem["quantity"] for gem in gems)

    # Generate human-readable breakdown
    economy = EconomyMutator(wealth=wealth_state)
    breakdown = economy.get_wealth_summary()

    return {
        "total_value_cp": total_value,
        "coins": coins,
        "gems": total_gem_quantity,
        "gem_value_cp": gem_value,
        "breakdown": breakdown,
    }