"""Seeded, reproducible equal-gear probes. Writes CSV to stdout."""

import csv
import sys
from audit_level_progression import build, DATA
from dm_engine.actor_factory import ActorFactory
from dm_engine.class_systems import options, use
from dm_engine.campaign_checks import roll_check, SKILLS
from dm_engine.rng import RNGService
from dm_engine.wild_shape import tick


def turn(d, key):
    for _ in range(4):
        s = d.encounters[key]["state"]
        owner = s["combatants"][s["current_turn_index"]]["character_id"]
        if owner == "hero":
            return
        d.advance(
            key,
            "pass" + str(s["current_round"]),
            actor_id=owner,
            round_no=s["current_round"],
        )
    raise AssertionError("initiative")


def probe(cls, sub, level, seed):
    d, row, unlock = build(cls, sub)
    row.update(character_subclass=sub, character_level=level, equipment=["gladius"])
    for k in (
        "hp_current",
        "hp_max",
        "hit_dice_max",
        "hit_dice_current",
        "spell_slots",
    ):
        row.pop(k, None)
    d.seed = seed
    d.gs["master_seed"] = seed
    d._save_actor(d.actor("hero"))
    skill = d.factory.mastery["classes"][cls]["skills"][0]
    use(d, "train", "hero", "train", choice={"discipline": skill})
    info = options(d, "hero")
    a = d.actor("hero")
    ability = next(k for k, skills in SKILLS.items() if skill in skills)
    checks = sum(
        roll_check(
            d, RNGService(seed), str(n), a, ability, skill, False, False, False, 15
        )["success"]
        for n in range(40)
    )
    e = d.start(
        "test", creature_specs=[dict(creature_id="bear")], allow_nonhostile=True
    )
    e = d.encounters["test"]
    foe = e["enemy_ids"][0]
    t = d.actor(foe)
    t.hp_current = t.hp_max = 1000
    t.ac = 12 + level // 4
    d._save_actor(t)
    action = "unarmed" if cls == "monachus" else "gladius"
    damage = []
    for n in range(3):
        turn(d, "test")
        menu = options(d, "hero")

        def prepare(name):
            r = menu["techniques"][name]
            kw = dict(target_id=foe, distance_ft=5) if r["target"] == "enemy" else {}
            return use(d, "prepare" + str(n), "hero", name, encounter_key="test", **kw)

        picks = [
            k
            for k, r in menu["techniques"].items()
            if not r["blocks"]
            and r["effect"]
            in (
                "weapon",
                "unarmed" if cls == "monachus" else "weapon",
                "ambush",
                "accuracy",
                "palm",
                "opening",
                "blast",
            )
        ]
        if cls == "auctor" and n == 0:
            prepare("rage")
        elif cls == "sagittarius" and sub == "hunter" and n == 0:
            prepare("hunters_mark")
        elif (
            cls == "miles"
            and menu["techniques"]["action_surge"]["uses_left"]
            and menu["remaining"] >= 2
        ):
            pass
        elif picks:

            def expected(k):
                r = menu["techniques"][k]
                count, sides = map(int, r["die"].split("d"))
                return count * (sides + 1) / 2

            prepare(max(picks, key=expected))
        s = e["state"]
        key = f"{s['current_round']}:hero"

        def strike(step):
            for i in range(a.attacks_per_turn):
                d.action(
                    "test", f"hit-{n}-{step}-{i}", "hero", foe, action, distance_ft=5
                )

        if key not in e["turn_usage"]:
            strike(1)
        if (
            cls == "miles"
            and key not in e.get("bonus_usage", {})
            and menu["techniques"]["action_surge"]["uses_left"]
            and menu["remaining"] >= 2
        ):
            prepare("action_surge")
            strike(2)
        damage.append(1000 - d.actor(foe).hp_current - sum(damage))
        d.advance("test", f"end{n}", actor_id="hero", round_no=s["current_round"])
    left = options(d, "hero")["remaining"]
    assert 0 <= left <= info["capacity"] and all(0 <= n <= 160 for n in damage)
    d.finish("test")
    tick(d.campaign, 600, ["hero"])
    short = options(d, "hero")["remaining"]
    assert short == (info["capacity"] if info["refresh"] == "short" else left)
    tick(d.campaign, 4800, ["hero"])
    assert options(d, "hero")["remaining"] == info["capacity"]
    return [
        cls,
        sub,
        level,
        seed,
        a.hp_max,
        a.ac,
        checks,
        *damage,
        left,
        short,
        info["capacity"],
    ]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        "class,path,level,seed,hp,ac,checks_of_40,round1,round2,round3,remaining,short,long".split(
            ","
        )
    )
    for cls, paths in ActorFactory(DATA).progression["subclass_definitions"].items():
        for path in paths:
            for level in (3, 5, 11, 17, 20):
                for seed in (17, 79, 113):
                    w.writerow(probe(cls, path, level, seed))
