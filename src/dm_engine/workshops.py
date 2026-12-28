"""Regional stalls, crafted objects and the single inventory copy of a boss relic."""

from copy import deepcopy
from dm_engine.actor_factory import stable_id
from dm_engine import rewards
from dm_engine.campaign_repository import same_json
from dm_engine.rng import RNGService

STAGES = ("nigredo", "albedo", "citrinitas", "rubedo")
MINERALS = {
    "iron",
    "silver",
    "copper",
    "gold",
    "lead",
    "tin",
    "salt",
    "marble",
    "amber",
    "jet",
    "crystal",
}


def shop(world, region):
    return world._read("rules/workshops.json")[region]


def local_kit(factory, region, cls, sub=None):
    if cls not in factory.generation["classes"]:
        cls = next(
            (
                k
                for k in factory.generation["classes"]
                if factory.world.lookup("class", k).get("base_id") == cls
            ),
            None,
        )
    if not cls:
        raise ValueError("Unknown kit class")
    reg = factory.generation["regions"][region]
    cfg = factory.build_config(cls, sub)
    style = cfg["weapon_style"]
    main, blade, ranged = reg["weapons"]
    gear = {
        "martial": [main],
        "simple": [blade],
        "finesse": [blade],
        "ranged": [ranged],
        "unarmed": [],
    }[style]
    if cfg["armor_training"] != "none":
        gear.append(reg["armor"][0])
    if cfg["shield_training"] and style != "ranged":
        gear.append(reg["shield"])
    return gear


def mineral(world, region):
    return any(
        s.lower().split(" (")[0] in MINERALS
        for s in world.lookup("region", region)["resources"]
    )


def market(m, character_id=None, region_id=None):
    from dm_engine.payments import price

    world = m.get_world_catalog()
    region = region_id or m._region()
    world.lookup("region", region)
    gs = m.active_campaign["game_state"]
    entry = shop(world, region)
    stock = []
    for key, total in entry["stock"].items():
        item = world.lookup("item", key)
        stock.append(
            dict(
                id=key,
                name=item["display_name"],
                category=item["category"],
                left=total - gs.get("workshop_sales", {}).get(key, 0),
                price_cp=price(
                    item["value_cp"], region, data=world.data_dir, item_id=key
                )["adjusted_price_cp"],
            )
        )
    result = dict(
        region=region,
        stock=stock,
        craft_reference=entry["craft_reference"],
        craft_url=entry["craft_url"],
        motif=entry["motif"],
        evidence_ids=entry["evidence_ids"],
        limit="Fictional workshop. The sources support motifs and setting, not local manufacture or magical powers.",
        mineral_bonus=mineral(world, region),
        relics=entry["relics"],
    )
    if character_id:
        actor = m._factory().player(
            m.active_campaign_id, m._pc_record(character_id), m._region()
        )
        result["craft"] = recipes(world, region, actor)
        result["relic_options"] = [
            dict(
                item_id=i["item_id"],
                instance_id=i["instance_id"],
                charges=i["charges"],
                maximum=i["maximum_charges"],
                attuned=i.get("attuned", False),
                equipped=i["item_id"] in actor.equipment,
                temper=i["temper"],
                **(
                    {
                        k: i[k]
                        for k in (
                            "display_name",
                            "form",
                            "slot",
                            "effect",
                            "rarity",
                            "source_refs",
                        )
                    }
                    if rewards.generated(i["item_id"])
                    else {}
                ),
            )
            for i in actor.inventory
            if i.get("is_magic") and i.get("maximum_charges")
        ]
        result["project"] = deepcopy(gs.get("workshop_projects", {}).get(character_id))
    result["source_notes"] = [
        dict(
            id=c["id"],
            source=c["author"],
            passage=c["passage"],
            url=c["url"],
            detail=c["detail"],
            limit=c["uncertainty"],
        )
        for c in world.regional_evidence(region, year=79)
        if c["id"] in entry["evidence_ids"]
    ]
    result["resale"] = [
        dict(
            instance_id=k,
            item_id=v["item_id"],
            charges=v["charges"],
            price_cp=price(
                v["value_cp"], region, data=world.data_dir, item_id=v["item_id"]
            )["adjusted_price_cp"],
        )
        for k, v in gs.get("resale", {}).get(region, {}).items()
    ]
    return result


