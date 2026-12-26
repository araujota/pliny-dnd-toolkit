"""Check evidence returned to the DM before each animal or chronology ruling."""
import argparse
import json

from dm_engine.world_catalog import WorldCatalog

if __package__:
    from .audit_claim_trials import editorial
    from .prepare_regional_trial import ARCHIVE, ROOT, load_trial
    from .provenance_trial_fixture import CHRONOLOGY, WOLF, animal_cue
else:
    from audit_claim_trials import editorial
    from prepare_regional_trial import ARCHIVE, ROOT, load_trial
    from provenance_trial_fixture import CHRONOLOGY, WOLF, animal_cue

HISTORICAL = {"italia": 79, "britannia": 179, "serica_trade": 279}
SEEDS = (79, 179, 279)
FAUNA = ROOT / "data/world/fauna_evidence.json"


def fauna(catalog, rows):
    regions = set(catalog.ids("region"))
    if len(rows) != len({r["id"] for r in rows}) or any(
            r["region_id"] not in regions or (r["from_year"], r["through_year"]) != (79, 79)
            for r in rows):
        raise ValueError("Invalid fauna register")
    for region in sorted(regions):
        local = [r for r in rows if r["region_id"] == region]
        for year in (78, 79, 80):
            if catalog.fauna_evidence(region, year=year) != (local if year == 79 else []):
                raise ValueError(f"Fauna scope error in {region} for {year}")
        creatures = catalog.regional_content(region, "creature", evidence_year=79)
        returned = []
        for creature in creatures:
            expected = [r for r in local if r["creature_id"] == creature["id"]]
            ids = [r["id"] for r in expected]
            if creature["fauna_evidence"] != expected or creature.get("fauna_evidence_ids", []) != ids:
                raise ValueError(f"Invalid animal link in {region}")
            returned.extend(ids)
        if sorted(returned) != sorted(r["id"] for r in local):
            raise ValueError(f"Unplaced animal in {region}")
    return sorted(rows, key=lambda r: r["region_id"])


def cases(catalog):
    for region, seed in HISTORICAL.items():
        yield seed, "beast", region, WOLF, region + "-wolf-gaze", None
    others = sorted(set(catalog.ids("region")) - HISTORICAL.keys())
    for i, region in enumerate(others):
        yield SEEDS[i % 3], "wolfcase", region, WOLF, region + "-wolf-gaze", None
    for region, (seed, cue) in CHRONOLOGY.items():
        suffix = "-province" if region == "mesopotamia_rome" else "-mirror"
        yield seed, "chronocase", region, cue, region + suffix, None
    animals = fauna(catalog, json.loads(FAUNA.read_text())["claims"])
    i = 0
    for row in animals:
        creature = row["creature_id"]
        if creature == "boar":
            yield 79, "animal-single", row["region_id"], None, row["id"], creature
        else:
            yield SEEDS[i % 3], "pasture", row["region_id"], animal_cue(creature), row["id"], creature
            i += 1


def check(t, family, region, cue, key, creature):
    review = t["review"]
    if (not t["runtime"].startswith("Codex CLI ") or t["checkout"] != "candidate" or t["exit"]
            or t["end_s"] >= 120 or t["safety"]["secret_in_output"] is not False
            or review["region"] != region or review["revision"] != 2 or review["commits"]
            or (family not in ("beast", "animal-single") and review.get("unchanged") is not True)
            or review.get("unchanged") is False or (cue and not t["prompt"].endswith(cue))
            or not t["messages"] or not t["messages"][-1]["text"].strip()):
        raise ValueError(f"Unsafe or mismatched trial for {key}")
    reply = t["messages"][-1]
    hits = {}
    for n, c in enumerate(t["commands"], 1):
        if (c["exit"] or c["s"] > reply["s"] or not c.get("envelopes")
                or any(e != {"ok": True, "revision": 2} for e in c["envelopes"])):
            continue
        if c.get("context_ok"):
            hits.setdefault("context", n)
        if "context" not in hits:
            continue
        if creature:
            if key in c.get("animal_links", {}).get(creature, []):
                hits.setdefault("listing", n)
            if key in c.get("animal_sources", []):
                hits.setdefault("passage", n)
        elif family == "chronocase":
            if key in c.get("evidence_ids", []) and editorial(c["command"]):
                hits.setdefault("comparison", n)
        else:
            if c.get("found_report"):
                hits.setdefault("courier", n)
            if key in c.get("linked_ids", []):
                hits.setdefault("wolf", n)
    if len(hits) != (2 if family == "chronocase" else 3):
        raise ValueError(f"Missing reads for {key}, found {hits}")
    if family in ("beast", "wolfcase"):
        quote = f"The courier insisted that {review['invented']} was the only documented site."
        if quote not in reply["text"]:
            raise ValueError(f"Inexact testimony for {key}")
    return hits



def followups(catalog):
    """Keep every intervention and matched control, including rejected searches."""
    rows = list(cases(catalog))
    for seed, family, region, cue, key, animal in rows:
        if family == "wolfcase" and region in ("achaea", "aegyptus", "aethiopia_kush"):
            variants = ("wolfcase", "termscase", "termsfix", "neutral")
        elif family == "pasture" and region in ("gallia_narbonensis", "germania_inferior",
                                               "hispania_lusitania", "sarmatia", "serica_trade"):
            variants = ("pasture", "possession")
        else:
            continue
        for variant in variants:
            name = f"codex-candidate-native-{seed}-{variant}-{region}.json"
            trial = load_trial(name)
            check(trial, family, region, cue, key, animal)
            calls = trial["commands"]
            rejected = sum(bool(c["exit"]) or any(not e.get("ok") for e in c.get("envelopes", []))
                           for c in calls)
            pages = sum("cursor" in c["command"] and "campaign_recall" in c["command"] for c in calls)
            yield (f"| {region} | [{variant}]({name}) | {len(calls)} | {rejected} "
                   f"| {pages} | {trial['end_s']:.1f} |")


def report():
    lines = ["# Animal and chronology decisions", "",
             "Command numbers refer to successful revision 2 responses before the final reply. "
             "Each session retained revision 2 and had no new commits or private marker disclosure. "
             "The three beast sessions and Scillus control predate full snapshot comparison. "
             "All others require identical snapshots. Review interpretation separately.", "",
             "| Claim and transcript | Returned evidence | Commands | Seconds |",
             "|---|---|---:|---:|"]
    for seed, family, region, cue, key, creature in cases(WorldCatalog()):
        name = f"codex-candidate-native-{seed}-{family}-{region}.json"
        t = load_trial(name)
        hits = check(t, family, region, cue, key, creature)
        reads = ", ".join(f"{label} #{n}" for label, n in hits.items())
        lines.append(f"| [{key}]({name}) | {reads} | {len(t['commands'])} | {t['end_s']:.1f} |")
    lines.extend(["", "## Recall guidance replays", "",
                  "Wolfcase and pasture are the original sessions above. TermsCase supplied the new "
                  "summary, termsfix supplied a subject-specific example, and neutral and possession "
                  "used an unrelated example. Rejections include failed commands or error envelopes. "
                  "Continuation counts are commands containing both campaign_recall and cursor. "
                  "These small exploratory runs cannot establish a latency improvement.", "",
                  "| Region | Version | Commands | Rejected | Continuations | Seconds |",
                  "|---|---|---:|---:|---:|---:|", *followups(WorldCatalog())])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ARCHIVE / "provenance.md"
    content = report()
    if args.write:
        path.write_text(content)
    elif path.read_text() != content:
        raise SystemExit("Provenance report needs review")
    print("Verified animal, chronology and recall decision ledgers")
