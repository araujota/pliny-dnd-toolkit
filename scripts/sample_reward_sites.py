"""Read generated dungeon plans and roll their rewards without playing or changing saves."""

# ruff: noqa: E402
from collections import Counter
from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dm_engine.rewards import generated
from dm_engine.encounter_director import EncounterDirector
from stress_procedural_dungeons import sample_campaign, FACTORY


def sample():
    counts = Counter()
    grades = Counter()
    arms = Counter()
    forms = Counter()
    ordinary = set()
    regionals = set()
    for region in sorted(FACTORY.world.ids("region")):
        for pressure in range(1, 8):
            for size in ("small", "medium", "large"):
                campaign,players = sample_campaign(region, 10, 79)
                d = EncounterDirector(campaign, ROOT / "data")
                key = f"{size}-{pressure}"
                site = d.dungeon().generate(
                    key, type_id=region + "_dungeon", size=size, player_ids=players, danger_tier=pressure
                )
                counts["dungeons"] += 1
                for box in site["containers"].values():
                    loot = d.loot.roll_container_loot(
                        box["type"],
                        region,
                        "dungeon-v2:" + key,
                        box["id"],
                        strict_region=True,
                        planned_rarity=box["rarity"],
                    )
                    grades[box["rarity"]] += 1
                    for item in loot.items:
                        uid = item["item_id"]
                        if FACTORY.world.lookup("item", uid).get("damage_dice"):
                            ordinary.add(uid)
                            counts["ordinary_weapons"] += 1
                    for item in loot.magic_items:
                        if generated(item["item_id"]):
                            forms[item["form"]] += 1
                            regionals.add(region)
                        else:
                            counts["legacy_treasures"] += 1
                for uid in d.actors:
                    a = d.actor(uid)
                    counts[a.profile["kind"]] += 1
                    if a.profile.get("arm_id"):
                        item = next(
                            i
                            for i in a.inventory
                            if i["item_id"] == a.profile["arm_id"]
                        )
                        arms[item["rarity"]] += 1
                    if a.profile.get("relic_id"):
                        counts["workshop_bosses"] += 1
                    if a.profile.get("kind") == "creature":
                        result = d.loot.roll_creature_loot(
                            a, key, accessible_remains=True
                        )
                        for item in result.magic_items:
                            if generated(item["item_id"]):
                                counts[
                                    "trophy_candidates"
                                    if FACTORY.world.lookup(
                                        "magic_item", item["item_id"]
                                    )["unique"]
                                    else "species_gear"
                                ] += 1
    return dict(
        counts=counts,
        cache_grades=grades,
        cache_forms=forms,
        named_sidearms=arms,
        ordinary_weapon_ids=len(ordinary),
        generated_cache_regions=len(regionals),
        cache_rolls=sum(grades.values()),
        generated_gear=sum(forms.values()),
    )


if __name__ == "__main__":
    print(json.dumps(sample(), sort_keys=True, indent=2))
