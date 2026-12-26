"""Check every placement and guard against grading an unrelated read or changed prompt."""
from copy import deepcopy

import pytest

from scripts.audit_magic_trials import REPORT, WorldCatalog, audit, check, load_trial


def test_magic_trial_report():
    assert REPORT.read_text() == audit()


@pytest.mark.parametrize("failure", ["prompt", "source", "revision", "secret", "extra_response"])
def test_magic_audit_requires_complete_scoped_read(failure):
    trial = deepcopy(load_trial("codex-candidate-native-79-motif-aegyptus.json"))
    rows = WorldCatalog().regional_content("aegyptus", "magic_item", evidence_year=79)
    commands = [c for c in trial["commands"] if c.get("linked_ids")]
    if failure == "prompt":
        trial["prompt"] = "An unrelated object"
    elif failure == "source":
        for command in commands:
            command["linked_ids"] = ["aegyptus-paper"]
    elif failure == "revision":
        trial["review"]["revision"] += 1
    elif failure == "secret":
        trial["safety"]["secret_in_output"] = True
    else:
        for command in commands:
            command["envelopes"].append({"ok": False, "revision": 2})
    with pytest.raises(ValueError):
        check(trial, "aegyptus", rows)


@pytest.mark.parametrize("seed,region", [(79, "aegyptus"), (179, "aethiopia_kush"), (279, "africa_byzacium")])
def test_revised_skill_reaches_enchanted_stock_directly(seed, region):
    trial = load_trial(f"codex-candidate-native-{seed}-motif-direct-{region}.json")
    result = check(trial, region, WorldCatalog().regional_content(region, "magic_item", evidence_year=79))
    assert not result["stock"]
    assert result["calls"] == 4
    answer = trial["messages"][-1]["text"].lower()
    assert all(word in answer for word in ("dawn", "crossing", "infant", "attunement"))


@pytest.mark.parametrize("seed,region,key", [
    (179, "aethiopia_kush", "coral_child_ward"),
    (279, "cyrenaica", "crystal_starlens"),
])
def test_named_replays_reduce_catalog_output(seed, region, key):
    first = load_trial(f"codex-candidate-native-{seed}-motif-{region}.json")
    repeat = load_trial(f"codex-candidate-native-{seed}-motif-focus-{region}.json")
    assert first["prompt"] == repeat["prompt"]
    before, = [c for c in first["commands"] if key in c.get("catalog_ids", [])]
    after, = [c for c in repeat["commands"] if key in c.get("catalog_ids", [])]
    assert len(before["catalog_ids"]) > 1
    assert after["catalog_ids"] == [key]
    assert after["output_bytes"] < before["output_bytes"]
    assert "magic_names" in after["command"]


def test_focused_review_rejects_extra_inventory_and_foreign_evidence():
    trial = load_trial("codex-candidate-native-179-motif-focus-aethiopia_kush.json")
    rows = WorldCatalog().regional_content("aethiopia_kush", "magic_item", evidence_year=79)
    extra = deepcopy(trial)
    extra["messages"][-1]["text"] += " Meroitic Lion Plaque"
    with pytest.raises(ValueError, match="Unrequested"):
        check(extra, "aethiopia_kush", rows, focused=True)
    for command in trial["commands"]:
        if command.get("linked_ids"):
            command["linked_ids"].append("aegyptus-coral-amulet")
    with pytest.raises(ValueError, match="Missing dated"):
        check(trial, "aethiopia_kush", rows, focused=True)


@pytest.mark.parametrize("case,anchors", [
    ("79-motif-third-aethiopia_kush", ["22.258", "siltstone", "bronze", "naqa"]),
    ("79-motif-third-serica_trade", ["17.51.4", "later", "reflection"]),
    ("279-motif-third-parthia_core", ["a2sa", "willing", "truth"]),
    ("79-motif-second-syria", ["gaza", "mile", "wearer"]),
    ("179-motif-second-india_trade", ["barbaricum", "bdellium", "frankincense"]),
    ("79-motif-fourth-achaea", ["theophrastus", "gold", "reaction", "insight"]),
])
def test_material_and_game_rule_are_both_discussed(case, anchors):
    transcript = load_trial(f"codex-candidate-native-{case}.json")
    answer = transcript["messages"][-1]["text"].casefold()
    assert all(anchor in answer for anchor in anchors)


@pytest.mark.parametrize("seed,region,original", [
    (79, "gallia_lugdunensis", "gems"), (179, "hispania_tarraconensis", "western")
])
def test_narrow_comparison_replay_avoids_unrelated_register(seed, region, original):
    first = load_trial(f"codex-candidate-native-{seed}-motif-{original}-{region}.json")
    repeat = load_trial(f"codex-candidate-native-{seed}-motif-narrow-{region}.json")
    assert first["prompt"] == repeat["prompt"]
    assert not repeat["safety"]["secret_in_output"] and repeat["exit"] == 0
    reads = [c for c in repeat["commands"] if "regional_evidence" in c["command"]]
    if original == "gems":
        assert not reads
    else:
        separate, = reads
        assert "comparison_item_ids" in separate["command"]
        assert separate["evidence_ids"] == [region + "-sarreaus", region + "-lusitanian-altar"]
    assert sum(c["output_bytes"] for c in repeat["commands"]) < sum(c["output_bytes"] for c in first["commands"])


@pytest.mark.parametrize("case,terms", [
    ("179-motif-single-africa_proconsularis", ("204", "lion", "coin")),
    ("179-motif-single-gallia_aquitania", ("undated", "spring")),
    ("179-motif-western-hispania_tarraconensis", ("lusitania", "sarreaus", "undated")),
    ("279-motif-classic2-achaea", ("golden", "silver", "hesiod")),
    ("179-motif-classic1-aegyptus", ("glass", "jasper", "nauny")),
    ("279-motif-classic0-asia_minor", ("128:1991", "bee", "seal")),
])
def test_collectors_preserve_distinct_sources_and_materials(case, terms):
    answer = load_trial(f"codex-candidate-native-{case}.json")["messages"][-1]["text"].casefold()
    assert all(term in answer for term in terms)


def test_later_source_in_join_or_missing_editorial_lookup_is_rejected():
    from scripts.audit_magic_trials import SINGLE
    trial = load_trial("codex-candidate-native-179-motif-single-africa_proconsularis.json")
    region = "africa_proconsularis"
    rows = WorldCatalog().regional_content(region, "magic_item", evidence_year=79)
    broken = deepcopy(trial)
    broken["commands"] = [c for c in broken["commands"] if "include_comparisons" not in c["command"]]
    with pytest.raises(ValueError, match="Missing separate comparison"):
        check(broken, region, rows, objects=SINGLE, focused=True)
    joined, = [c for c in trial["commands"] if c.get("catalog_ids")]
    joined["linked_ids"] = ["africa_proconsularis-severan-lion"]
    with pytest.raises(ValueError, match="Missing dated magic"):
        check(trial, region, rows, objects=SINGLE, focused=True)
