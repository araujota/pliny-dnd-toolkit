"""Version 1. A portable ID names one roll, not a mutable global catalog row."""

from random import Random
import re
from dm_engine.actor_factory import stable_id
from dm_engine import world_danger

GRADES = ("common", "uncommon", "rare", "very_rare", "legendary")
# dice, damage, range, hands, ammunition. Thrown heirlooms return.
ARMS = {
    "dagger": ("1d4", "piercing", 20, 1, None),
    "spear": ("1d6", "piercing", 10, 1, None),
    "sword": ("1d8", "slashing", 5, 1, None),
    "axe": ("1d8", "slashing", 5, 1, None),
    "hammer": ("1d8", "bludgeoning", 5, 1, None),
    "staff": ("1d6", "bludgeoning", 5, 1, None),
    "club": ("1d6", "bludgeoning", 5, 1, None),
    "mace": ("1d8", "bludgeoning", 5, 1, None),
    "polearm": ("1d10", "slashing", 10, 2, None),
    "bow": ("1d8", "piercing", 100, 2, "arrow_bundle_unit"),
    "sling": ("1d4", "bludgeoning", 60, 1, "sling_stone_unit"),
    "javelin": ("1d6", "piercing", 30, 1, None),
    "sickle": ("1d6", "slashing", 5, 1, None),
}
STYLES = {
    "sword": "Uses the better of Dexterity and Strength.",
    "mace": "+1 to hit against AC 16 or higher.",
    "staff": "+1 AC while held.",
    "sickle": "+1 to hit against wounded enemies.",
    "hammer": "+1 to hit against prone targets.",
    "axe": "+1 to hit against targets at half health or below.",
}
SLOTS = dict(
    ring="finger",
    amulet="neck",
    charm="neck",
    mask="head",
    helm="head",
    orb="hand",
    shield="hand",
    cloak="shoulders",
    bracer="wrist",
    belt="waist",
    boots="feet",
    cuirass="body",
    gloves="hands",
)
# One sigil per charged action. Combat resolves these through existing impact semantics.
SIGILS = {
    "ember": ("fire", "burn", "dexterity"),
    "undertow": ("cold", "vortex", "strength"),
    "storm": ("lightning", "shock", "dexterity"),
    "vinegar": ("acid", "sunder", "constitution"),
    "adder": ("poison", "poison", "constitution"),
    "echo": ("thunder", "scatter", "strength"),
    "night": ("necrotic", "leech", "constitution"),
    "mirror": ("radiant", "veil", "wisdom"),
    "omen": ("psychic", "panic", "wisdom"),
    "knot": ("force", "snare", "dexterity"),
    "reef": ("piercing", "bleed", "dexterity"),
    "wind": ("slashing", "push", "strength"),
    "stone": ("bludgeoning", "stagger", "strength"),
    "deep": ("chaos", "summon", "wisdom"),
    "reed": ("thunder", "silence", "wisdom"),
    "shell": ("force", "shell", "constitution"),
}
# Name, condition, once per round on a weapon hit. Worn items use a passive instead.
TRIGGERS = (
    "first",
    "execution",
    "heavy",
    "slayer",
    "pursuit",
    "wounded",
    "pierce",
    "critical",
)
PASSIVES = ("resistance", "fleet", "retort", "guard", "renewal", "focus")
CARRIED = {
    "gaulish_druidic_champion": ("staff", "sickle", "amulet"),
    "centaur_of_thessaly": ("bow", "spear", "javelin"),
    "aegean_triton": ("spear", "ring", "orb"),
}
# Named mortal leaders derive their insignia from profession and local emblem.
OFFICES = {
    "miles": ("Vanguard's Crest", "helm", "stone", "guard"),
    "rerum_investigator": ("Lens", "orb", "mirror", "focus"),
    "pontifex": ("Offering", "amulet", "shell", "renewal"),
    "sagittarius": ("Bowman's Knot", "bracer", "knot", "fleet"),
    "custos": ("Keeper's Seal", "ring", "night", "retort"),
    "artifex": ("Forge Hands", "gloves", "ember", "resistance"),
    "augeo": ("Shepherd's Call", "charm", "adder", "renewal"),
    "monachus": ("Unshod Path", "boots", "wind", "fleet"),
    "auctor": ("Victor's Girdle", "belt", "echo", "guard"),
    "auctor_bardus": ("Last Verse", "mask", "reed", "focus"),
    "mercator": ("Caravan Seal", "ring", "undertow", "resistance"),
    "colonus": ("Harvest Mantle", "cloak", "reef", "retort"),
    "alchemist": ("Vessel", "amulet", "vinegar", "resistance"),
    "augur": ("Watcher", "mask", "omen", "focus"),
}
MATERIALS = ("amber", "jet", "crystal", "bronze", "ivory", "silver")
PREFIX = "gift1__"


