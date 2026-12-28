"""Play the first occupied room of each template at every level with real turns."""
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
from stress_world_danger import TYPES, ROOT, EncounterDirector, sample_campaign
from stress_procedural_dungeons import fight


def play(template):
    regions = [k.removesuffix("_dungeon") for k in TYPES if k.endswith("_dungeon")]
    outcomes = Counter()
    for level in range(1, 21):
        region = regions[(level + list(TYPES).index(template)) % len(regions)]
        if "all" not in TYPES[template]["region_ids"]:
            region = TYPES[template]["region_ids"][0]
        campaign, ids = sample_campaign(region, level, 500+level)
        director = EncounterDirector(campaign, ROOT/"data")
        svc = director.dungeon()
        site = svc.generate("first", type_id=template, player_ids=ids)
        cells = site["cells"]
        paths = deque([["1"]])
        seen = {"1"}
        while paths:
            path = paths.popleft()
            room = cells[path[-1]]
            if room["enemy_ids"]:
                break
            for n in room["links"]:
                if n not in seen:
                    seen.add(n)
                    paths.append(path+[n])
        view = svc.enter("first")
        for n in path[1:]:
            expected = view["approaches"][n]
            view = svc.move("to-"+n, n)["state"]
        row = svc.fight("first")
        assert expected == view["appraisal"] == row["appraisal"]
        result = fight(director, row["key"])
        assert result in {"win", "loss"}, (template, level, result)
        outcomes[expected["risk"], result] += 1
    return outcomes


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        counts = Counter()
        for key, result in zip(TYPES, pool.map(play, TYPES)):
            counts.update(result)
            print(key, sum(counts.values()), dict(counts), flush=True)
