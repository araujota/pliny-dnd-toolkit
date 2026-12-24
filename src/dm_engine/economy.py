"""Economy system — Roman currency tracking, buying/selling, gem valuation.

Design decision: Roman monetary system (as, sestertius, denarius, aureus).
1 aureus = 25 denarii, 1 denarius = 4 sesterces, 1 sesterces = 4 asses.
All conversions are lossless (no fractional coins).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


# Roman currency conversion rates (smallest to largest)
COIN_RATES = {
    "as": 1,  # base unit
    "sestertius": 4,  # 1 sestertius = 4 asses
    "denarius": 16,  # 1 denarius = 4 sestertius = 16 asses
    "aureus": 400,  # 1 aureus = 25 denarii = 100 sestertius = 400 asses
}

COIN_ORDER = ["as", "sestertius", "denarius", "aureus"]  # smallest to largest


@dataclass
class WealthState:
    """Tracks a character's wealth: coins, gems, trade goods."""

    coins: dict[str, int] = field(default_factory=lambda: {"as": 0, "sestertius": 0, "denarius": 0, "aureus": 0})
    gems: list[dict[str, Any]] = field(default_factory=list)  # [{gem_id, quantity, value_cp}]
    trade_goods: list[dict[str, Any]] = field(default_factory=list)  # [{item_id, quantity, value_cp}]

    def to_dict(self) -> dict[str, Any]:
        return {
            "coins": self.coins,
            "gems": self.gems,
            "trade_goods": self.trade_goods,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "WealthState":
        # Merge partial coin dicts with defaults so add_coins/spend_coins never KeyError
        default_coins = {"as": 0, "sestertius": 0, "denarius": 0, "aureus": 0}
        coins = dict(default_coins)
        coins.update(data.get("coins", {}))
        return cls(
            coins=coins,
            gems=data.get("gems", []),
            trade_goods=data.get("trade_goods", []),
        )

    def total_value_cp(self) -> int:
        """Total value in copper pieces (as = 1 cp, sestertius = 4 cp, denarius = 16 cp, aureus = 400 cp)."""
        total = 0
        for coin_type, count in self.coins.items():
            total += count * COIN_RATES[coin_type]
        for gem in self.gems:
            total += gem["value_cp"] * gem["quantity"]
        for good in self.trade_goods:
            total += good["value_cp"] * good["quantity"]
        return total


class EconomyMutator:
    """Manages wealth mutations: add, spend, convert, buy, sell."""

    def __init__(self, wealth: WealthState | None = None):
        """Initialize economy mutator.

        Args:
            wealth: Initial WealthState. If None, creates empty wealth.
        """
        self._wealth = wealth or WealthState()

    @property
    def wealth(self) -> WealthState:
        """Get current wealth state."""
        return self._wealth

    def add_coins(self, coins: dict[str, int]) -> None:
        """Add coins to wealth.

        Args:
            coins: Dict of {coin_type: amount} to add.
        """
        for coin_type, amount in coins.items():
            if coin_type not in COIN_RATES:
                raise ValueError(f"Invalid coin type: {coin_type}")
            if type(amount)is not int or amount < 0:
                raise ValueError(f"Coin amount must be a nonnegative integer: {amount}")
        for coin_type, amount in coins.items():
            self._wealth.coins[coin_type] += amount

    def spend_coins(self, coins: dict[str, int]) -> bool:
        """Spend coins from wealth.

        Args:
            coins: Dict of {coin_type: amount} to spend.

        Returns:
            True if successful, False if insufficient funds.
        """
        # Check if we have enough
        for coin_type, amount in coins.items():
            if coin_type not in COIN_RATES:
                raise ValueError(f"Invalid coin type: {coin_type}")
            if type(amount)is not int or amount < 0:
                raise ValueError(f"Coin amount must be a nonnegative integer: {amount}")
            if self._wealth.coins.get(coin_type, 0) < amount:
                return False

        # Deduct
        for coin_type, amount in coins.items():
            self._wealth.coins[coin_type] -= amount

        return True

    def convert_currency(self, from_coin: str, amount: int, to_coin: str) -> bool:
        """Convert coins to smaller/larger denomination.

        Args:
            from_coin: Coin type to convert from.
            amount: Amount to convert.
            to_coin: Coin type to convert to.

        Returns:
            True if successful, False if insufficient funds or invalid conversion.
        """
        if from_coin not in COIN_RATES or to_coin not in COIN_RATES:
            raise ValueError(f"Invalid coin type: {from_coin} or {to_coin}")

        if type(amount) is not int or amount < 0:
            raise ValueError("Amount must be a nonnegative integer")
        if self._wealth.coins.get(from_coin, 0) < amount:
            return False
        if from_coin == to_coin:
            return True  # No conversion needed

        # Convert to smallest unit (as)
        amount_in_as = amount * COIN_RATES[from_coin]

        # Check if we have enough
        if self._wealth.coins.get(from_coin, 0) < amount:
            return False

        # Convert to target denomination
        if COIN_RATES[to_coin] > COIN_RATES[from_coin]:
            # Converting to smaller coin: may have remainder
            if amount_in_as % COIN_RATES[to_coin] != 0:
                return False  # Cannot convert without remainder (lossless)

            converted_amount = amount_in_as // COIN_RATES[to_coin]
            self._wealth.coins[from_coin] -= amount
            self._wealth.coins[to_coin] = self._wealth.coins.get(to_coin, 0) + converted_amount
            return True

        else:
            # Converting to larger coin: exact division only
            if amount_in_as % COIN_RATES[to_coin] != 0:
                return False  # Cannot convert without remainder (lossless)

            converted_amount = amount_in_as // COIN_RATES[to_coin]
            self._wealth.coins[from_coin] -= amount
            self._wealth.coins[to_coin] = self._wealth.coins.get(to_coin, 0) + converted_amount
            return True

    def add_gem(self, gem_id: str, quantity: int, value_cp: int) -> None:
        """Add gems to wealth.

        Args:
            gem_id: Gem identifier.
            quantity: Quantity to add.
            value_cp: Value per gem in copper pieces.
        """
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive: {quantity}")

        # Check if gem already exists
        for gem in self._wealth.gems:
            if gem["gem_id"] == gem_id:
                gem["quantity"] += quantity
                return

        # Add new gem
        self._wealth.gems.append({"gem_id": gem_id, "quantity": quantity, "value_cp": value_cp})

    def remove_gem(self, gem_id: str, quantity: int) -> bool:
        """Remove gems from wealth.

        Args:
            gem_id: Gem identifier.
            quantity: Quantity to remove.

        Returns:
            True if successful, False if insufficient gems.
        """
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive: {quantity}")

        for gem in self._wealth.gems:
            if gem["gem_id"] == gem_id:
                if gem["quantity"] < quantity:
                    return False
                gem["quantity"] -= quantity
                if gem["quantity"] == 0:
                    self._wealth.gems.remove(gem)
                return True

        return False

    def add_trade_good(self, item_id: str, quantity: int, value_cp: int) -> None:
        """Add trade goods to wealth.

        Args:
            item_id: Item identifier.
            quantity: Quantity to add.
            value_cp: Value per item in copper pieces.
        """
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive: {quantity}")

        # Check if item already exists
        for good in self._wealth.trade_goods:
            if good["item_id"] == item_id:
                good["quantity"] += quantity
                return

        # Add new item
        self._wealth.trade_goods.append({"item_id": item_id, "quantity": quantity, "value_cp": value_cp})

    def remove_trade_good(self, item_id: str, quantity: int) -> bool:
        """Remove trade goods from wealth.

        Args:
            item_id: Item identifier.
            quantity: Quantity to remove.

        Returns:
            True if successful, False if insufficient goods.
        """
        if quantity <= 0:
            raise ValueError(f"Quantity must be positive: {quantity}")

        for good in self._wealth.trade_goods:
            if good["item_id"] == item_id:
                if good["quantity"] < quantity:
                    return False
                good["quantity"] -= quantity
                if good["quantity"] == 0:
                    self._wealth.trade_goods.remove(good)
                return True

        return False

    def buy_item(self, item_id: str, price_cp: int, region_id: str | None = None) -> bool:
        """Buy an item using wealth. Pays with available coins, largest first;
        requires an exact payment (no change given).

        Args:
            item_id: Item to buy.
            price_cp: Price in copper pieces.
            region_id: Region where buying (for price modifiers).

        Returns:
            True if successful, False if insufficient funds.
        """
        # Apply regional price modifier
        if region_id:
            price_cp = self._apply_price_modifier(price_cp, region_id)

        if price_cp < 0:
            raise ValueError(f"Price cannot be negative: {price_cp}")

        # Greedy payment: largest coins first, using what's available.
        # as = 1 cp, so any remainder in cp is payable if 'as' coins are held.
        coins_to_spend: dict[str, int] = {}
        remaining = price_cp

        for coin_type in reversed(COIN_ORDER):  # largest to smallest
            available = self._wealth.coins.get(coin_type, 0)
            if available <= 0:
                continue
            rate = COIN_RATES[coin_type]
            count = min(available, remaining // rate)
            if count > 0:
                coins_to_spend[coin_type] = count
                remaining -= count * rate

        if remaining != 0:
            return False  # Cannot pay exactly with available coins

        # Deduct (all coins were validated as available above)
        for coin_type, count in coins_to_spend.items():
            self._wealth.coins[coin_type] -= count

        return True

    def sell_item(self, item_id: str, value_cp: int, region_id: str | None = None, haggle: bool = True) -> int:
        """Sell an item, receiving coins.

        Args:
            item_id: Item to sell.
            value_cp: Base value in copper pieces.
            region_id: Region where selling (for price modifiers).
            haggle: If True, sale price is 50% of value_cp.

        Returns:
            Amount received in copper pieces.
        """
        if type(value_cp) is not int or value_cp < 0:
            raise ValueError("Value must be a nonnegative integer")
        # Apply regional price modifier
        if region_id:
            value_cp = self._apply_price_modifier(value_cp, region_id)

        # Apply haggle (50% of value)
        if haggle:
            value_cp = value_cp // 2

        # Convert to coins (greedy algorithm)
        coins_received = {}
        remaining = value_cp

        for coin_type in reversed(COIN_ORDER):  # largest to smallest
            rate = COIN_RATES[coin_type]
            if remaining >= rate:
                count = remaining // rate
                coins_received[coin_type] = count
                remaining -= count * rate

        # Add coins
        self.add_coins(coins_received)

        return value_cp

    def _apply_price_modifier(self, price_cp: int, region_id: str) -> int:
        """Apply regional price modifier to a price."""
        # Load loot tables to get price modifiers
        loot_tables_path = Path(__file__).parent.parent.parent / "data" / "world" / "loot_tables.json"
        loot_tables = json.loads(loot_tables_path.read_text(encoding="utf-8"))

        regional_themes = loot_tables.get("regional_loot_themes", {})
        region_theme = regional_themes.get(region_id)

        if region_theme:
            modifier = region_theme.get("price_modifier", 1.0)
            return int(price_cp * modifier)

        return price_cp

    def get_wealth_summary(self) -> str:
        """Get a human-readable summary of wealth."""
        lines = ["Wealth Summary:"]

        # Coins
        lines.append("  Coins:")
        for coin_type in COIN_ORDER:
            count = self._wealth.coins.get(coin_type, 0)
            if count > 0:
                lines.append(f"    {count} {coin_type}")

        # Gems
        if self._wealth.gems:
            lines.append("  Gems:")
            for gem in self._wealth.gems:
                lines.append(f"    {gem['quantity']}x {gem['gem_id']} (value: {gem['value_cp']} cp each)")

        # Trade goods
        if self._wealth.trade_goods:
            lines.append("  Trade Goods:")
            for good in self._wealth.trade_goods:
                lines.append(f"    {good['quantity']}x {good['item_id']} (value: {good['value_cp']} cp each)")

        lines.append(f"  Total Value: {self._wealth.total_value_cp()} cp")

        return "\n".join(lines)