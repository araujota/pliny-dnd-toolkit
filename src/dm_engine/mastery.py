"""Plinian training choices and the executable milestone catalog."""

from copy import deepcopy
import re

STYLES = {
    "scutum": "One AC while carrying a shield",
    "sagitta": "One attack bonus with ranged weapons",
    "gladius": "One damage on melee weapon hits",
    "cursus": "Five feet of movement",
}
PASSIVE = {
    "critical": "Weapon critical range improves at 3 and 15",
    "style": "Choose another fighting style",
    "casting": "Subclass spell list and slots",
    "cantrip": "One additional cantrip choice",
    "secret": "One additional leveled spell choice and a borrowed formula",
    "attacks": "Second weapon attack ignores half cover",
    "shape": "Regional Wild Shape",
    "shape_limit": "Higher regional beast CR limit",
    "aspect": "Choose fire, earth, air or water when transforming",
    "shape_guard": "One additional beast AC",
    "aspect_master": "Elemental damage bonus on beast attacks",
    "shape_perfect": "Increase beast maximum and starting HP by proficiency",
    "resistance": "Local elemental resistance during elemental rage",
    "persistence": "Double rage duration",
    "premium": "Five additional percentage points on brokerage",
    "crop": "Plots mature in 75 days",
    "harvest": "One extra ration per harvest",
    "armor": "One AC while armored, maximum two from modules",
    "stage": "Two lower DC on the matching stage",
    "craft": "One less workshop hour, minimum one hour",
    "brew": "Produce one extra dose when brewing a healing elixir",
    "speed": "Five additional feet of movement",
}
SKILLS = set(
    "athletics animal_handling medicine insight perception arcana religion stealth survival history investigation nature performance deception".split()
)


def records(factory, cls, sub, level):
    data = factory.mastery
    return [
        x
        for group in (data["classes"][cls]["features"], data["paths"].get(sub, ()))
        for x in group
        if x["level"] <= level
    ]


def decisions(f, cls, sub, level):
    skills = f.mastery["classes"][cls]["skills"]
    choices = {"discipline": list(skills)}
    if cls == "miles":
        choices["style"] = list(STYLES)
    if sub == "champion" and level >= 7:
        choices["second_style"] = list(STYLES)
    if level >= 11:
        choices["specialty"] = ["endurance", "mobility", "vigilance"]
    if not sub:
        subs = [
            s
            for s in f.world.lookup("subclass", cls)
            if f.subclass_unlock(cls, s) <= level
        ]
        if subs:
            choices["subclass"] = subs
    return choices


def validate(f, cls, sub, level, training):
    if not isinstance(training, dict):
        raise ValueError("Invalid training")
    if not training:
        return
    valid = decisions(f, cls, sub, level)
    if any(k == "subclass" or v not in valid.get(k, []) for k, v in training.items()):
        raise ValueError("Invalid or locked discipline")
    if "second_style" in training and (
        "style" not in training or training["second_style"] == training["style"]
    ):
        raise ValueError("Choose two distinct fighting styles")


def train(d, uid, kind, value):
    from dm_engine.player_spells import assess

    row = d._pc(uid)
    a = d.actor(uid)
    choices = decisions(d.factory, a.class_id, a.subclass_id, a.level)
    known = row.get("training", {})
    if kind in known or value not in choices.get(kind, []):
        raise ValueError("Choice already made or unavailable")
    if kind == "subclass":
        if assess(d.factory, a.class_id, value, a.level, row.get("spells", []))[
            "conflicts"
        ]:
            raise ValueError("Review existing spells before selecting a path")
        row["character_subclass"] = value
        if "xp_tracker" in row:
            row["xp_tracker"]["subclass_selected"] = value
        for tier, slot in d.factory.slot_table(
            a.level, d.factory.build_config(a.class_id, value)["casting"]
        ).items():
            row.setdefault("spell_slots", {}).setdefault(str(tier), list(slot))
    else:
        updated = {**known, kind: value}
        validate(d.factory, a.class_id, a.subclass_id, a.level, updated)
        row["training"] = updated
    return dict(character_id=uid, decision=kind, selection=value)


