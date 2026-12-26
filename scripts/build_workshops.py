"""Compile reviewed regional motifs into fictional equipment and reusable encounter powers."""

import json
from pathlib import Path
import sys

DATA = Path(__file__).resolve().parents[1] / "data"
RULES = DATA / "rules"


def read(name):
    return json.loads((RULES / name).read_text())


def write(name, data):
    path = RULES / name
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if path.exists() and b"\r\n" in path.read_bytes():
        raw = raw.replace("\n", "\r\n")
    if "--write" in sys.argv:
        path.write_bytes(raw.encode())
    elif data != read(name):
        raise SystemExit(f"Stale {name}. Run build_workshops.py --write")


# tier, name, slot, level, charges, save, condition, dice
POWERS = [
    ("uncommon", "Pin", "brooch", 1, 2, "wisdom", "frightened", "1d4"),
    ("uncommon", "Bracer", "wrist", 3, 2, "dexterity", "prone", "1d6"),
    ("rare", "Staff", "hand", 5, 3, "strength", "restrained", "2d6"),
    ("rare", "Mantle", "shoulders", 7, 3, "constitution", "blinded", "2d6"),
    ("very_rare", "Diadem", "head", 11, 3, "wisdom", "stunned", "3d6"),
    ("legendary", "Blade", "hand", 17, 4, "dexterity", "prone", "5d8"),
    ("legendary", "Aegis", "hand", 17, 4, "constitution", "blinded", "4d8"),
]


