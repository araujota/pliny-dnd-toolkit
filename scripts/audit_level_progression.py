"""Run with .venv/bin/python scripts/audit_level_progression.py > levels.csv."""

import csv
import sys
from pathlib import Path
from dm_engine.actor_factory import ABILITIES
from dm_engine.campaign_progression import advancement, apply_choices
from dm_engine.class_systems import options
from dm_engine.encounter_director import EncounterDirector
from dm_engine.player_spells import options as spells
from dm_engine.workshops import recipes
from dm_engine.wild_shape import forms

DATA = Path(__file__).resolve().parents[1] / "data"


def build(cls, path):
    row = dict(
        character_id="hero",
        character_name="Audit",
        character_class=cls,
        character_level=1,
        character_race="romani",
        ability_scores=dict(zip(ABILITIES, [14, 14, 14, 12, 12, 10])),
        equipment=[],
        inventory=[],
        spells=[],
    )
    campaign = dict(
        campaign_id="audit",
        settings=dict(starting_region="italia", rules_version="2.0.0-pliny"),
        game_state=dict(master_seed=79, current_region="italia"),
        characters=dict(active_character_id="hero", roster=[row]),
    )
    d = EncounterDirector(campaign, DATA)
    f = d.factory
    row["xp_total"] = f.progression["xp_thresholds"]["level_20"]
    unlock = f.subclass_unlock(cls, path)
    if unlock == 1:
        row["character_subclass"] = path
    d._save_actor(d.actor("hero"))
    return d, row, unlock


def audit(cls, path):
    d, row, unlock = build(cls, path)
    f = d.factory
    last = {}
    for level in range(1, 21):
        required = []
        if level > 1:
            preview = advancement(row, f, d.region, d.cid)
            assert preview["next_level"] == level
            required = preview["required"]
            assert ("subclass_id" in required) == (level == unlock)
            assert any(
                x["subclass_id"] == (path if level >= unlock else None)
                for x in preview["choices"]
            )
            kwargs = {}
            if "subclass_id" in required:
                kwargs["subclass_id"] = path
            if "ability_increases" in required:
                kwargs["ability_increases"] = {
                    min(row["ability_scores"], key=row["ability_scores"].get): 2
                }
            apply_choices(row, f, d.region, d.cid, **kwargs)
        a = d.actor("hero")
        assert a.level == level and a.subclass_id == (path if level >= unlock else None)
        info = options(d, "hero")
        magic = spells(f, cls, a.subclass_id, level)
        rules = f.progression["subclass_definitions"][cls][path]
        titles = rules.get(f"level_{level}_features", [])
        assert set(titles) <= set(a.features)
        now = dict(
            techniques=info["techniques"],
            ability_scores=a.ability_scores.to_dict(),
            passives=[x for x in info["milestones"] if "passive" in x],
            actions=a.actions,
            attacks=a.attacks_per_turn,
            critical=a.profile.get("critical_threshold"),
            pool=info.get("capacity"),
            refresh=info.get("refresh"),
            slots=a.spell_slots,
            spell_choices=magic,
            recipes=recipes(d.world, d.region, a),
        )
        if "forms" in info:
            shape = forms(f, a, row, d.region)
            now["shape"] = {
                k: shape[k]
                for k in ("effective_cr_limit", "duration_rounds", "cost", "forms")
            }
        changes = [k for k in now if now[k] != last.get(k)]
        yield [
            cls,
            path,
            level,
            ",".join(required),
            " | ".join(titles),
            ",".join(changes),
            ",".join(sorted(set(now["techniques"]) - set(last.get("techniques", {})))),
            a.attacks_per_turn,
            max(a.spell_slots, default=0),
            max(
                (f.world.lookup("spell", s)["level"] for s in magic["eligible"]),
                default=0,
            ),
            info.get("capacity"),
        ]
        last = now
    assert not advancement(row, f, d.region, d.cid)["eligible_levels"]


def main():
    from dm_engine.actor_factory import ActorFactory

    f = ActorFactory(DATA)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        "class,path,level,required_level_up,subclass_titles,changed_fields,new_techniques,attacks,slot_tier,eligible_spell_tier,pool".split(
            ","
        )
    )
    for cls, paths in f.progression["subclass_definitions"].items():
        for path in paths:
            writer.writerows(audit(cls, path))


if __name__ == "__main__":
    main()