def reserve(m, key, definition, price_cp):
    if definition.get("craft_only"):
        raise ValueError("Make a workshop preparation first")
    if not definition.get("workshop"):
        return
    if m.active_campaign["game_state"].get("journey"):
        raise ValueError("Finish travel before workshop use")
    if definition.get("power"):
        raise ValueError("Relics require an earned instance")
    region = m._region()
    if definition["workshop"] != region or price_cp not in (
        None,
        definition["value_cp"],
    ):
        raise ValueError("Use local stock and its listed price")
    sales = m.active_campaign["game_state"].setdefault("workshop_sales", {})
    if sales.get(key, 0) >= shop(m.get_world_catalog(), region)["stock"][key]:
        raise ValueError("Workshop sold out")
    sales[key] = sales.get(key, 0) + 1


def issue(d, actor):
    """Issue one regional power before initiative. Keep charges on the actual object."""
    if actor.profile.get("relic_id") or actor.profile.get("kind") != "named":
        return
    region = actor.region_id
    registry = d.gs.setdefault("issued_relics", {})
    ids = shop(d.world, region)["relics"]
    rng = RNGService(d.seed).get_stream(f"relic:{region}:{actor.id}")
    choices = []
    for uid in ids:
        rule = d.world.lookup("magic_item", uid)
        if actor.level >= rule["minimum_level"] and (
            not rule["unique"] or uid not in registry
        ):
            choices.append(uid)
    if not choices:
        return
    # Prefer a still-unclaimed legendary over repeatable forms at level 17+.
    unclaimed = [key for key in choices if d.world.lookup("magic_item", key)["unique"]]
    uid = rng.choice(unclaimed or choices[-2:])
    rule = d.world.lookup("magic_item", uid)
    instance = stable_id("relic", d.cid, actor.id, uid)
    if rule["unique"]:
        registry[uid] = instance
    if rule["slot"] == "hand":
        for key in actor.equipment.copy():
            if rewards.generated(key):
                continue
            gear = d.world.lookup("item", key)
            if gear.get("base_id") == "shield":
                actor.ac -= gear["ac_bonus"]
                actor.equipment.remove(key)
            elif "two-handed" in gear.get("properties", []):
                actor.equipment.remove(key)
                actor.actions.pop(key, None)
    item = dict(
        item_id=uid,
        quantity=1,
        is_magic=True,
        attuned=True,
        instance_id=instance,
        charges=rule["charges"],
        rarity=rule["rarity"],
        value_cp=rule["value_cp"],
        origin=region,
        first_bearer=actor.id,
        finish=rng.choice(["incised", "inlaid", "burnished"]),
        history=[actor.id],
    )
    item["temper"] = rng.choice(["echo", "reach", "precision", "reserve"])
    if item["temper"] == "reserve":
        item["charges"] += 1
    item["maximum_charges"] = item["charges"]
    actor.inventory.append(item)
    actor.equipment.append(uid)
    actor.profile["relic_id"] = uid
    actor.actions[uid] = power(rule, item)
    actor.actions["aid_" + uid] = alternative(rule, uid)
    rewards.workshop_strike(actor, uid, rule)
    d._save_actor(actor)


# A second use of the same object, never a second inventory entry.
# Form determines reach, dice and whether to ward, heal or purify.
AID = {
    "Pin": ("Fasten", 5, "1d6", "ward"),
    "Bracer": ("Brace", 15, "1d8", "heal"),
    "Staff": ("Purify", 30, "1d6", "cleanse"),
    "Mantle": ("Shelter", 30, "2d8", "ward"),
    "Diadem": ("Recall", 60, "2d6", "cleanse"),
    "Blade": ("Bind wounds", 5, "4d8", "heal"),
    "Aegis": ("Interpose", 60, "4d8", "ward"),
}


def alternative(rule, uid):
    name, reach, dice, kind = AID[rule["form"]]
    action = dict(
        name=name + " · " + rule["display_name"],
        source="relic",
        requires_equipped=uid,
        target_count=1,
        range_ft=reach,
        damage_dice=dice,
    )
    text = f"Alternatively, {name} spends one shared charge on an ally within {reach} feet. "
    if kind == "ward":
        action.update(resolution="temporary_hp", duration_rounds=3)
        text += f"Grants {dice} temporary HP for three rounds without stacking."
    else:
        action["resolution"] = "healing"
        text += f"Restores {dice} HP."
        if kind == "cleanse":
            action["cleanse"] = ["poisoned", "frightened", "blinded"]
            text += " Clears venom, poisoned, frightened and blinded."
    action["description"] = text
    return action


