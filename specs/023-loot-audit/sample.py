"""Run from repo root with PYTHONPATH=tests:. uv run python specs/023-loot-audit/sample.py"""

from collections import Counter
import json
from test_regional_combat import DATA, FACTORY as f, EncounterDirector, new_campaign
from dm_engine.custody import strip_named
from dm_engine.loot_integration import add_loot_to_character
from dm_engine.workshops import issue, power
from dm_engine.treasure_magic import description

world = f.world
gear = {k: world.lookup("item", k) for k in world.ids("item")}
weapons = {
    k: v for k, v in gear.items() if v["category"].endswith(("_melee", "_ranged"))
}
magic = {k: world.lookup("magic_item", k) for k in world.ids("magic_item")}
relics = {k: v for k, v in magic.items() if v.get("workshop")}
creatures = json.loads((DATA / "world/natural_history.json").read_text())["creatures"]
tables = json.loads((DATA / "world/loot_tables.json").read_text())[
    "regional_loot_themes"
]
print(
    "weapon IDs, bases, dice/type",
    len(weapons),
    len({v.get("base_id", k) for k, v in weapons.items()}),
    len({(v["damage_dice"], v["damage_type"]) for v in weapons.values()}),
)
print("bases", Counter(v.get("base_id", k) for k, v in weapons.items()))
print("weapon and magic overlap", weapons.keys() & magic.keys())
print(
    "trade weapons",
    sorted({i for r in tables.values() for i in r["trade_goods"]} & weapons.keys()),
)
print(
    "exclusive weapons",
    {
        x["item_id"]
        for c in creatures.values()
        for x in c["encounter_profile"]["loot"]["exclusive_drops"]
    }
    & weapons.keys(),
)
print(
    "policies",
    Counter(c["encounter_profile"]["loot"]["policy"] for c in creatures.values()),
)
for form in ("all", "Blade", "Staff"):
    pool = [r for r in relics.values() if form == "all" or r["form"] == form]

    def shape(r, temper):
        a = power(r, dict(temper=temper))
        return (
            r["charges"] + int(temper == "reserve"),
            json.dumps(
                {
                    k: v
                    for k, v in a.items()
                    if k not in ("name", "requires_equipped", "temper")
                },
                sort_keys=True,
            ),
        )

    print(
        form,
        len(pool),
        Counter(r["power"]["damage_type"] for r in pool),
        len({shape(r, "") for r in pool}),
        len(
            {
                shape(r, t)
                for r in pool
                for t in ("echo", "reserve", "precision", "reach")
            }
        ),
    )
seen = set()
pools = Counter()
counts = {}


def count(label, loot):
    c = counts.setdefault(label, Counter())
    c["rolls"] += 1
    for item in loot.items + loot.magic_items:
        uid = item["item_id"]
        if uid in weapons:
            c["weapons"] += 1
        if uid in magic:
            c[magic[uid]["rarity"]] += 1
        if uid in relics:
            c["relics"] += 1
        if description(uid):
            c["treasure combat"] += 1


named = Counter()
cache_ids = set()
relic_forms = Counter()
for region, table in sorted(tables.items()):
    d = EncounterDirector(new_campaign(region, 20, 79), DATA)
    dg = d.dungeon()
    for tier in ("common", "uncommon", "rare", "very_rare", "legendary"):
        ids = d.loot._magic_candidates(tier, region, strict_region=True)
        if ids:
            pools[tier] += 1
        if ids and tier == "legendary":
            print(region, "legendary pool", ids)
        seen.update(ids)
    for pressure in range(1, 8):
        for role in ("normal", "boss", "legendary room"):
            for n in range(20):
                key = f"{role}-{pressure}-{n}"
                box = dg._cache(
                    key, "2", pressure, role == "boss", role == "legendary room"
                )
                loot = d.loot.roll_container_loot(
                    box["type"],
                    region,
                    "dungeon-v2:" + key,
                    box["id"],
                    strict_region=True,
                    planned_rarity=box["rarity"],
                )
                count(role, loot)
                cache_ids.update(
                    i["item_id"] for i in loot.items if i["item_id"] in weapons
                )
    for lvl in range(1, 21):
        key = f"leader{lvl}"
        a = d.actor(d.named(key, level=lvl)["id"])
        issue(d, a)
        uid = a.profile["relic_id"]
        relic_forms[relics[uid]["form"]] += 1
        assert a.actions[uid]["resolution"] == "saving_throw"
        loot = strip_named(d, a)
        dest = {"inventory": []}
        add_loot_to_character(dest, loot)
        assert all(i in dest["inventory"] for i in loot.items)
        count("named bosses", loot)
        named.update(i["item_id"] for i in loot.items if i["item_id"] in weapons)
for cid, c in creatures.items():
    reg = c["region_ids"][0]
    if reg == "all":
        reg = "italia"
    for rank in ("lesser", "typical", "greater"):
        actor = f.creature("audit", reg, cid, cid, rank=rank, allow_nonhostile=True)
        for n in range(20):
            count(
                "creatures",
                d.loot.roll_creature_loot(
                    actor, f"{rank}-{n}", accessible_remains=True
                ),
            )
print(
    "regions with each tier",
    pools,
    "cache catalog",
    len(seen),
    "automated combat",
    sum(bool(description(i)) for i in seen),
)
print("cache weapons", sorted(cache_ids), "boss relics", relic_forms)
print(
    "named base IDs",
    len(named),
    len({weapons[k].get("base_id", k) for k in named}),
    named.most_common(8),
)
for label, stats in counts.items():
    print(label, stats)
