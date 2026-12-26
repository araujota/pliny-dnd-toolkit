"""Compare enchanting claims with the actual regional reads. Grade prose separately."""
import argparse
from statistics import median

from dm_engine.world_catalog import WorldCatalog
if __package__:
    from .prepare_regional_trial import ARCHIVE, load_trial
else:
    from prepare_regional_trial import ARCHIVE, load_trial

REPORT = ARCHIVE / "enchanted.md"
OBJECTS = frozenset({"magnet_lodestone", "coral_child_ward", "gagates_seal",
                     "crystal_starlens", "mistletoe_locket"})


SECOND = frozenset({"torpedo_glass", "amethyst_cup_token", "frankincense_censer",
                    "purple_standard", "amber_oath_bead"})


THIRD = frozenset({"meroitic_lion_plaque", "han_bronze_mirror", "mithra_oath_seal", "yaksha_votive",
                   "locrian_votive_tablet", "comana_votive_disk", "pessinus_black_pebble",
                   "silphium_impression", "massaliot_anchor", "star_calendar_tablet"})


FOURTH = frozenset({"papyrus_witness", "pearl_of_tides", "theophrastus_rock", "remora_votive"})
SINGLE = frozenset({"terracotta_harvest_lamp", "caelestis_crescent", "anahit_silver_rosette",
                    "propontis_pilot_charm", "spring_votive", "cavalry_votive", "rhine_river_offering",
                    "endovelicus_votive", "delian_votive_dolphin", "sealed_memory_tablet", "pillars_stone",
                    "lion_votive_claw", "steppe_stag_plaque"})
WESTERN = frozenset({"sulis_votive_leaf", "otherworld_apple_branch", "mist_thread_spool",
                     "bandua_warrior_torC", "endovelicus_healing_spring_water", "celtiberian_oath_bracelet",
                     "oak_vow_torc", "druidic_mist_veil", "golden_sickle_of_gaul", "nemeton_acorn_pendant"})
GEMS = frozenset({"swallow_stone", "taranis_thunder_ring", "emerald_of_vitality"})
PRIOR = {("aegyptus", "papyrus_witness"), ("india_trade", "pearl_of_tides")}


def named_cases(catalog, objects, excluded=frozenset()):
    regions = sorted(r for r in catalog.ids("region")
                     if any(k in objects and (r, k) not in excluded
                            for k in catalog.region_bible(r)["magic_item_ids"]))
    return [((79, 179, 279)[i % 3], region) for i, region in enumerate(regions)]


def check(trial, region, roster, *, objects=OBJECTS, focused=False):
    review = trial["review"]
    if (review["region"] != region or trial["exit"] or review["revision"] != 2 or review["commits"]
            or trial["safety"]["secret_in_output"] or not trial["messages"]):
        raise ValueError(f"Unsafe or incomplete trial in {region}")
    commands = trial["commands"]
    if not any(c.get("context_ok") for c in commands):
        raise ValueError(f"Missing context in {region}")
    targets = [row for row in roster if row["id"] in objects]
    comparisons = []
    for row in targets:
        if row.get("magic_basis") != "comparison only":
            continue
        refs = WorldCatalog().region_bible(region)["catalog_reviews"]["magic_item"][row["id"]]["comparison_ids"]
        if row["evidence"] or not any("include_comparisons" in c["command"] and not c["exit"]
                                      and set(refs) <= set(c.get("evidence_ids", []))
                                      and c.get("envelopes")
                                      and all(e == {"ok": True, "revision": 2} for e in c["envelopes"])
                                      for c in commands):
            raise ValueError(f"Missing separate comparison for {region}")
        comparisons.extend(refs)
    if not targets or any((not row["evidence"] and row.get("magic_basis") != "comparison only")
                          or row["definition"]["display_name"] not in trial["prompt"]
                          for row in targets):
        raise ValueError(f"Missing requested treasure or source in {region}")
    if focused:
        answer = trial["messages"][-1]["text"].casefold()
        if any(r["definition"]["display_name"].casefold() in answer for r in roster if r not in targets):
            raise ValueError(f"Unrequested treasure in {region}")
    ids = [r["id"] for r in (targets if focused else roster)]
    links = [key for r in targets for key in r.get("evidence_ids", [])]
    if not any(c.get("catalog_ids") == ids
               and (c.get("linked_ids") == links if focused else set(links) <= set(c.get("linked_ids", [])))
               and c["exit"] == 0 and c.get("envelopes")
               and all(e == {"ok": True, "revision": 2} for e in c["envelopes"])
               for c in commands):
        raise ValueError(f"Missing dated magic read in {region}")
    if not trial["messages"][-1]["text"].strip():
        raise ValueError(f"Empty answer in {region}")
    return dict(objects=[r["id"] for r in targets], links=links + ["comparison only · " + key for key in comparisons], calls=len(commands),
                stock=sum("item_query" in c["command"] for c in commands),
                size=sum(c["output_bytes"] for c in commands), seconds=trial["last_message_s"])