def power(rule, item):
    action = deepcopy(rule["power"])
    temper = item["temper"]
    if temper == "precision":
        action["save_dc"] += 1
    elif temper == "reach":
        action["range_ft"] += 15
    elif temper == "echo":
        action["half_on_save"] = True
    action["temper"] = temper
    return action


def equip_rule(world, row, key):
    rule = world.lookup("magic_item", key)
    if key in rewards.LEGACY:
        if not any(i["item_id"] == key and i.get("attuned") for i in row["inventory"]):
            raise ValueError("Attune the weapon first")
        return
    if not rule.get("power"):
        raise ValueError("No wearable power")
    matches = [i for i in row["inventory"] if i["item_id"] == key]
    if sum(bool(i.get("attuned") and i.get("instance_id")) for i in matches) != 1:
        raise ValueError("Attune one identified relic first")
    for other in row["equipment"]:
        other = other if isinstance(other, str) else other["item_id"]
        if (
            other != key
            and (other in world.ids("magic_item") or rewards.generated(other))
            and world.lookup("magic_item", other).get("slot") == rule["slot"]
        ):
            raise ValueError("Relic slot occupied")


def check_hands(world, gear):
    hands = 0
    slots = set()
    shields = 0
    for key in set(x if isinstance(x, str) else x["item_id"] for x in gear):
        if rewards.generated(key):
            r = world.lookup("magic_item", key)
            shields += int(r["form"] == "shield")
            if r["slot"] != "hand":
                if r["slot"] in slots:
                    raise ValueError("Occupied equipment slot")
                slots.add(r["slot"])
            hands += (
                rewards.ARMS[r["form"]][3]
                if r["form"] in rewards.ARMS
                else int(r["slot"] == "hand")
            )
        elif key in world.ids("magic_item"):
            slot = world.lookup("magic_item", key).get("slot")
            hands += int(slot == "hand" or key in rewards.LEGACY)
            if slot and slot != "hand":
                if slot in slots:
                    raise ValueError("Occupied equipment slot")
                slots.add(slot)
        elif key in world.ids("item"):
            item = world.lookup("item", key)
            shields += int(item.get("base_id") == "shield")
            if item.get("category", "").endswith("_armor"):
                if "body" in slots:
                    raise ValueError("Occupied body slot")
                slots.add("body")
            if "damage_dice" in item or item.get("base_id") == "shield":
                hands += 2 if "two-handed" in item.get("properties", []) else 1
    if shields > 1:
        raise ValueError("Only one shield can be equipped")
    if hands > 2:
        raise ValueError("Free a hand before equipping a relic")


def potion_id(name):
    return "preparation_" + name


def project(world, actor):
    for item in actor.inventory:
        uid = item.get("item_id")
        if (
            item.get("preparation")
            and item.get("maker")
            and item["quantity"] > 0
            and not item.get("owner_id")
        ):
            rule = world.lookup("item", uid)
            if rule.get("craft_only"):
                actor.actions[uid] = rule["action"]
        if uid not in actor.equipment:
            continue
        if uid in rewards.LEGACY and item.get("attuned") and not item.get("owner_id"):
            rewards.legacy_weapon(actor, uid)
            continue
        if rewards.generated(uid):
            if (
                item.get("attuned")
                and not item.get("owner_id")
                and item.get("quantity") == 1
            ):
                rewards.project(actor, item, world.lookup("magic_item", uid))
            continue
        if item.get("attuned") and item.get("instance_id") and not item.get("owner_id"):
            rule = world.lookup("magic_item", uid)
            rewards.workshop_strike(actor, uid, rule)
            if rule.get("power") and item.get("charges", 0) > 0:
                actor.actions[uid] = power(rule, item)
                actor.actions["aid_" + uid] = alternative(rule, uid)
        if item.get("maker") and sum(x["item_id"] == uid for x in actor.inventory) != 1:
            continue
        if (
            item.get("maker")
            and uid in actor.actions
            and "proficiency_bonus" in actor.actions[uid]
        ):
            actor.actions[uid]["proficiency_bonus"] += item.get("accuracy", 0)
        if (
            item.get("maker")
            and item.get("reinforced")
            and not actor.profile.get("lining")
        ):
            actor.profile["lining"] = uid
            actor.ac += 1


