"""Exercise a seeded legendary room next to the entrance with real combat and loot.

Conditioning on adjacency and full health isolates room difficulty. This is
neither an expedition win-rate estimate nor the natural legendary frequency.
"""

import argparse
from collections import Counter
from copy import deepcopy
import json

from stress_procedural_dungeons import (
    ROOT,
    FACTORY,
    EncounterDirector,
    fight,
    sample_campaign,
)
from dm_engine.dungeon import load_types, RARITIES


def exercise(region, place, level, danger_tier=None):
    original, ids = sample_campaign(region, level, 79)
    probe = EncounterDirector(original, ROOT / "data").dungeon()
    for i in range(3000):
        key = f"trial-{i}"
        if probe.rng(key, "room-rarity").randrange(100) >= 2:
            continue
        director = EncounterDirector(deepcopy(original), ROOT / "data")
        service = director.dungeon()
        site = service.generate(key, player_ids=ids, size="small", place_type=place, danger_tier=danger_tier)
        cell = site["cells"]["2"]
        if cell["room_rarity"] == "legendary":
            break
    else:
        raise AssertionError((region, place, level))
    assert site["place_type"] == place and site["region_id"] == region
    service.enter(key)
    service.move("approach", "2")
    box = site["containers"][cell["container_ids"][0]]
    cap = (2,2,3,3,4,4,5)[cell["danger_tier"]-1]
    eligible = ["mundane"] + [
        grade
        for grade in RARITIES[1 : cap + 1]
        if director.loot._magic_candidates(grade, region, strict_region=True)
    ]
    assert box["rarity"] == eligible[-1] and box["receipt"] is None
    try:
        service.claim(key, box["id"], ids[0], accessible=True)
    except ValueError as exc:
        assert "enemies" in str(exc)
    else:
        raise AssertionError("Guarded treasure granted")
    encounter = service.fight(key, 2)
    outcome = fight(director, encounter["key"])
    assert outcome != "timeout"
    if outcome == "win":
        recipient = next(i for i in ids if director.actor(i).hp_current > 0)
        result = service.claim(key, box["id"], recipient, accessible=True)
        assert result["rarity"] == eligible[-1] and not result["already_claimed"]
        restored = EncounterDirector(
            json.loads(json.dumps(director.campaign)), ROOT / "data"
        )
        assert restored.dungeon().claim(key, box["id"], recipient, accessible=True)[
            "already_claimed"
        ]
    return outcome


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", type=int, choices=range(1,8))
    parser.add_argument("--level", type=int, choices=range(1,21))
    args = parser.parse_args()
    plans = [
        t["place_type"] for t in load_types(ROOT / "data").values() if "place_type" in t
    ]
    regions = FACTORY.world.ids("region")
    for j, level in enumerate(sorted({1, 6, 12, 20, args.level or 20})):
        if args.level and args.level != level:
            continue
        results = Counter(
            exercise(r, plans[(i + j * 5) % len(plans)], level, args.tier)
            for i, r in enumerate(regions)
        )
        print(level, dict(results), flush=True)
