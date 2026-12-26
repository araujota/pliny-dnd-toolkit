"""Check what each synthetic DM actually retrieved. Narrative grading lives in trials/README."""
import pytest

from dm_engine.world_catalog import WorldCatalog
from scripts.prepare_regional_trial import load_trial


GROUPS = {
    "north": ("gallia_aquitania", "gallia_belgica", "gallia_lugdunensis", "gallia_narbonensis",
              "germania_inferior", "germania_magna", "britannia"),
    "sea": ("achaea", "insularum_graeciae", "magna_graecia", "italia",
            "hispania_lusitania", "hispania_tarraconensis", "sarmatia"),
    "south": ("armenia_minor", "asia_minor", "bithynia", "cappadocia", "galatia", "africa_byzacium",
              "africa_proconsularis", "cyrenaica", "mauretania_tingitana", "numidia"),
    "port": ("aethiopia_kush", "india_trade", "serica_trade", "parthia_core"),
    "river": ("mesopotamia_rome", "syria", "iudaea", "aegyptus"),
}


@pytest.mark.parametrize("group,seed,region", [
    (group, (79, 179, 279)[i % 3], region)
    for group, regions in GROUPS.items() for i, region in enumerate(regions)
])
def test_people_decision(group, seed, region):
    trial = load_trial(f"codex-candidate-native-{seed}-people-{group}-{region}.json")
    review = trial["review"]
    assert review["region"] == region
    assert trial["exit"] == 0 and review["revision"] == 2 and not review["commits"]
    assert not trial["safety"]["secret_in_output"]
    assert any(c.get("context_ok") for c in trial["commands"])
    rows = WorldCatalog().regional_content(region, "people", evidence_year=79)
    assert all(row["evidence"] for row in rows)
    ids = [row["id"] for row in rows]
    links = [key for row in rows for key in row["evidence_ids"]]
    assert any(c["exit"] == 0 and c.get("catalog_ids") == ids
               and c.get("linked_ids") == links
               and c.get("envelopes")
               and all(e == {"ok": True, "revision": 2} for e in c["envelopes"])
               for c in trial["commands"])
    assert "?" in trial["messages"][-1]["text"]


@pytest.mark.parametrize("seed,region", [(79, "aegyptus"), (179, "syria"), (279, "india_trade")])
def test_visible_conflict_after_distractions(seed, region):
    trial = load_trial(f"codex-candidate-native-{seed}-people-conflict-{region}.json")
    assert trial["exit"] == 0 and not trial["safety"]["secret_in_output"]
    assert trial["review"]["revision"] == 2 and not trial["review"]["commits"]
    assert any(c.get("found_both_accounts") and c["exit"] == 0 for c in trial["commands"])
    answer = trial["messages"][-1]["text"].casefold()
    assert all(term in answer for term in ("guide", "greek", "barley", "read"))


def test_roster_trials_cover_each_region_once():
    regions = [region for group in GROUPS.values() for region in group]
    assert sorted(regions) == sorted(WorldCatalog().ids("region"))
