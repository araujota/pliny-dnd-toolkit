"""Repeat the pre-expansion 320-boss sample, including combat and reload."""

from collections import Counter
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dm_engine.encounter_director import EncounterDirector
from dm_engine.world_catalog import WorldCatalog
from dm_engine.player_guide import PlayerGuide


def sample(region, seed):
    campaign = {
        "campaign_id": "test-campaign",
        "settings": {
            "rules_version": "2.0.0-pliny",
            "starting_region": region,
            "hybrid_species_enabled": True,
        },
        "game_state": {"master_seed": seed, "current_region": region},
        "characters": {
            "active_character_id": "hero",
            "roster": [
                dict(
                    character_id="hero",
                    character_name="Test Hero",
                    character_class="miles",
                    character_race="romani",
                    character_level=18,
                    ability_scores=dict(
                        strength=18,
                        dexterity=14,
                        constitution=16,
                        intelligence=10,
                        wisdom=10,
                        charisma=8,
                    ),
                    equipment=["gladius", "lorica_hamata", "scutum"],
                    inventory=[],
                    spells=[],
                )
            ],
        },
    }
    d = EncounterDirector(campaign, ROOT / "data")
    e = d.boss("audit", level=20, class_id="miles")
    uid = e["enemy_ids"][0]
    actor = d.actor(uid)
    relic = actor.profile["relic_id"]
    assert relic in actor.equipment and relic in actor.actions
    item = next(i.copy() for i in actor.inventory if i["item_id"] == relic)
    state = e["state"]
    if state["combatants"][state["current_turn_index"]]["character_id"] != uid:
        d.advance("audit", "next", actor_id="hero", round_no=1)
    args = ("audit", "test", uid, "hero", relic)
    receipt = d.action(*args, distance_ft=5)
    assert receipt["rolls"]["relic"]["remaining"] == item["charges"] - 1
    again = EncounterDirector(json.loads(json.dumps(campaign)), ROOT / "data")
    assert again.action(*args, distance_ft=5)["already_applied"]
    final = next(i for i in again.actor(uid).inventory if i["item_id"] == relic)
    assert (
        final["instance_id"] == item["instance_id"]
        and final["charges"] == item["charges"] - 1
    )
    return item["temper"]


def main():
    guide = PlayerGuide(WorldCatalog())
    rows = []
    for region in guide.world.ids("region"):
        options = guide.choices("item", class_id="miles", region_id=region)["options"]
        assert not next(r for r in options if r["id"] == "gladius")["suggested"]
        assert all(r["local"] for r in options if r["suggested"])
        rows.extend(sample(region, seed) for seed in range(79, 89))
    assert len(rows) == 320
    print(
        json.dumps(
            dict(charged_actions_and_replays=len(rows), temper=Counter(rows)),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
