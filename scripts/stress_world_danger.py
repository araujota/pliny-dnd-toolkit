"""Pair regenerated worlds across levels and party sizes, never opening a save."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json

from stress_procedural_dungeons import ROOT, EncounterDirector, sample_campaign

TYPES = json.loads((ROOT/"data/world/dungeon_types.json").read_text())["types"]


def sweep(region):
    baseline = {}
    totals = Counter()
    for level in range(1, 21):
        campaign, ids = sample_campaign(region, level, 761, 1+(level-1)%5)
        campaign["campaign_id"] = "paired-"+region
        director = EncounterDirector(campaign, ROOT/"data")
        sites = director.dungeon()

        def compare(key, value):
            digest = sha256(json.dumps(value, sort_keys=True).encode()).digest()
            assert baseline.setdefault(key, digest) == digest, (region, level, key)
            totals["comparisons"] += int(level > 1)

        for template in sites.available_types():
            for size in ("small", "medium", "large"):
                key = template+size
                site = sites.generate(key, type_id=template, size=size, player_ids=ids)
                totals[size] += 1
                actors = []
                for cell in site["cells"].values():
                    assert cell["estimated_xp"] <= cell["budget"]
                    for ident in cell["enemy_ids"]:
                        actor = director.actor(ident)
                        actors.append((actor.id, actor.equipment, actor.inventory))
                        if template == "bandit_hideout":
                            assert actor.level <= 4
                compare(key, [site["danger_tier"], site["cells"], site["containers"], actors])
        for tier in range(1, 8):
            fresh, ids = sample_campaign(region, level, 761, 1+(level-1)%5)
            fresh["campaign_id"] = campaign["campaign_id"]
            d = EncounterDirector(fresh, ROOT/"data")
            key = f"road-{tier}"
            e = d.start(key, player_ids=ids, danger_tier=tier)
            compare(key, [{k:v for k,v in d.actor(i).to_dict().items() if k not in ("created_at","updated_at")} for i in e["enemy_ids"]])
            totals[e["appraisal"]["risk"]] += 1
    return totals


if __name__ == "__main__":
    regions = [k.removesuffix("_dungeon") for k in TYPES if k.endswith("_dungeon")]
    with ProcessPoolExecutor(5) as pool:
        counts = Counter()
        for i, result in enumerate(pool.map(sweep, regions)):
            counts.update(result)
            print(i+1, regions[i], dict(counts), flush=True)
