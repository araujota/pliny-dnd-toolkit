"""Synthetic two-encounter resource and role tests. No live campaign access."""

import csv
import sys
from copy import deepcopy
from audit_level_progression import build, DATA
from dm_engine.actor_factory import ActorFactory
from dm_engine.class_systems import use, options, adjust
from dm_engine.campaign_checks import roll_check, SKILLS
from dm_engine.rng import RNGService
from dm_engine.wild_shape import tick
from dm_engine.player_spells import options as spells
from dm_engine.workshops import recipes


def amount(r):
    n, s = map(int, r["die"].split("d"))
    return n * (1 + s) / 2


def run(cls, path, level, region, seed):
    d, row, _ = build(cls, path)
    row.update(character_level=level, character_subclass=path)
    for k in (
        "hp_current",
        "hp_max",
        "hit_dice_max",
        "hit_dice_current",
        "spell_slots",
    ):
        row.pop(k, None)
    d.region = d.gs["current_region"] = region
    d.seed = d.gs["master_seed"] = seed
    a = d.actor("hero")
    d._save_actor(a)
    patient = deepcopy(row)
    patient.update(character_id="patient", hp_current=1)
    d.campaign["characters"]["roster"].append(patient)
    skill = d.factory.mastery["classes"][cls]["skills"][1]
    ability = next(k for k, ss in SKILLS.items() if skill in ss)

    def test():
        return roll_check(
            d,
            RNGService(seed),
            "obstacle",
            d.actor("hero"),
            ability,
            skill,
            False,
            False,
            False,
            16,
        )["total"]

    raw = test()
    use(d, "study", "hero", "train", choice=dict(discipline=skill))
    trained = test()
    assert trained > raw
    budget = options(d, "hero")["remaining"]
    totals = []
    for i in range(2):
        use(d, "field" + str(i), "hero", "exercitatio")
        enhanced = test()
        assert enhanced > trained and test() == trained
        pool = options(d, "hero")
        candidates = {
            k: r
            for k, r in pool["techniques"].items()
            if r["effect"] in ("heal", "guard")
            and not r["blocks"]
            and not r.get("damage_filter")
            and (r["target"] == "ally" or r["effect"] == "guard")
        }
        healed = blocked = 0
        if candidates:
            name = max(candidates, key=lambda k: amount(candidates[k]))
            target = "patient" if candidates[name]["target"] == "ally" else "hero"
            result = use(d, "support" + str(i), "hero", name, target_id=target)
            if "healed" in result:
                healed = result["healed"]
                assert d.actor(target).hp_current == 1 + healed
            else:
                blocked = 50 - adjust(
                    d.gs,
                    "pressure",
                    target,
                    "foe",
                    "strike",
                    dict(source="weapon"),
                    "defend",
                    {},
                    5,
                    "piercing",
                    50,
                )
            assert 0 < healed + blocked <= 36
        left = options(d, "hero")["remaining"]
        assert 0 <= left < budget
        totals.extend([enhanced, healed, blocked, left])
        tick(d.campaign, 600 if not i else 4800, ["hero", "patient"])
        d._pc("patient")["hp_current"] = 1
    assert options(d, "hero")["remaining"] == budget
    magic = spells(d.factory, cls, path, level)
    top = max(a.spell_slots, default=0)
    native = sum(d.world.lookup("spell", s)["level"] == top for s in magic["eligible"])
    if top and level == 20:
        assert native
    return [
        cls,
        path,
        level,
        region,
        seed,
        skill,
        raw,
        trained,
        *totals,
        top,
        native,
        len(recipes(d.world, region, a)),
    ]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        "class,path,level,region,seed,skill,baseline,trained,field1,heal1,guard1,left1,field2,heal2,guard2,left2,highest_slot,top_options,recipes".split(
            ","
        )
    )
    for cls, paths in ActorFactory(DATA).progression["subclass_definitions"].items():
        for path in paths:
            for level in (5, 11, 17, 20):
                for region, seed in (
                    ("italia", 17),
                    ("aegyptus", 79),
                    ("sarmatia", 113),
                ):
                    w.writerow(run(cls, path, level, region, seed))