def project(f, a, row, shield, armored):
    tr = row.get("training", {})
    validate(f, a.class_id, a.subclass_id, a.level, tr)
    codes = [x["rule"] for x in records(f, a.class_id, a.subclass_id, a.level)]
    a.profile["training"] = deepcopy(tr)
    if a.subclass_id == "hunter" and a.level >= 7:
        # Hunter already has two attacks. The path lets a second shot ignore half cover.
        a.profile["follow_up"] = True
    styles = tr.values()
    if shield and "scutum" in styles:
        a.ac += 1
    if armored:
        a.ac += min(2, codes.count("armor"))
    a.speed += 5 * (
        codes.count("speed") + int("cursus" in styles) + int("mobility" in styles)
    )
    for r in a.actions.values():
        if r.get("source") != "weapon":
            continue
        if "sagitta" in styles and r["range_ft"] > 5:
            r["proficiency_bonus"] += 1
        if "gladius" in styles and r["range_ft"] == 5 and r.get("requires_equipped"):
            r["style_damage"] = 1


def active(code, lvl, skills):
    from dm_engine.class_systems import rule

    rank = 1 + int(lvl >= 6) + int(lvl >= 11) + int(lvl >= 16) + int(lvl == 20)
    die = f"1d{4 + min(4, rank) * 2}"
    power = f"{rank}d6"
    cost = 2 if rank >= 4 else 1
    if code == "escort":
        return rule("weapon", "2d6", "ally")
    if code in SKILLS:
        return rule("check", die, skills=[code], rounds=600)
    if code in ("deceive", "persuade", "reliable"):
        return rule(
            "check",
            die,
            skills={
                "deceive": ["deception", "stealth"],
                "persuade": ["persuasion", "insight"],
                "reliable": skills,
            }[code],
            rounds=600,
        )
    if code == "inspire":
        return rule("check", die, "ally")
    if code in ("guard", "ward", "spellward", "dodge"):
        return rule(
            "guard",
            power,
            "ally" if code == "ward" else "self",
            cost=cost,
            rounds=2 if code == "dodge" else 100,
        )
    if code in ("save", "resolve"):
        return rule("save", die, "ally" if code == "save" else "self")
    if code in ("heal", "aid", "supreme", "harmony"):
        return rule(
            "heal",
            power,
            "self" if code == "heal" else "ally",
            cost=cost,
            action="action",
        )
    if code in ("accuracy", "precision"):
        return rule("accuracy", die, "ally" if code == "accuracy" else "self")
    if code == "penalty":
        return rule("penalty", die, "enemy")
    if code in ("slot", "transmute"):
        return rule("slot", None, action="quiet")
    if code == "oracle":
        return rule("portent", "1d20", "ally", cost=2)
    if code in ("cleanse", "escape"):
        return rule(
            code, None, "ally" if code == "cleanse" else "self", action="action"
        )
    if code in ("weapon", "unarmed", "spell", "opening", "mark"):
        return rule(
            code,
            "1d6" if code == "mark" else power,
            "enemy" if code in ("opening", "mark") else "self",
            cost=cost,
        )
    if code == "steal":
        return rule(code, None, "enemy", cost=2, action="action")
    if code in ("god", "killer", "palm", "overcharge", "reckless"):
        return rule(
            {
                "god": "weapon",
                "killer": "ambush",
                "palm": "palm",
                "overcharge": "spell",
                "reckless": "reckless",
            }[code],
            ("8d6" if lvl == 20 else "6d6") if code != "reckless" else "2d6",
            "enemy" if code == "killer" else "self",
            cost=3 if code != "reckless" else 1,
            rounds=2,
        )
    if code in ("fire", "acid", "thunder", "elemental", "seal"):
        return rule("blast", f"{rank + 1}d6", "enemy", cost=cost, action="action")
    raise ValueError(f"Missing rule {code}")


def catalog(d, a, info, choices):
    f = d.factory
    tr = a.profile.get("training", {})
    info["training"] = deepcopy(tr)
    info["decisions"] = {
        k: [v for v in vs if v not in tr.values()]
        for k, vs in decisions(f, a.class_id, a.subclass_id, a.level).items()
        if k not in tr and (k != "second_style" or "style" in tr)
    }
    if a.class_id == "miles":
        info["styles"] = STYLES.copy()
    info["milestones"] = []
    for x in records(f, a.class_id, a.subclass_id, a.level):
        code = x["rule"]
        level = x["level"]
        item = dict(title=x["title"], level=level)
        if code.startswith("@"):
            item["technique"] = code[1:]
        elif code.startswith("action."):
            item["action"] = code.split(".")[1]
        elif code in PASSIVE:
            item["passive"] = PASSIVE[code]
        else:
            key = f"l{level}_" + re.sub("[^a-z0-9]+", "_", x["title"].lower()).strip(
                "_"
            )
            item["technique"] = key
            r = active(code, level, f.mastery["classes"][a.class_id]["skills"])
            r.update(minimum_level=level, rule=code, title=x["title"])
            choices[key] = r
        info["milestones"].append(item)