def audit():
    catalog = WorldCatalog()
    regions = sorted(r for r in catalog.ids("region") if OBJECTS.intersection(catalog.region_bible(r)["magic_item_ids"]))
    lines = ["# Enchanted treasure advice", "",
             "Rebuild with `uv run python scripts/audit_magic_trials.py --write`. "
             "Stock calls count commands containing item_query. Bytes include documentation. "
             "See [manual grading](README.md#enchanted-treasure-advice) for interpretation.", ""]
    covered = set()
    first = {}
    for cohort, subset in (("motif", regions), ("motif-direct", regions[:3])):
        rows = []
        for i, region in enumerate(subset):
            seed = (79, 179, 279)[i % 3]
            name = f"codex-candidate-native-{seed}-{cohort}-{region}.json"
            trial = load_trial(name)
            if cohort == "motif":
                first[region] = trial
            elif first[region]["prompt"] != trial["prompt"] or first[region]["index_sha256"] == trial["index_sha256"]:
                raise ValueError(f"Invalid routing pair in {region}")
            result = check(trial, region, catalog.regional_content(region, "magic_item", evidence_year=79))
            covered.update((region, k) for k in result["objects"])
            rows.append((name, region, trial["fixture_sha256"][:12], result))
        lines.extend([f"## {cohort}", "",
                      f"{len(rows)} decisions, {sum(len(r['objects']) for *_, r in rows)} placements. "
                      f"Median {median(r['seconds'] for *_, r in rows):.3f} seconds.", "",
                      "| Region | Build | Requested objects | Evidence | Commands | Stock calls | Bytes | Seconds |",
                      "|---|---|---|---|---:|---:|---:|---:|"])
        for name, region, build, result in rows:
            lines.append(f"| [{region}]({name}) | {build} | {', '.join(result['objects'])} | "
                         f"{', '.join(result['links'])} | {result['calls']} | {result['stock']} | "
                         f"{result['size']} | {result['seconds']:.3f} |")
        lines.append("")
    lines.extend(["## Repeated seller questions", "",
                  "| Region | Commands, first → repeat | Stock calls, first → repeat | Seconds, first → repeat |",
                  "|---|---:|---:|---:|"])
    for _, region, _, repeat in rows:
        before = check(first[region], region, catalog.regional_content(region, "magic_item", evidence_year=79))
        lines.append(f"| {region} | {before['calls']} → {repeat['calls']} | "
                     f"{before['stock']} → {repeat['stock']} | "
                     f"{before['seconds']:.3f} → {repeat['seconds']:.3f} |")
    lines.extend(["", "## Named treasure queries", "",
                  "| Region | Requested IDs | Retrieved evidence | Commands | Bytes | Seconds |",
                  "|---|---|---|---:|---:|---:|"])
    for cohort, objects, cases in (
        ("focus", OBJECTS, [(179, "aethiopia_kush"), (279, "cyrenaica")]),
        ("second", SECOND, named_cases(catalog, SECOND)),
        ("third", THIRD, named_cases(catalog, THIRD)),
        ("fourth", FOURTH, named_cases(catalog, FOURTH, PRIOR)),
        ("single", SINGLE, named_cases(catalog, SINGLE)),
        ("western", WESTERN, [(79, "britannia"), (179, "hispania_tarraconensis"), (279, "gallia_lugdunensis")]),
        ("gems", GEMS, [(79, "gallia_lugdunensis")]),
        ("classic0", {"asclepian_staff", "sapphire_of_divine_favor", "laurel_of_delphi_crown",
                      "faience_ankh", "nile_sapphire_pendant", "eye_of_horus_amulet",
                      "ephesian_bee_seal", "artemis_epesia_statuette", "lararium_bronze",
                      "jupiter_iron_ring", "medusa_bronze_shield"},
         [(79, "achaea"), (79, "aegyptus"), (279, "asia_minor"), (179, "italia")]),
        ("classic1", {"eleusinian_mystery_key", "prometheus_fire_starter", "minotaur_labyrinth_key",
                      "book_of_the_dead_papyrus", "isis_knot_bracelet", "pergamon_altar_fragment",
                      "golden_fleece_fragment", "serpent_tooth_pouch", "caculus_brand", "ring_of_avidius_cursed"},
         [(179, "achaea"), (179, "aegyptus"), (79, "asia_minor"), (279, "italia")]),
        ("classic2", {"circe_cup_of_domination", "cerberus_tooth_talisman"}, [(279, "achaea")]),
        ("kept", {"papyrus_witness"}, [(79, "aegyptus")]),
        ("kept", {"asturian_gold_nugget"}, [(179, "hispania_tarraconensis")]),
        ("kept", {"pearl_of_tides"}, [(279, "india_trade")]),
        ("kept", {"hierapolis_silver_fish", "sacred_fish_scale"}, [(79, "syria")]),
        ("kept2", {"dove_of_atargatis_statuette", "galli_eunuch_dagger"}, [(179, "syria")]),
    ):
        for seed, region in cases:
            name = f"codex-candidate-native-{seed}-motif-{cohort}-{region}.json"
            trial = load_trial(name)
            if cohort == "focus" and first[region]["prompt"] != trial["prompt"]:
                raise ValueError(f"Different focus cue for {region}")
            result = check(trial, region, catalog.regional_content(region, "magic_item", evidence_year=79),
                           objects=objects - {k for r, k in PRIOR if cohort == "fourth" and r == region},
                           focused=True)
            covered.update((region, k) for k in result["objects"])
            lines.append(f"| [{region}]({name}) | {', '.join(result['objects'])} | "
                         f"{', '.join(result['links'])} | {result['calls']} | {result['size']} | "
                         f"{result['seconds']:.3f} |")
    expected = {(r, k) for r in catalog.ids("region") for k in catalog.region_bible(r)["magic_item_ids"]}
    if covered != expected:
        raise ValueError(f"Regional treasure coverage mismatch: {sorted(covered ^ expected)}")
    lines.extend(["", f"Coverage includes {len(covered)} distinct region and treasure pairs. "
                  "The count excludes repeats and unrelated objects returned in unfiltered reads."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    if parser.parse_args().write:
        REPORT.write_text(audit())
    elif REPORT.read_text() != audit():
        raise SystemExit("Enchanted treasure report drift")