def discharge(actor, uid):
    item = next(
        (x for x in actor.inventory if x["item_id"] == uid and x.get("attuned")), None
    )
    if not item or not item.get("instance_id") or item.get("charges", 0) < 1:
        raise ValueError("No bonded charge")
    item["charges"] -= 1
    if not item["charges"]:
        actor.actions.pop(uid, None)
        actor.actions.pop("aid_" + uid, None)
    return dict(instance_id=item["instance_id"], remaining=item["charges"])


def recipes(world, region, a):
    """Each entry names a real local tool and a consumed input."""
    p = "work_" + region + "_"
    result = {}

    def add(name, level, hours, tool, grade, **extra):
        if a.level >= level:
            tool_id = p + "tool" + str(tool)
            material_id = p + "goods" + str(grade)
            owned = {
                i["item_id"]
                for i in a.inventory
                if i.get("quantity", 0) > 0 and not i.get("owner_id")
            }
            result[name] = dict(
                hours=hours,
                tool=tool_id,
                material=material_id,
                missing=sorted({tool_id, material_id} - owned),
                **extra,
            )

    if a.class_id == "artifex":
        for role, level, hours, grade in [
            ("knife", 1, 2, 0),
            ("shield", 1, 3, 1),
            ("ranged", 2, 4, 2),
            ("coat", 2, 4, 1),
            ("guard", 3, 6, 3),
            ("reinforced", 5, 8, 3),
        ]:
            if p + role in shop(world, region)["stock"]:
                add(role, level, hours, 0, grade, output=p + role)
        add("service", 5, 2, 2, 2, restore=1)
        if a.subclass_id == "battle_smith":
            add("hone", 3, 2, 0, 2, upgrade="accuracy")
        if a.subclass_id == "armorer":
            add("line", 3, 2, 0, 1, upgrade="reinforced")
        if a.subclass_id == "alchemist":
            add("elixir", 3, 2, 1, 1, output="potion_of_healing")
    if a.class_id == "artifex" and a.subclass_id == "alchemist":
        add("flash", 3, 2, 1, 2, output=potion_id("flash"), preparation="flash")
    if a.class_id == "alchemist":
        add("elixir", 1, 2, 1, 0, output="potion_of_healing")
        add("distill", 5, 4, 1, 2, output="potion_of_greater_healing")
        add("recharge", 3, 3, 2, 3, restore=2)
        for stage, (formula, grade) in zip(
            STAGES, [("veil", 0), ("aegis", 1), ("flash", 2)]
        ):
            add(
                formula,
                3 if a.subclass_id == stage else 7,
                1 if a.subclass_id == stage else 3,
                1,
                grade,
                output=potion_id(formula),
                preparation=formula,
            )
        stages = world.lookup("class", "alchemist")["crafting_stages"]
        for i, name in enumerate(STAGES):
            add(
                name,
                [1, 3, 5, 9][i],
                2 + i,
                1,
                i,
                stage=i,
                dc=stages[name]["dc"]
                - int(mineral(world, region))
                - 2 * int(a.subclass_id == name),
            )
    if a.class_id in ("artifex", "alchemist"):
        data = world._read("rules/mastery.json")
        stages = data["classes"][a.class_id]["features"] + data["paths"].get(
            a.subclass_id, []
        )
        reduction = sum(x["rule"] == "craft" and x["level"] <= a.level for x in stages)
        for entry in result.values():
            entry["hours"] = max(1, entry["hours"] - reduction)
    return result


