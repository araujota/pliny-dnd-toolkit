"""Bounded combat interpretations of pre-workshop treasures.

Legacy worn items use attunement as their wearing gate. The spent flag travels
with the inventory entry, even when the owner releases the bond.
"""

ATTACKS = {
    "prometheus_fire_starter": ("Promethean bolt", 60, 16, "4d6", "fire", 1),
    "caculus_brand": ("Breath of Cacus", 15, 16, "4d6", "fire", 3),
    "taranis_thunder_ring": ("Lightning of Taranis", 60, 15, "3d10", "lightning", 1),
}
PASSIVES = {
    "serpent_tooth_pouch": "Carried poison resistance.",
    "adamant_wardstone": "Bonded poison damage and fear immunity.",
    "caculus_brand": "Bonded fire resistance and immunity to fear from direct beast or monstrosity actions.",
    "taranis_thunder_ring": "Bonded lightning resistance.",
    "bandua_warrior_torC": "Bonded +1 AC.",
    "golden_fleece_fragment": "Bonded resistance to direct beast or monstrosity slashing and piercing.",
    "emerald_of_vitality": "Bonded advantage on Constitution saves.",
    "sapphire_of_divine_favor": "Bonded advantage against charm and fear actions.",
    "mole_ear_amulet": "Carried advantage on Constitution saves against poison actions.",
    "eye_of_horus_amulet": "Bonded advantage against poison actions.",
}


def description(uid):
    text = PASSIVES.get(uid, "")
    if uid in ATTACKS:
        name, feet, dc, dice, kind, count = ATTACKS[uid]
        text += (
            f" {name} once per long rest while bonded. Up to {count} within {feet} feet, "
            f"{dice} {kind}, DC {dc} Dexterity for half."
        )
    return text.strip()


def project(actor):
    active = set()
    for item in actor.inventory:
        uid = item.get("item_id")
        if (
            not item.get("is_magic")
            or item.get("owner_id")
            or item.get("quantity", 0) < 1
        ):
            continue
        if uid not in ("serpent_tooth_pouch", "mole_ear_amulet") and not item.get(
            "attuned"
        ):
            continue
        if uid in PASSIVES:
            active.add(uid)
        if uid in ATTACKS and not item.get("combat_spent"):
            name, reach, dc, dice, kind, count = ATTACKS[uid]
            actor.actions[uid] = dict(
                name=name,
                source="treasure",
                resolution="saving_throw",
                range_ft=reach,
                target_count=count,
                save_dc=dc,
                damage_type=kind,
                damage_dice=dice,
                save_ability="dexterity",
                half_on_save=True,
            )
    if active:
        actor.profile["charms"] = sorted(active)
    for uid, kind in (
        ("serpent_tooth_pouch", "poison"),
        ("caculus_brand", "fire"),
        ("taranis_thunder_ring", "lightning"),
    ):
        if uid in active and kind not in actor.resistances:
            actor.resistances.append(kind)
    if "adamant_wardstone" in active:
        actor.immunities.extend(["poison", "frightened"])
    if "bandua_warrior_torC" in active:
        actor.ac += 1


def spend(actor, uid):
    item = next(
        i
        for i in actor.inventory
        if i.get("item_id") == uid
        and i.get("attuned")
        and i.get("is_magic")
        and not i.get("owner_id")
        and not i.get("combat_spent")
    )
    item["combat_spent"] = True
    actor.actions.pop(uid, None)
    return uid


def defend(attacker, target, spec):
    if target.profile.get("wild_shape"):
        return False
    active = target.profile.get("charms", ())
    if not active:
        return False
    if attacker.profile.get("creature_type") in ("beast", "monstrosity"):
        # The player is projected afresh on each action. These are local
        # defenses and never written to the roster as permanent traits.
        if "golden_fleece_fragment" in active:
            target.resistances.extend(["slashing", "piercing"])
        if "caculus_brand" in active:
            target.immunities.append("frightened")
    ability = spec.get("save_ability")
    condition = spec.get("condition_on_failure")
    poison = spec.get("damage_type") == "poison" or condition == "poisoned"
    return bool(
        (ability == "constitution" and "emerald_of_vitality" in active)
        or (
            condition in ("charmed", "frightened")
            and "sapphire_of_divine_favor" in active
        )
        or (
            poison
            and (
                "eye_of_horus_amulet" in active
                or ability == "constitution"
                and "mole_ear_amulet" in active
            )
        )
    )


def refresh(inventory):
    for item in inventory:
        if (item.get("item_id") in ATTACKS or item.get("item_id")=="galli_eunuch_dagger") and not item.get("owner_id"):
            item.pop("combat_spent", None)
