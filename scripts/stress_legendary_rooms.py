"""Exercise a seeded legendary room next to the entrance with real combat and loot.

Conditioning on adjacency and full health isolates room difficulty. This is
neither an expedition win-rate estimate nor the natural legendary frequency.
"""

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


def exercise(region, place, level):
    original, ids = sample_campaign(region, level, 79)
    probe = EncounterDirector(original, ROOT / "data").dungeon()
    for i in range(3000):
        key = f"trial-{i}"
        if probe.rng(key, "room-rarity").randrange(100) >= 2:
            continue
        director = EncounterDirector(deepcopy(original), ROOT / "data")
        service = director.dungeon()
        site = service.generate(key, player_ids=ids, size="small", place_type=place)
        cell = site["cells"]["2"]
        if cell["room_rarity"] == "legendary":
            break
    else:
        raise AssertionError((region, place, level))
    assert site["place_type"] == place and site["region_id"] == region
    service.enter(key)
    service.move("approach", "2")
    box = site["containers"][cell["container_ids"][0]]
    cap = 2 if level < 5 else 3 if level < 11 else 4 if level < 17 else 5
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
    plans = [
        t["place_type"] for t in load_types(ROOT / "data").values() if "place_type" in t
    ]
    regions = FACTORY.world.ids("region")
    for j, level in enumerate((1, 6, 12, 20)):
        results = Counter(
            exercise(r, plans[(i + j * 5) % len(plans)], level)
            for i, r in enumerate(regions)
        )
        print(level, dict(results), flush=True)