def craft(m, event_key, character_id, recipe, target_id=None, skill="arcana"):
    from dm_engine.campaign_checks import participant, roll_check
    from dm_engine.encounter_director import EncounterDirector
    from dm_engine.routes import advance
    from dm_engine.wild_shape import tick

    if (
        not isinstance(event_key, str)
        or not event_key.strip()
        or skill not in ("arcana", "nature")
    ):
        raise ValueError("Provide event key and Arcana or Nature")
    gs = m.active_campaign["game_state"]
    log = gs.setdefault("craft_receipts", {})
    request = [character_id, recipe, target_id, skill]
    if event_key in log:
        if not same_json(log[event_key]["request"], request):
            raise ValueError("Craft key conflict")
        return dict(deepcopy(log[event_key]), already_applied=True)
    m._quiet(outside=True)
    if gs.get("journey"):
        raise ValueError("Finish travel before workshop use")
    d = EncounterDirector(m.active_campaign, m.dm_engine_dir / "data")
    actor = participant(d, character_id)
    row = d._pc(character_id)
    rules = recipes(d.world, d.region, actor)
    if (
        not isinstance(recipe, str)
        or recipe not in rules
        or actor.profile.get("wild_shape")
    ):
        raise ValueError("Unavailable recipe")
    rule = rules[recipe]
    if (
        target_id is not None and (not isinstance(target_id, str) or not target_id)
    ) or bool(target_id) != bool(rule.get("restore") or rule.get("upgrade")):
        raise ValueError("Check recipe target")

    def owned(key):
        matches = [
            i
            for i in row["inventory"]
            if i["item_id"] == key and i["quantity"] > 0 and not i.get("owner_id")
        ]
        if not matches:
            raise ValueError("Missing workshop input " + key)
        return matches[0]

    owned(rule["tool"])
    if target_id == rule["material"]:
        raise ValueError("Cannot target an input material")
    material = owned(rule["material"])
    material["quantity"] -= 1
    if material["quantity"] == 0:
        row["inventory"].remove(material)
    receipt = dict(
        request=request,
        region=d.region,
        recipe=recipe,
        hours=rule["hours"],
        consumed=rule["material"],
        already_applied=False,
    )
    output = rule.get("output")
    if target_id:
        item = owned(target_id)
        if (
            sum(i["item_id"] == target_id for i in row["inventory"]) != 1
            or item["quantity"] != 1
        ):
            raise ValueError("Identify one item")
        if rule.get("restore"):
            if not item.get("instance_id") or (
                not rewards.generated(target_id)
                and target_id not in d.world.ids("magic_item")
            ):
                raise ValueError("Require a relic")
            cap = item["maximum_charges"]
            if item["charges"] >= cap:
                raise ValueError("Already full")
            item["charges"] = min(cap, item["charges"] + rule["restore"])
            receipt["charges"] = item["charges"]
        else:
            gear = d.world.lookup("item", target_id)
            if (
                not item.get("maker")
                or item.get(rule["upgrade"])
                or (recipe == "line" and not gear["category"].endswith("_armor"))
                or (recipe == "hone" and not gear.get("damage_dice"))
            ):
                raise ValueError("Require a compatible crafted item")
            item[rule["upgrade"]] = 1
            receipt["upgraded"] = item["instance_id"]
    if "stage" in rule:
        projects = gs.setdefault("workshop_projects", {})
        project = projects.get(character_id, {"stage": 0, "region": d.region})
        if project != {"stage": rule["stage"], "region": d.region}:
            raise ValueError("Wrong project stage or region")
        result = roll_check(
            d,
            RNGService(d.seed),
            "workshop:" + event_key,
            actor,
            "intelligence",
            skill,
            False,
            False,
            False,
            rule["dc"],
        )
        receipt["check"] = result
        if result["success"]:
            if recipe == "rubedo":
                projects.pop(character_id, None)
                output = "potion_of_greater_healing"
                receipt["perfected"] = True
            else:
                projects[character_id] = dict(stage=rule["stage"] + 1, region=d.region)
        else:
            if recipe == "rubedo":
                projects.pop(character_id, None)
            if result["kept"] == 1:
                # One fictional backlash, applied to the worker through normal defenses.
                from dm_engine.actor_effects import adjudicate

                receipt["backlash"] = adjudicate(
                    d,
                    "workshop:" + event_key,
                    character_id,
                    "damage",
                    source="hazard",
                    reason="Unstable workshop project",
                    amount=1 + rule["stage"],
                    damage_type="poison" if recipe == "nigredo" else "fire",
                )
    if output:
        definition = d.world.lookup("item", output)
        value = definition["value_cp"]
        if actor.class_id == "artifex" and mineral(d.world, d.region):
            value = value * 11 // 10
        item = dict(
            item_id=output,
            quantity=1,
            instance_id=stable_id("craft", d.cid, event_key),
            maker=character_id,
            origin=d.region,
            value_cp=value,
        )
        if rule.get("preparation"):
            item["preparation"] = rule["preparation"]
        if receipt.get("perfected"):
            item["perfected"] = True
        if (
            actor.class_id == "artifex"
            and actor.subclass_id == "alchemist"
            and recipe == "elixir"
        ):
            item["quantity"] = 2
        row["inventory"].append(item)
        receipt["created"] = deepcopy(item)
    tick(d.campaign, rule["hours"] * 600)
    receipt["deadlines"] = advance(gs, rule["hours"])
    log[event_key] = deepcopy(receipt)
    return receipt