def generated(key):
    return isinstance(key, str) and key.startswith(PREFIX)


def create(world, region, grade, source, token, bearer):
    uid = "__".join(("gift1", region, grade, source, token))
    r = rule(world, uid)
    return dict(
        item_id=uid,
        instance_id=stable_id("lot", uid),
        quantity=1,
        is_magic=True,
        attuned=False,
        origin=region,
        first_bearer=bearer,
        history=[bearer],
        maximum_charges=r["charges"],
        temper=r["sigil"],
        **{
            k: r[k]
            for k in (
                "display_name",
                "form",
                "slot",
                "rarity",
                "value_cp",
                "charges",
                "attunement",
                "effect",
                "pliny_ref",
                "source_refs",
                "cursed",
            )
        },
    )


def rule(world, uid):
    prefix, region, grade, source, token = uid.split("__")
    if prefix != "gift1" or not re.fullmatch("[0-9a-f]{24}", token):
        raise ValueError("Malformed treasure identity")
    rng = Random(int(token, 16))
    rank = GRADES.index(grade)
    local = world._read("rules/workshops.json")[region]
    motif = local["motif"]
    refs = local["evidence_ids"]
    fixed = world._read("rules/named_rewards.json").get(source)
    if source.startswith("office_"):
        office = source.removeprefix("office_")
        if grade != "very_rare" or office not in OFFICES:
            raise ValueError("Invalid office regalia")
        title, form, sigil, trait = OFFICES[office]
        element, impact, save = SIGILS[sigil]
        name = f"{title} of the {motif}"
        lore = f"The {motif} marks this {form} of office."
        cursed = False
    elif fixed:
        c = world.lookup("creature", source)
        if region not in c["region_ids"] or grade != (
            "legendary"
            if c["encounter_profile"]["combat_traits"].get("part")
            else "very_rare"
        ):
            raise ValueError("Invalid trophy provenance")
        name, form, element, impact, lore = fixed
        refs = c["source_refs"]
        sigil = source
        save = {
            "cold": "strength",
            "fire": "dexterity",
            "lightning": "dexterity",
            "acid": "dexterity",
            "bludgeoning": "strength",
            "poison": "constitution",
            "necrotic": "constitution",
        }.get(element, "wisdom")
        trait = {
            "axe": "critical",
            "javelin": "first",
            "spear": "pursuit",
            "hammer": "pierce",
            "staff": "wounded",
            "bow": "slayer",
        }.get(
            form,
            {
                "cloak": "fleet",
                "amulet": "focus",
                "ring": "renewal",
                "mask": "retort",
                "orb": "resistance",
                "boots": "fleet",
                "belt": "renewal",
            }.get(form, "guard"),
        )
        cursed = False
    else:
        if source in CARRIED:
            forms = CARRIED[source]
        elif source == "armed":
            forms = (
                "hammer",
                "sword",
                "axe",
                "sickle",
                "mace",
                "staff",
                "club",
                "spear",
                "javelin",
                "dagger",
            )
        elif source == "cache":
            forms = tuple(ARMS) + tuple(SLOTS)
        else:
            raise ValueError("Unknown reward source")
        # Regional guard, knife and missile forms receive extra weight.
        bases = {
            "shortsword": "sword",
            "longsword": "sword",
            "shortbow": "bow",
            "longbow": "bow",
        }
        preferred = []
        for suffix in ("guard", "knife", "ranged"):
            item = world.lookup("item", f"work_{region}_{suffix}")
            base = item["base_id"]
            form = bases.get(base, base)
            if form in forms:
                preferred.append(form)
        form = rng.choice(preferred if preferred and rng.random() < 0.3 else forms)
        local_type = world.lookup("magic_item", local["relics"][0])["power"][
            "damage_type"
        ]
        affinity = [k for k, v in SIGILS.items() if v[0] == local_type]
        sigil = rng.choice(
            affinity if affinity and rng.random() < 0.35 else tuple(SIGILS)
        )
        element, impact, save = SIGILS[sigil]
        trait = (
            rng.choice(TRIGGERS if form in ARMS else PASSIVES) if rank >= 2 else None
        )
        material = rng.choice(MATERIALS)
        name = f"{material.title()}-set {form} of the {motif} ({sigil})"
        lore = f"Fictional {material} inlay after the {motif}."
        cursed = rank >= 3 and rng.randrange(12) == 0
    slot = SLOTS.get(form, "hand")
    charges = (1, 2, 2, 3, 4)[rank]
    dc = (11, 12, 14, 15, 16)[rank]
    dice = ("1d6", "2d6", "3d6", "4d6", "5d6")[rank]
    reach = (15, 30, 45, 60, 60)[rank]
    power = dict(
        name=name,
        resolution="saving_throw",
        source="relic",
        requires_equipped=uid,
        range_ft=reach,
        target_count=1,
        save_ability=save,
        save_dc=dc,
        damage_type=element,
        damage_dice=dice,
        half_on_save=rank >= 3,
        prize_impact=impact,
    )
    if impact == "summon":
        power["spirit_damage"] = rank + 1
    text = f"{lore} {charges} charges. {reach} ft, DC {dc} {save}, {dice} {element} and {impact} on failure."
    if rank >= 3:
        text += " Half damage on success."
    if form == "shield":
        text += " +2 AC in the shield hand."
    if form == "cuirass":
        text += " Medium armor, AC 14 plus Dexterity (maximum +2)."
    if form in ARMS:
        die, kind, feet, hands, ammo = ARMS[form]
        text += f" Strike {die} {kind}, {feet} ft, {hands} hand(s)."
        if form in ("dagger", "javelin"):
            text += " Returns after every throw."
        if form in STYLES:
            text += " " + STYLES[form]
        if ammo:
            text += " Requires " + ("arrows." if form == "bow" else "sling stones.")
        if rank:
            text += f" First damaging hit per round adds {rank} {element}."
    if trait:
        text += f" {trait.title()}: " + TRAITS[trait] + "."
    if cursed:
        text += " Cursed. +1 save DC, −1 AC while worn. Remove curse to release."
    power["save_dc"] += int(cursed)
    return dict(
        display_name=name,
        form=form,
        slot=slot,
        rarity=grade,
        charges=charges,
        attunement=True,
        power=power,
        sigil=sigil,
        trait=trait,
        cursed=cursed,
        unique=bool(fixed),
        value_cp=(100, 500, 2000, 6000, 12000)[rank],
        effect=text,
        pliny_ref=refs[0],
        source_refs=refs,
    )


