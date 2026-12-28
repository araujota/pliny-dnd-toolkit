"""Deterministic replay of production cache rolls, plus full-rank policy coverage."""

# ruff: noqa: E402
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dm_engine import rewards as gear
from dm_engine.actor_effects import DAMAGE_TYPES
from dm_engine.creature_combat import RIDERS
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService, damage_terms
from dm_engine.world_danger import individual_tier


def fingerprint(r):
    p = r["power"]
    # Omit item identity, region, material, names, price, rarity, damage size and DC.
    base = gear.ARMS.get(r["form"])
    return (
        base[1:] if base else r["slot"],
        r["trait"],
        p["damage_type"],
        p["prize_impact"],
        p["save_ability"],
    )


def audit():
    gen = LootGenerator(RNGService(79))
    w = gen.world
    errors = []

    def require(truth, reason):
        if not truth:
            errors.append(reason)

    static = w._read("rules/named_rewards.json")
    shapes = set()
    static_shapes = set()
    high = set()
    tiers = Counter()
    for cid in w.ids("creature"):
        c = w.lookup("creature", cid)
        profile = c["encounter_profile"]
        if profile["loot"]["policy"] == "carried":
            require(cid in gear.CARRIED, f"missing carried table {cid}")
        for v in profile["variants"].values():
            tier = individual_tier(cid, v["xp"])
            if tier >= 6:
                high.add(cid)
                tiers[tier] += 1
                require(
                    profile["loot"]["policy"] not in {"animal", "sacred"},
                    f"restricted trophy {cid}",
                )
    require(
        high == set(static), f"missing or orphan trophy {sorted(high ^ static.keys())}"
    )
    for cid in sorted(high & static.keys()):
        c = w.lookup("creature", cid)
        grade = (
            "legendary"
            if c["encounter_profile"]["combat_traits"].get("part")
            else "very_rare"
        )
        item = gear.create(w, c["region_ids"][0], grade, cid, "0" * 24, "audit")
        r = w.lookup("magic_item", item["item_id"])
        require(
            r["source_refs"]
            and r["power"]["damage_type"] in DAMAGE_TYPES
            and r["power"]["prize_impact"] in RIDERS | {"summon"},
            f"invalid trophy {cid}",
        )
        static_shapes.add(fingerprint(r))
    require(len(static_shapes) == len(high), "duplicate trophy behavior")
    forms = Counter()
    impacts = Counter()
    damage = Counter()
    traits = Counter()
    grades = Counter()
    regions = sorted(w._read("rules/workshops.json"))
    require(set(regions) == set(w.ids("region")), "missing regional workshop")
    for region in regions:
        local = set()
        for index, grade in enumerate(gear.GRADES):
            eligible = 0
            for n in range(64):
                loot = gen.roll_container_loot(
                    "large_chest",
                    region,
                    f"gate:{region}:{grade}",
                    str(n),
                    strict_region=True,
                    planned_rarity=grade,
                )
                require(len(loot.magic_items) == 1, "wrong count " + region)
                for i in loot.magic_items:
                    require(i["rarity"] == grade, "wrong grade " + region)
                    if not gear.generated(i["item_id"]):
                        continue
                    eligible += 1
                    gear.validate(w, i)
                    r = w.lookup("magic_item", i["item_id"])
                    p = r["power"]
                    require(
                        i["origin"] == region and i["source_refs"] and i["instance_id"],
                        "bad origin " + region,
                    )
                    forms[r["form"]] += 1
                    grades[grade] += 1
                    impacts[p["prize_impact"]] += 1
                    damage[p["damage_type"]] += 1
                    traits[r["trait"]] += 1
                    local.add(fingerprint(r))
                    shapes.add(fingerprint(r))
                    count, sides, bonus = damage_terms(p["damage_dice"])
                    mean = count * (sides + 1) / 2 + bonus
                    require(
                        0 < mean <= (4, 8, 12, 16, 20)[index]
                        and p["save_dc"] <= 17
                        and 0 < r["charges"] <= 4,
                        "unbounded power " + grade,
                    )
            require(eligible >= 20, f"too few generated items {region} {grade}")
        require(len(local) >= 100, f"low diversity {region}")
    require(
        set(forms) == set(gear.ARMS) | set(gear.SLOTS) and len(forms) >= 26,
        "missing form",
    )
    require(set(damage) == DAMAGE_TYPES, "damage gaps")
    require(set(gear.TRAITS) <= traits.keys(), "unreachable traits")
    require(
        len(impacts) >= 15 and set(impacts) <= RIDERS | {"summon"}, "impact diversity"
    )
    require(len(shapes) >= 1200, "low mechanical diversity")
    for label, c in (("impact", impacts), ("form", forms)):
        require(
            max(c.values(), default=0) <= sum(c.values()) * 0.18,
            "overconcentrated " + label,
        )
    return dict(
        errors=errors,
        regions=len(regions),
        rolls=len(regions) * len(gear.GRADES) * 64,
        generated=sum(forms.values()),
        forms=forms,
        grades=grades,
        impacts=impacts,
        damage=damage,
        profiles=len(shapes),
        static_profiles=len(static_shapes),
        qualifying_variants=tiers,
    )


if __name__ == "__main__":
    result = audit()
    print(json.dumps(result, indent=2, sort_keys=True))
    sys.exit(bool(result["errors"]))