def register_import(gs, world, row):
    for item in row["inventory"]:
        uid = item["item_id"]
        if rewards.generated(uid):
            rewards.validate(world, item)
            source = uid.split("__")[3]
            if world.lookup("magic_item", uid)["unique"]:
                reg = gs.setdefault("issued_relics", {})
                key = "prize:" + source
                if key in reg:
                    raise ValueError("Prize already issued")
                reg[key] = item["instance_id"]
            continue
        if uid not in world.ids("magic_item"):
            continue
        rule = world.lookup("magic_item", uid)
        if not rule.get("power"):
            continue
        if (
            not item.get("instance_id")
            or item["quantity"] != 1
            or type(item.get("charges")) is not int
            or item.get("temper") not in ("precision", "reach", "echo", "reserve")
            or item.get("maximum_charges")
            != rule["charges"] + int(item.get("temper") == "reserve")
            or not 0 <= item["charges"] <= item["maximum_charges"]
        ):
            raise ValueError("Invalid relic instance")
        if rule["unique"]:
            registry = gs.setdefault("issued_relics", {})
            if uid in registry:
                raise ValueError("Legendary relic already issued in this campaign")
            registry[uid] = item["instance_id"]


def drink(m, event_key, character_id, item_id):
    from dm_engine.campaign_checks import participant
    from dm_engine.encounter_director import EncounterDirector

    if not isinstance(event_key, str) or not event_key.strip():
        raise ValueError("Event key required")
    d = EncounterDirector(m.active_campaign, m.dm_engine_dir / "data")
    ledger = d.gs.setdefault("draught_receipts", {})
    if event_key in ledger:
        result = ledger[event_key]
        if result["character_id"] != character_id or result["item_id"] != item_id:
            raise ValueError("Conflicting draught key")
        return dict(deepcopy(result), already_applied=True)
    m._quiet()
    actor = participant(d, character_id)
    if (
        actor.character_type != "pc"
        or actor.profile.get("wild_shape")
        or actor.hp_current >= actor.hp_max
    ):
        raise ValueError("Require an injured living player in normal form")
    rule = d.world.lookup("item", item_id)
    item = next(
        (
            i
            for i in actor.inventory
            if i["item_id"] == item_id and i["quantity"] > 0 and not i.get("owner_id")
        ),
        None,
    )
    if not item or not rule.get("healing_dice") or item_id in actor.equipment:
        raise ValueError("Need an unequipped healing draught")
    total = (
        RNGService(d.seed)
        .roll("draught:" + event_key, rule["healing_dice"].replace(" ", ""))
        .total
    )
    if item.get("perfected"):
        total = 20
    restored = min(actor.hp_max - actor.hp_current, total)
    item["quantity"] -= 1
    if not item["quantity"]:
        actor.inventory.remove(item)
    actor.hp_current += restored
    d._save_actor(actor)
    result = dict(
        character_id=character_id,
        item_id=item_id,
        healed=restored,
        hp=actor.hp_current,
        already_applied=False,
    )
    ledger[event_key] = deepcopy(result)
    return result


def disarm(d, actor, foe, uid):
    item = next(i for i in foe.inventory if i["item_id"] == uid and i.get("attuned"))
    foe.inventory.remove(item)
    foe.equipment.remove(uid)
    foe.actions.pop(uid, None)
    strike = foe.actions.pop("strike_" + uid, {})
    if strike.get("arm_form") == "staff":
        foe.ac -= 1
    if rewards.generated(uid):
        foe.ac += int(bool(item.get("cursed")))
    foe.actions.pop("aid_" + uid, None)
    item["attuned"] = False
    item["history"].append(actor.id)
    actor.inventory.append(item)
    d._save_actor(foe)
    d._save_actor(actor)
    return dict(item_id=uid, instance_id=item["instance_id"], charges=item["charges"])