def build():
    rules = read("pliny_items.json")
    magic = read("magic_items_pliny.json")
    npc = read("npc_generation.json")
    claims = {
        c["id"]: c
        for c in json.loads((DATA / "world/regional_evidence.json").read_text())[
            "claims"
        ]
    }
    for table in [rules[k] for k in ("weapons", "equipment", "trade_goods")] + [
        magic["items"]
    ]:
        for k in list(table):
            if table[k].get("workshop"):
                del table[k]
    for name, display, condition, damage in [
        ("veil", "Ink of the Hidden Moon", "restrained", "cold"),
        ("flash", "Amber Afterimage", "blinded", "lightning"),
        ("aegis", "White Salt Aegis", None, "force"),
    ]:
        key = "preparation_" + name
        action = dict(
            name=display,
            source="preparation",
            resolution="saving_throw" if condition else "temporary_hp",
            damage_dice="2d4" if condition else "2d6",
            damage_type=damage,
            range_ft=20 if condition else 5,
            target_count=1,
            save_dc=13,
            save_ability="constitution" if name == "flash" else "dexterity",
            condition_on_failure=condition,
            condition_rounds=1,
            duration_rounds=10,
            half_on_save=False,
        )
        rules["equipment"][key] = dict(
            display_name=display,
            category="preparation",
            value_cp=100,
            weight=0.2,
            craft_only=True,
            action=action,
            flavor=display + " is a fictional, single-use workshop preparation.",
        )
    shops = {}

    for line in (RULES / "workshops.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        (
            region,
            refs,
            motif,
            main,
            knife,
            missile,
            coat,
            shield,
            tools,
            goods,
            names,
            element,
        ) = line.split("|")
        assert region not in shops
        ids = [region + "-" + r for r in refs.split()]
        for i in ids:
            c = claims[i]
            assert (
                c["region_id"] == region
                and c["as_of_year"] == 79
                and "comparison" not in c["classification"]
            )
        stock = {}
        pool = shops[region] = dict(
            motif=motif,
            evidence_ids=ids,
            stock=stock,
            relics=[],
            craft_reference="Pliny NH 7.195–196, 200–201, reported inventions and craft families",
            craft_url="https://www.attalus.org/pliny/hn7c.html",
        )
        prefix = "work_" + region + "_"

        def add(role, name, category, cost, weight, qty=2, **extra):
            key = prefix + role
            section = (
                "weapons"
                if "damage_dice" in extra
                else "trade_goods"
                if category == "trade_good"
                else "equipment"
            )
            rules[section][key] = dict(
                display_name=name,
                category=category,
                value_cp=cost,
                weight=weight,
                workshop=region,
                flavor=f"{name} from the {motif} workshop. A fictional design for this setting.",
                **extra,
            )
            stock[key] = qty
            return key

        sword = main.endswith("sword")
        weapon = add(
            "guard",
            main,
            "martial_melee",
            450,
            3,
            base_id="longsword" if sword else "spear",
            damage_dice="1d8",
            damage_type="slashing" if sword else "piercing",
            properties=["versatile"],
        )
        blade = add(
            "knife",
            knife,
            "simple_melee",
            80,
            1,
            base_id="dagger",
            damage_dice="1d4",
            damage_type="slashing",
            properties=["light", "finesse"],
        )
        bow = missile.endswith("bow")
        ranged = add(
            "ranged",
            missile,
            "simple_ranged",
            250 if bow else 30,
            2 if bow else 1,
            base_id="shortbow" if bow else "sling",
            range="80/320" if bow else "30/120",
            properties=["ammunition", "two-handed"] if bow else ["ammunition"],
            damage_dice="1d6" if bow else "1d4",
            damage_type="piercing" if bow else "bludgeoning",
        )
        armor = [
            add(
                "coat",
                coat,
                "light_armor",
                350,
                7,
                base_id="leather_armor",
                ac_bonus=11,
            )
        ]
        if region in {
            "armenia_minor",
            "parthia_core",
            "sarmatia",
            "italia",
            "syria",
            "asia_minor",
            "serica_trade",
            "germania_magna",
            "aegyptus",
            "britannia",
            "galatia",
            "achaea",
            "numidia",
            "india_trade",
        }:
            armor.append(
                add(
                    "reinforced",
                    "Reinforced " + coat.lower(),
                    "medium_armor",
                    2200,
                    26,
                    1,
                    base_id="scale_mail",
                    ac_bonus=14,
                )
            )
        guard = add(
            "shield", shield + " shield", "armor", 380, 5, base_id="shield", ac_bonus=2
        )
        for i, name in enumerate(tools.split(",")):
            add(
                f"tool{i}",
                name,
                "adventuring_gear",
                45 + 20 * i,
                1 + i,
                craft_role=["fabrication", "reagent", "finishing"][i],
            )
        for i, name in enumerate(goods.split(",")):
            add(f"goods{i}", name, "trade_good", 30 + 15 * i, 1 + i, 6, grade=i)
        reg = npc["regions"][region]
        if "imports" not in reg:
            reg["imports"] = {k: reg[k] for k in ("weapons", "armor", "shield")}
        reg.update(weapons=[weapon, blade, ranged], armor=armor, shield=guard)
        for i, (rarity, form, slot, level, charges, save, condition, dice) in enumerate(
            POWERS
        ):
            uid = prefix + form.lower()
            skill = [
                "perception",
                "athletics",
                "survival",
                "stealth",
                "insight",
                "intimidation",
                "investigation",
            ][i]
            title = form + " of the " + motif if i < 5 else names.split(",")[i - 5]
            effect = f"Spend one charge within 30 feet. A failed {save.title()} save deals {dice} {element} damage and leaves the target {condition} for one round."
            magic["items"][uid] = dict(
                display_name=title,
                rarity=rarity,
                workshop=region,
                slot=slot,
                form=form,
                unique=i >= 5,
                minimum_level=level,
                charges=charges,
                attunement=True,
                value_cp=500 * (i + 1) ** 2,
                effect=effect
                + f" While worn and charged, add 1 to {skill.title()} checks.",
                skill=skill,
                effect_status="charged_action",
                pliny_ref=" / ".join(claims[k]["passage"] for k in ids),
                source_refs=[claims[k]["url"] for k in ids],
                description=f"{title} carries the {motif} mark. Its enchantment is fictional.",
                power=dict(
                    name=title,
                    resolution="saving_throw",
                    source="relic",
                    save_ability=save,
                    save_dc=11 + i,
                    range_ft=30,
                    target_count=1,
                    damage_type=element,
                    damage_dice=dice,
                    half_on_save=False,
                    condition_on_failure=condition,
                    condition_rounds=1,
                    requires_equipped=uid,
                ),
            )
            pool["relics"].append(uid)
    assert shops.keys() == npc["regions"].keys()
    for name, data in [
        ("workshops.json", shops),
        ("npc_generation.json", npc),
        ("pliny_items.json", rules),
        ("magic_items_pliny.json", magic),
    ]:
        write(name, data)


if __name__ == "__main__":
    build()