TRAITS = dict(
    first="bonus on a round-one hit",
    execution="bonus against a foe at half health or below",
    heavy="bonus against AC 16 or higher",
    slayer="bonus against beasts and monstrosities",
    pursuit="bonus against wounded foes",
    wounded="bonus while at half health or below",
    pierce="one point of attack accuracy",
    critical="extra elemental damage on critical hits",
    resistance="resist the sigil damage type",
    fleet="five extra feet of speed",
    retort="return sigil damage once a round against a melee hit",
    guard="one extra AC",
    renewal="renew one spent charge on the first damaging weapon hit each encounter",
    focus="store one rank-one spell charge for a free cast each encounter",
)


def roll(world, rng, region, grade, source, key):
    token = stable_id("roll", region, key, str(rng.getrandbits(64))).split("_")[1]
    return create(world, region, grade, source, token, key)


def creature_drop(world, rng, actor, key):
    cid = actor.profile["creature_id"]
    tier = world_danger.individual_tier(cid, actor.profile["xp"])
    policy = actor.profile["loot"]["policy"]
    if policy in {"animal", "sacred"}:
        return None
    if tier >= 6 and cid in world._read("rules/named_rewards.json"):
        grade = "legendary" if tier == 7 else "very_rare"
        return roll(world, rng, actor.region_id, grade, cid, key)
    if policy == "carried" and cid in CARRIED and rng.random() < tier * 0.1:
        return roll(world, rng, actor.region_id, GRADES[min(3, tier // 2)], cid, key)
    return None


def project(actor, item, r):
    uid = item["item_id"]
    if item["charges"] > 0:
        actor.actions[uid] = r["power"]
    if r["cursed"]:
        actor.ac -= 1
    trait = r["trait"]
    form = r["form"]
    kind = r["power"]["damage_type"]
    if form == "shield":
        actor.ac += 2
    if form in ARMS:
        strike(actor, uid, r, form, trait)
    elif trait == "guard":
        actor.ac += 1
    elif trait == "fleet":
        actor.speed += 5
    elif trait == "resistance" and kind not in actor.resistances:
        actor.resistances.append(kind)
    elif trait:
        actor.profile.setdefault("ornaments", {})[trait] = (uid, kind)


def strike(actor, uid, r, form, trait=None):
    """Also used by existing workshop blades and staves when out of charges."""
    kind = r["power"]["damage_type"]
    if form == "staff":
        actor.ac += 1
    if form in ARMS:
        die, damage, reach, hands, ammo = ARMS[form]
        ability = (
            "dexterity"
            if ammo
            or form in ("dagger", "sword")
            and actor.ability_scores.dexterity > actor.ability_scores.strength
            else "strength"
        )
        action = dict(
            name="Strike with " + r["display_name"],
            source="weapon",
            resolution="single_attack_roll",
            attack_ability=ability,
            damage_ability=ability,
            damage_type=damage,
            damage_dice=die,
            proficiency_bonus=actor.proficiency_bonus + int(trait == "pierce"),
            requires_equipped=uid,
            range_ft=reach,
            target_count=1,
            arm_form=form,
            affix=trait,
            element=kind,
            grade=GRADES.index(r["rarity"]),
        )
        if ammo:
            action["ammo_item_id"] = ammo
        actor.actions["strike_" + uid] = action


def workshop_strike(actor, uid, rule):
    form = {"Staff": "staff", "Blade": "sword"}.get(rule.get("form"))
    if form:
        strike(actor, uid, rule, form)


def claim_once(gs, loot):
    kept = []
    for item in loot.magic_items:
        uid = item["item_id"]
        if generated(uid):
            source = uid.split("__")[3]
            if not source.startswith("office_") and source not in {
                "cache",
                "armed",
                *CARRIED,
            }:
                registry = gs.setdefault("issued_relics", {})
                key = "prize:" + source
                if key in registry:
                    continue
                registry[key] = item["instance_id"]
        kept.append(item)
    loot.magic_items = kept


def validate(world, item):
    uid = item["item_id"]
    _, region, grade, source, token = uid.split("__")
    expected = create(world, region, grade, source, token, item.get("first_bearer"))
    if (
        any(
            item.get(k) != v
            for k, v in expected.items()
            if k not in {"charges", "attuned", "history", "cursed"}
        )
        or type(item.get("charges")) is not int
        or not 0 <= item["charges"] <= expected["maximum_charges"]
    ):
        raise ValueError("Altered equipment instance")
    if item.get("attuned") and item.get("cursed") != expected["cursed"]:
        raise ValueError("Invalid curse state")


def issue_arm(d, actor):
    """Replace one one-handed melee sidearm. Never add an extra hand."""
    tier = world_danger.individual_tier(None, world_danger.strength(actor))
    rng = d.loot._rng.get_stream("sidearm:" + actor.id)
    if tier >= 6:
        actor.inventory.append(
            roll(
                d.world,
                rng,
                actor.region_id,
                "very_rare",
                "office_" + actor.class_id,
                actor.id,
            )
        )
    if any(
        k in actor.profile["generation_request"]
        for k in ("equipment", "weapon_ids", "unarmed")
    ):
        return
    if rng.random() > (0.06, 0.12, 0.20, 0.32, 0.50, 1, 1)[tier - 1]:
        return
    for old in actor.equipment.copy():
        a = actor.actions.get(old, {})
        if (
            a.get("source") != "weapon"
            or a.get("range_ft") != 5
            or "two-handed" in d.world.lookup("item", old).get("properties", [])
        ):
            continue
        grade = GRADES[rng.randrange(max(0, tier // 2 - 1), min(5, tier // 2 + 2))]
        item = roll(d.world, rng, actor.region_id, grade, "armed", actor.id)
        item["attuned"] = True
        uid = item["item_id"]
        actor.equipment[actor.equipment.index(old)] = uid
        actor.inventory.remove(next(i for i in actor.inventory if i["item_id"] == old))
        actor.inventory.append(item)
        actor.actions.pop(old)
        actor.profile["arm_id"] = uid
        project(actor, item, d.world.lookup("magic_item", uid))
        return


def on_hit(e, state, actor, target, spec, info, critical, pre_hp, distance):
    """Bound elemental hits across extra attacks, action surge and reactions."""
    from dm_engine.actor_effects import damage
    from dm_engine.creature_combat import intercept

    key = f"{state.current_round}:{actor.id}"
    ornaments = actor.profile.get("ornaments", {})
    if "renewal" in ornaments and actor.id not in e.get("renewed", []):
        uid = ornaments["renewal"][0]
        entry = next(i for i in actor.inventory if i["item_id"] == uid)
        if entry["charges"] < entry["maximum_charges"]:
            entry["charges"] += 1
            e.setdefault("renewed", []).append(actor.id)
            info["renewed"] = uid
    reactive = target.profile.get("ornaments", {}).get("retort")
    if (
        reactive
        and distance <= 5
        and target.hp_current
        and e.get("retorts", {}).get(target.id) != state.current_round
    ):
        # Return damage through the existing end-of-turn hazard path, including defeat checks.
        e.setdefault("retorts", {})[target.id] = state.current_round
        e.setdefault("ongoing", {})["retort:" + target.id] = dict(
            caster=None,
            target=actor.id,
            remaining=1,
            amount=target.proficiency_bonus,
            damage_type=reactive[1],
            boundary="target_turn_end",
            kind="impact",
            owner=target.id,
        )
        info["retort"] = reactive[1]
    if "grade" not in spec or not target.hp_current or key in e.get("edge_hits", []):
        return 0
    trait = spec.get("affix")
    active = {
        "first": state.current_round == 1,
        "execution": pre_hp * 2 <= target.hp_max,
        "heavy": target.ac >= 16,
        "slayer": target.profile.get("creature_type") in {"beast", "monstrosity"},
        "pursuit": pre_hp < target.hp_max,
        "wounded": actor.hp_current * 2 <= actor.hp_max,
        "critical": critical,
    }
    extra = spec["grade"] + (
        4 if critical and trait == "critical" else 2 if active.get(trait) else 0
    )
    if not extra:
        return 0
    e.setdefault("edge_hits", []).append(key)
    log = info["edge"] = dict(
        element=spec["element"],
        bonus=extra,
        trigger=trait if active.get(trait) else None,
    )
    log["applied"] = damage(target, intercept(e, target, extra, log), spec["element"])
    return log["applied"]


LEGACY = {"golden_sickle_of_gaul", "galli_eunuch_dagger"}


def legacy_weapon(actor, uid):
    gold = uid == "golden_sickle_of_gaul"
    if not gold and not any(
        i.get("combat_spent") for i in actor.inventory if i["item_id"] == uid
    ):
        actor.actions[uid] = dict(
            name="Suggestion of the Galli",
            source="treasure",
            resolution="saving_throw",
            requires_equipped=uid,
            range_ft=30,
            target_count=1,
            save_ability="wisdom",
            save_dc=14,
            condition_on_failure="charmed",
            condition_rounds=1,
            non_damaging=True,
        )
    ability = (
        "dexterity"
        if actor.ability_scores.dexterity > actor.ability_scores.strength
        else "strength"
    )
    actor.actions["strike_" + uid] = dict(
        name="Golden sickle" if gold else "Galli dagger",
        source="weapon",
        resolution="single_attack_roll",
        attack_ability=ability,
        damage_ability=ability,
        damage_type="piercing",
        damage_dice="1d6" if gold else "1d4",
        proficiency_bonus=actor.proficiency_bonus + int(gold),
        weapon_bonus=int(gold),
        requires_equipped=uid,
        range_ft=5,
        target_count=1,
    )
