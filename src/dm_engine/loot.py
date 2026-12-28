"""Loot generation engine — randomized treasure from enemies, containers, hoards.

Design decision: Loot is determined by enemy CR (D&D 5e DMG bands), region
(data/world/regions.json resources), and container type. Uses RNGService for
deterministic rolls. Magic item rarity follows D&D 5e distribution.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dm_engine.rng import RNGService


@dataclass
class LootResult:
    """Result of a loot roll."""

    coins: dict[str, int] = field(default_factory=dict)
    items: list[dict[str, Any]] = field(default_factory=list)  # [{item_id, quantity, value_cp}]
    gems: list[dict[str, Any]] = field(default_factory=list)
    magic_items: list[dict[str, Any]] = field(default_factory=list)
    raw_rolls: dict[str, Any] = field(default_factory=dict)  # For replay/debug

    def to_dict(self) -> dict[str, Any]:
        return {
            "coins": self.coins,
            "items": self.items,
            "gems": self.gems,
            "magic_items": self.magic_items,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LootResult":
        return cls(
            coins=data.get("coins", {}),
            items=data.get("items", []),
            gems=data.get("gems", []),
            magic_items=data.get("magic_items", []),
        )


class LootGenerator:
    """Generates randomized loot from defeated enemies, containers, hoards."""

    def __init__(
        self,
        rng_service: RNGService,
        loot_tables_path: str | Path | None = None,
        magic_items_path: str | Path | None = None,
    ):
        """Initialize loot generator.

        Args:
            rng_service: RNGService for deterministic rolls.
            loot_tables_path: Path to loot_tables.json. Defaults to data/world/.
            magic_items_path: Path to magic_items_pliny.json. Defaults to data/rules/.
        """
        self._rng = rng_service

        if loot_tables_path is None:
            loot_tables_path = Path(__file__).parent.parent.parent / "data" / "world" / "loot_tables.json"
        if magic_items_path is None:
            magic_items_path = Path(__file__).parent.parent.parent / "data" / "rules" / "magic_items_pliny.json"

        self._loot_tables = json.loads(Path(loot_tables_path).read_text(encoding="utf-8"))
        from dm_engine.world_catalog import WorldCatalog
        self.world = WorldCatalog(Path(magic_items_path).parent.parent)
        self._magic_items_data = json.loads(Path(magic_items_path).read_text(encoding="utf-8"))
        self._magic_items = self._magic_items_data["items"]
        self._special_ids = set()
        gems = {g for band in self._loot_tables["enemy_loot_by_cr"].values() for g in band["gems"]["table"]}
        for region, theme in self._loot_tables.get("regional_loot_themes", {}).items():
            for bias, legacy in (("mundane_bias","trade_goods"),("magic_bias","magic_item_ids")):
                if bias in theme:
                    if legacy in theme and theme[legacy] != theme[bias]:
                        raise ValueError(f"Conflicting {bias} in {region}")
                    theme[legacy] = theme[bias]
            if "theme_chance" in theme:
                chance = theme["theme_chance"]
                imports = set(theme.get("import_ids", []))
                if (type(chance) not in (int, float) or not 0 <= chance <= 1
                        or not imports or not imports < set(theme["magic_item_ids"])
                        or not theme.get("import_route")):
                    raise ValueError(f"Invalid regional imports in {region}")
            if set(theme.get("gem_bias", [])) - gems:
                raise ValueError(f"Unknown gems in {region}")
            for drop in theme.get("special_drops", []):
                item = drop["item_id"]
                if (item in self._special_ids or item not in theme.get("magic_item_ids", [])
                    or self._magic_items.get(item,{}).get("rarity") not in {"rare","very_rare","legendary"}
                    or type(drop["chance"]) not in (int,float) or not 0 <= drop["chance"] <= 1
                    or type(drop["min_cr"]) is not int or not 0 <= drop["min_cr"] <= 30):
                    raise ValueError(f"Invalid special drop in {region}")
                self._special_ids.add(item)
            unknown = set(theme.get("magic_item_ids", [])) - self._magic_items.keys()
            if unknown:
                raise ValueError(f"Unknown magic item IDs in region {region}: {sorted(unknown)}")

    def _roll_cr_band(self, cr: int) -> str:
        """Determine CR band (0-4, 5-10, 11-16, 17-20)."""
        if cr <= 4:
            return "0-4"
        elif cr <= 10:
            return "5-10"
        elif cr <= 16:
            return "11-16"
        else:
            return "17-20"

    def _roll_coins(self, cr: int, stream: str) -> dict[str, int]:
        """Roll coins for an enemy of given CR."""
        cr_band = self._roll_cr_band(cr)
        coins_data = self._loot_tables["enemy_loot_by_cr"][cr_band]["coins"]
        distribution = coins_data["distribution"]

        coins = {}
        coin_rng = self._rng.get_stream(f"loot_coins_{stream}")

        # as (copper)
        as_min, as_max = distribution.get("as", [0, 0])
        if as_max > 0:
            coins["as"] = coin_rng.randint(as_min, as_max)
        else:
            coins["as"] = 0

        # sestertius
        ses_min, ses_max = distribution.get("sestertius", [0, 0])
        if ses_max > 0:
            coins["sestertius"] = coin_rng.randint(ses_min, ses_max)
        else:
            coins["sestertius"] = 0

        # denarius
        den_min, den_max = distribution.get("denarius", [0, 0])
        if den_max > 0:
            coins["denarius"] = coin_rng.randint(den_min, den_max)
        else:
            coins["denarius"] = 0

        # aureus
        aur_min, aur_max = distribution.get("aureus", [0, 0])
        if aur_max > 0:
            coins["aureus"] = coin_rng.randint(aur_min, aur_max)
        else:
            coins["aureus"] = 0

        return coins

    def _roll_mundane_items(self, cr: int, stream: str, region_id: str | None = None) -> list[dict[str, Any]]:
        """Roll mundane items (weapons, gear, trade goods)."""
        cr_band = self._roll_cr_band(cr)
        items_data = self._loot_tables["enemy_loot_by_cr"][cr_band]["items"]

        chance_mundane = items_data["chance_mundane"]
        mundane_table = (self._get_region_theme(region_id) or {}).get("trade_goods") or items_data["mundane_table"]

        item_rng = self._rng.get_stream(f"loot_items_{stream}")
        roll = item_rng.random()

        if roll < chance_mundane:
            # Roll 1d3 items
            item_count = item_rng.randint(1, 3)
            items = []
            for _ in range(item_count):
                item_id = item_rng.choice(mundane_table)
                items.append({"item_id": item_id, "quantity": 1})
            return items

        return []

    def _roll_magic_item(self, cr: int, region_id: str | None, stream: str, *, strict_region: bool = False) -> list[dict[str, Any]]:
        """Roll magic items based on CR and region bias."""
        cr_band = self._roll_cr_band(cr)
        items_data = self._loot_tables["enemy_loot_by_cr"][cr_band]["items"]

        chance_magic = items_data["chance_magic"]
        rarity_dist = items_data.get("magic_rarity_distribution") or self._loot_tables["default_magic_rarity_distribution"]

        magic_rng = self._rng.get_stream(f"loot_magic_{stream}")
        roll = magic_rng.random()

        if roll >= chance_magic:
            return []

        # Determine rarity
        rarity = self._weighted_choice(magic_rng, rarity_dist)

        rarity, candidates = self._regional_rarity_candidates(rarity, region_id, strict_region, enemy=True)
        if not candidates:
            return []

        # Pick one
        item_id = self._pick_magic(magic_rng, candidates, region_id)
        return [self._magic_entry(item_id)]

    def _magic_entry(self, item_id):
        item_data = self._magic_items[item_id]
        rarity = item_data["rarity"]
        return {
            "item_id": item_id,
            "display_name": item_data["display_name"],
            "rarity": rarity,
            "pliny_ref": item_data.get("pliny_ref", ""),
            "effect": item_data.get("effect", ""),
            "value_cp": item_data["value_cp"],
            "attunement": item_data.get("attunement", False),
            "cursed": item_data.get("cursed", False),
        }

    def _roll_gems(self, cr: int, stream: str, region_id=None) -> list[dict[str, Any]]:
        """Roll gems."""
        cr_band = self._roll_cr_band(cr)
        gems_data = self._loot_tables["enemy_loot_by_cr"][cr_band]["gems"]

        chance_gems = gems_data["chance"]
        gem_table = (self._get_region_theme(region_id) or {}).get("gem_bias") or gems_data["table"]

        gem_rng = self._rng.get_stream(f"loot_gems_{stream}")
        roll = gem_rng.random()

        if roll >= chance_gems:
            return []

        # Roll 1d4 gems
        gem_count = gem_rng.randint(1, 4)
        gems = []
        for _ in range(gem_count):
            gem_id = gem_rng.choice(gem_table)
            # Estimate gem value (common: 500 cp, uncommon: 1500, rare: 5000)
            value_cp = 500 if "small" in gem_id or "agate" in gem_id else 1500 if "emerald" in gem_id or "sapphire" in gem_id else 5000
            gems.append({"gem_id": gem_id, "quantity": 1, "value_cp": value_cp})

        return gems

    def _weighted_choice(self, rng: random.Random, weights: dict[str, float]) -> str:
        """Weighted random choice from {option: weight} dict."""
        options = list(weights.keys())
        weights_list = [weights[k] for k in options]
        choice = rng.choices(options, weights=weights_list, k=1)[0]
        return choice

    def _get_region_theme(self, region_id: str) -> dict[str, Any] | None:
        """Get regional loot theme from loot_tables.json."""
        return self._loot_tables.get("regional_loot_themes", {}).get(region_id)

    def _magic_candidates(self, rarity: str, region_id: str | None, *, strict_region: bool = False) -> list[str]:
        """Prefer authored regional item IDs, preserving the rolled rarity.

        Fall back to the global set if the region has no item of that rarity.
        Legacy custom loot tables without explicit IDs keep keyword matching.
        """
        candidates = [item_id for item_id, data in self._magic_items.items()
                      if data["rarity"] == rarity and not data.get("workshop")]
        theme = self._get_region_theme(region_id) if region_id else None
        if not theme:
            return candidates
        if "magic_item_ids" in theme:
            regional = [item_id for item_id in candidates if item_id in theme["magic_item_ids"]]
        else:
            bias = theme.get("magic_item_bias")
            regional = [item_id for item_id in candidates if bias and self._matches_theme(item_id, bias)]
        return regional if strict_region else regional or candidates

    def _regional_rarity_candidates(self, rarity: str, region_id: str | None,
                                  strict_region: bool, *, enemy=False) -> tuple[str,list[str]]:
        order = ["common","uncommon","rare","very_rare","legendary"]
        if rarity not in order:
            return rarity, []
        theme = self._get_region_theme(region_id) or {}
        imports = set(theme.get("import_ids", []))
        if imports:
            strict_region = True
        pool = order[:order.index(rarity)+1] if strict_region else [rarity]
        for tier in reversed(pool):
            candidates = self._magic_candidates(tier, region_id, strict_region=strict_region)
            if enemy:
                candidates = [item for item in candidates if item not in self._special_ids]
            if imports and not (imports.intersection(candidates) and set(candidates) - imports):
                continue
            if candidates:
                return tier, candidates
        return rarity, []

    def _pick_magic(self, rng, candidates, region_id):
        theme = self._get_region_theme(region_id) or {}
        if "theme_chance" in theme:
            imports = set(theme["import_ids"])
            local = rng.random() < theme["theme_chance"]
            candidates = [item for item in candidates if (item not in imports) == local]
            if not candidates:
                raise ValueError("No eligible item in the selected regional pool")
        return rng.choice(candidates)

    def _matches_theme(self, item_id: str, theme: str) -> bool:
        """Check if item matches regional theme (keyword match on item_id or display_name)."""
        item_data = self._magic_items.get(item_id, {})
        display_name = item_data.get("display_name", "").lower()
        pliny_ref = item_data.get("pliny_ref", "").lower()

        # Theme keywords
        theme_keywords = {
            "roman_religion": ["jupiter", "mars", "roman", "legionary"],
            "druidic": ["druidic", "oak", "mistletoe", "gaulish", "mist"],
            "egyptian": ["nile", "egypt", "anubis", "isis", "lotus"],
            "hellenistic": ["greek", "philosoph", "stoic", "oracle"],
            "celtic": ["celtic", "gaulish", "mist", "stone"],
            "roman_military": ["legionary", "military", "imperial", "mars"],
            "greek_classical": ["greek", "philosoph", "oracle", "atlantean"],
            "germanic": ["germanic", "wolf", "forest", "nature"],
        }

        keywords = theme_keywords.get(theme, [])
        text = (item_id + " " + display_name + " " + pliny_ref).lower()

        return any(kw in text for kw in keywords)

    def roll_enemy_loot(self, cr: float, region_id: str | None, encounter_id: str, enemy_id: str, *, strict_region: bool = False) -> LootResult:
        """Roll loot for defeating an enemy.

        Args:
            cr: Challenge rating of the enemy.
            region_id: Region where the encounter occurred (optional).
            encounter_id: Encounter ID (for RNG stream naming).
            enemy_id: Enemy character ID (for RNG stream naming).

        Returns:
            LootResult with coins, items, gems, magic_items.
        """
        if strict_region and region_id not in self._loot_tables["regional_loot_themes"]:
            raise ValueError("Unknown regional loot table")
        stream = f"{encounter_id}_{enemy_id}"

        coins = self._roll_coins(cr, stream)
        items = self._roll_mundane_items(cr, stream, region_id)
        magic_items = self._roll_magic_item(cr, region_id, stream, strict_region=strict_region)
        gems = self._roll_gems(cr, stream, region_id)
        for drop in (self._get_region_theme(region_id) or {}).get("special_drops", []):
            if cr >= drop["min_cr"]:
                item = drop["item_id"]
                if self._rng.get_stream(f"loot_special_{stream}_{item}").random() < drop["chance"]:
                    magic_items.append(self._magic_entry(item))

        return LootResult(
            coins=coins,
            items=items,
            gems=gems,
            magic_items=magic_items,
            raw_rolls={"cr": cr, "region_id": region_id, "stream": stream},
        )

    def roll_container_loot(
        self,
        container_type: str,
        region_id: str | None,
        encounter_id: str,
        container_id: str,
        *, strict_region: bool = False, planned_rarity: str | None = None,
    ) -> LootResult:
        """Roll loot for searching a container (chest, corpse, ruin, hoard).

        Args:
            container_type: One of: small_chest, large_chest, corpse, ruin_cache, hoard_dragon_lair.
            region_id: Region where the container is (optional).
            encounter_id: Encounter ID (for RNG stream naming).
            container_id: Container ID (for RNG stream naming).

        Returns:
            LootResult with coins, items, gems, magic_items.
        """
        if container_type not in self._loot_tables["container_loot"]:
            raise ValueError(f"Invalid container type: {container_type}")

        if strict_region and region_id not in self._loot_tables["regional_loot_themes"]:
            raise ValueError("Unknown regional loot table")
        if planned_rarity is not None and (planned_rarity not in {"mundane","common","uncommon","rare","very_rare","legendary"} or not strict_region):
            raise ValueError("Planned rarity requires a known strict regional rarity")
        stream = f"{encounter_id}_{container_id}"
        container_data = self._loot_tables["container_loot"][container_type]

        # Coins
        coins_dist = container_data["coins"]["distribution"]
        coins = {}
        coin_rng = self._rng.get_stream(f"loot_coins_{stream}")
        for coin_type, (min_val, max_val) in coins_dist.items():
            coins[coin_type] = coin_rng.randint(min_val, max_val) if max_val > 0 else 0

        # Items
        items = []
        items_data = container_data["items"]
        item_rng = self._rng.get_stream(f"loot_items_{stream}")

        # Parse count expression (e.g., "1d4", "2d4", "3d6")
        count_expr = items_data["count"]
        if "d" in count_expr:
            num_dice, die_sides = count_expr.split("d")
            item_count = sum(item_rng.randint(1, int(die_sides)) for _ in range(int(num_dice)))
        else:
            item_count = int(count_expr)

        # Roll regional trade goods
        region_theme = self._get_region_theme(region_id) if region_id else None
        trade_goods = (region_theme or {}).get("trade_goods") or self._loot_tables["enemy_loot_by_cr"]["0-4"]["items"]["mundane_table"]
        for _ in range(item_count):
            item_id = item_rng.choice(trade_goods)
            items.append({"item_id": item_id, "quantity": 1})

        # Trade goods and local arms use independent streams. No armory on a corpse.
        regional = (strict_region and container_type != "corpse"
                    and (self.world.data_dir/"rules/workshops.json").exists()
                    and region_id in self.world._read("rules/workshops.json"))
        if regional and items:
            arms=self._rng.get_stream(f"cache-arms:{region_id}:{stream}")
            if arms.random()<.30:
                key=f"work_{region_id}_{arms.choice(('knife','guard','ranged'))}"
                items[0]={"item_id":key,"quantity":1}
                weapon=self.world.lookup("item",key)
                if "ammunition" in weapon.get("properties",[]):
                    ammo="sling_stone_unit" if weapon["base_id"]=="sling" else "arrow_bundle_unit"
                    items.append({"item_id":ammo,"quantity":10})
        # Magic item chance
        chance_magic = items_data["chance_magic"]
        magic_rarity_dist = items_data["magic_rarity_distribution"]

        magic_rng = self._rng.get_stream(f"loot_magic_{stream}")
        roll = magic_rng.random()

        magic_items = []
        if (planned_rarity is None and roll < chance_magic) or planned_rarity not in (None, "mundane"):
            if planned_rarity is not None:
                rarity = planned_rarity
                candidates = self._magic_candidates(rarity,region_id,strict_region=True)
                # A local workshop can supply grades missing from the legacy pool.
            else:
                rarity = self._weighted_choice(magic_rng, magic_rarity_dist)
                if regional:
                    candidates = self._magic_candidates(rarity,region_id,strict_region=True)
                else:
                    rarity, candidates = self._regional_rarity_candidates(rarity, region_id, strict_region)

            from dm_engine import rewards
            forge = self._rng.get_stream(f"cache-gear:{region_id}:{stream}")
            if regional and (not candidates or forge.random()<.65):
                magic_items.append(rewards.roll(self.world,forge,region_id,rarity,"cache",stream))
            elif candidates:
                item_id = self._pick_magic(magic_rng, candidates, region_id)
                item_data = self._magic_items[item_id]
                magic_items.append({
                    "item_id": item_id,
                    "display_name": item_data["display_name"],
                    "rarity": rarity,
                    "pliny_ref": item_data.get("pliny_ref", ""),
                    "effect": item_data.get("effect", ""),
                    "value_cp": item_data["value_cp"],
                    "attunement": item_data.get("attunement", False),
                    "cursed": item_data.get("cursed", False),
                })

        for prize in magic_items:
            if prize.get("form") in ("bow","sling"):
                ammo="sling_stone_unit" if prize["form"]=="sling" else "arrow_bundle_unit"
                items.append({"item_id":ammo,"quantity":10})
        # Gems
        gems = []
        gems_data = container_data["gems"]
        chance_gems = gems_data["chance"]
        gem_table = gems_data["table"]

        gem_rng = self._rng.get_stream(f"loot_gems_{stream}")
        roll = gem_rng.random()

        if roll < chance_gems:
            gem_count = gem_rng.randint(1, 6)
            for _ in range(gem_count):
                gem_id = gem_rng.choice(gem_table)
                value_cp = 500 if "small" in gem_id or "agate" in gem_id else 1500 if "emerald" in gem_id or "sapphire" in gem_id else 5000
                gems.append({"gem_id": gem_id, "quantity": 1, "value_cp": value_cp})

        return LootResult(
            coins=coins,
            items=items,
            gems=gems,
            magic_items=magic_items,
            raw_rolls={"container_type": container_type, "region_id": region_id, "stream": stream},
        )

    def roll_hoard_loot(self, cr_band: str, stream: str) -> LootResult:
        """Roll loot for a large hoard (dragon lair, treasure vault).

        Args:
            cr_band: One of: 0-4, 5-10, 11-16, 17-20.
            stream: RNG stream name.

        Returns:
            LootResult with coins, items, gems, magic_items.
        """
        if cr_band not in self._loot_tables["enemy_loot_by_cr"]:
            raise ValueError(f"Invalid CR band: {cr_band}")

        hoard_data = self._loot_tables["enemy_loot_by_cr"][cr_band]

        # Coins (10x normal)
        coins_dist = hoard_data["coins"]["distribution"]
        coins = {}
        coin_rng = self._rng.get_stream(f"loot_coins_hoard_{stream}")
        for coin_type, (min_val, max_val) in coins_dist.items():
            coins[coin_type] = coin_rng.randint(min_val * 10, max_val * 10) if max_val > 0 else 0

        # Items (guaranteed magic, 6d6 + guaranteed legendary chance)
        items = []
        items_data = hoard_data["items"]
        item_rng = self._rng.get_stream(f"loot_items_hoard_{stream}")

        # 6d6 mundane items
        mundane_count = sum(item_rng.randint(1, 6) for _ in range(6))
        for _ in range(mundane_count):
            item_id = item_rng.choice(items_data["mundane_table"])
            items.append({"item_id": item_id, "quantity": 1})

        # Guaranteed magic items (1d4 + legendary 15% chance)
        magic_count = item_rng.randint(1, 4)
        magic_items = []

        magic_rng = self._rng.get_stream(f"loot_magic_hoard_{stream}")
        for _ in range(magic_count):
            # 15% chance legendary, else roll from rarity dist
            legendary_roll = magic_rng.random()
            if legendary_roll < 0.15:
                rarity = "legendary"
            else:
                rarity = self._weighted_choice(magic_rng, items_data["magic_rarity_distribution"])

            candidates = [item_id for item_id, item_data in self._magic_items.items() if item_data["rarity"] == rarity and not item_data.get("workshop")]
            if candidates:
                item_id = magic_rng.choice(candidates)
                item_data = self._magic_items[item_id]
                magic_items.append({
                    "item_id": item_id,
                    "display_name": item_data["display_name"],
                    "rarity": rarity,
                    "pliny_ref": item_data.get("pliny_ref", ""),
                    "effect": item_data.get("effect", ""),
                    "value_cp": item_data["value_cp"],
                    "attunement": item_data.get("attunement", False),
                    "cursed": item_data.get("cursed", False),
                })

        # Gems (guaranteed, 1d12)
        gems = []
        gems_data = hoard_data["gems"]
        gem_rng = self._rng.get_stream(f"loot_gems_hoard_{stream}")

        gem_count = gem_rng.randint(1, 12)
        for _ in range(gem_count):
            gem_id = gem_rng.choice(gems_data["table"])
            value_cp = 5000 if "large" in gem_id else 1500
            gems.append({"gem_id": gem_id, "quantity": 1, "value_cp": value_cp})

        return LootResult(
            coins=coins,
            items=items,
            gems=gems,
            magic_items=magic_items,
            raw_rolls={"cr_band": cr_band, "stream": stream},
        )

    def roll_creature_loot(self, actor, encounter_id: str, *, accessible_remains: bool) -> LootResult:
        """Use the creature's frozen region, rank and authored drop policy.

        This function calculates a reward; campaign adjudication verifies the
        actual defeat and prevents duplicate claims. The generic enemy API
        remains available for legacy unauthored opponents.
        """
        profile = actor.profile
        if profile.get("kind") != "creature":
            raise ValueError("Expected an authored creature actor")
        region_id = actor.region_id
        if region_id not in self._loot_tables["regional_loot_themes"]:
            raise ValueError("Unknown regional loot table")
        if not accessible_remains:
            return LootResult()
        # Respect the explicit treasure tier independently of a creature's CR
        # estimate. Unique remnants don't use generic band treasure at all.
        cr = {"0-4": 2, "5-10": 7, "11-16": 13, "17-20": 18}[profile["loot_tier"]]
        policy = profile["loot"]["policy"]
        if policy == "carried":
            result = self.roll_enemy_loot(cr, region_id, encounter_id, actor.id, strict_region=True)
            # Keep the carried purse, but never bypass species gear lists with a generic artifact.
            from dm_engine.rewards import CARRIED
            if profile.get("creature_id") in CARRIED:
                result.magic_items=[]
                result.items=[x for x in result.items if x["item_id"] not in ("dagger","sling")]
        else:
            # An animal's body is not a chest of generic coins and equipment.
            result = LootResult()
        from dm_engine.rewards import creature_drop
        if profile.get("creature_id") and "xp" in profile and (self.world.data_dir/"rules/named_rewards.json").exists():
            key=f"{encounter_id}:{actor.id}"
            prize=creature_drop(self.world,self._rng.get_stream("prize:"+key),actor,key)
            if prize:
                result.magic_items.append(prize)
                if prize["form"]=="bow":result.items.append({"item_id":"arrow_bundle_unit","quantity":10})
        if policy not in {"sacred", "peaceful"}:
            for drop in profile["loot"]["exclusive_drops"]:
                rng = self._rng.get_stream(f"exclusive:{encounter_id}:{actor.id}:{drop['item_id']}")
                if rng.random() < min(1.0, drop["chance"] * profile.get("drop_chance_multiplier", 1.0)):
                    result.items.append({"item_id": drop["item_id"], "quantity": drop["quantity"]})
        return result
