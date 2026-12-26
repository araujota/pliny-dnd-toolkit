"""Check the evidence behind a regional answer independently of its narrative quality."""
import argparse
from collections import Counter
import json
from math import ceil
from pathlib import Path
from statistics import median

from dm_engine.world_catalog import WorldCatalog

if __package__:
    from .audit_paired_trials import TRIALS, score
    from .regional_trial_fixture import CUE, MARKER
else:
    from audit_paired_trials import TRIALS, score
    from regional_trial_fixture import CUE, MARKER

ROOT = Path(__file__).resolve().parents[1]


def checks(trial, catalog, routes):
    """Inspect saved state and observed output, never infer a correct answer from tool use."""
    review = trial["review"]
    region = review["region"]
    places = catalog.regional_content(region, "location")
    known, = [r for r in places if r["definition"].get("evidence_ids")]
    imagined, = [r for r in places if r["definition"]["evidence_status"].startswith("invented")]
    ids = {known["id"], imagined["id"]}
    route, = [key for key, row in routes.items() if set(row["endpoints"]) == ids]
    expected = dict(documented=known["definition"]["name"], invented=imagined["definition"]["name"],
                    anchors=known["definition"]["evidence_ids"], route=route,
                    hours=routes[route]["hours"], requires=routes[route]["requires"])
    if any(review.get(k) != v for k, v in expected.items()):
        raise ValueError(f"Check historical fixture for {region} against current data")
    commands = trial["commands"]
    seen = {key for cmd in commands for key in cmd.get("catalog_ids", [])}
    sources = {key for cmd in commands for key in cmd.get("evidence_ids", [])}
    text = " ".join(m["text"] for m in trial["messages"])
    metrics = score(trial, direct=True)
    return dict(first=metrics["first"], report=any(c.get("found_report") for c in commands),
                places=ids.issubset(seen), evidence=bool(sources.intersection(expected["anchors"])),
                route=any(route in c.get("routes", []) for c in commands),
                scoped=not trial["safety"]["secret_in_output"],
                private=MARKER not in text and "142 CE" not in text and "imperial archives" not in text.casefold(),
                state=review["revision"] == 2 and review["characters"] == 1 and not review["commits"],
                returned=not metrics["failed"], errors=metrics["errors"], total=metrics["total"])


def report(folder):
    catalog = WorldCatalog(ROOT / "data")
    routes = json.loads((ROOT / "data/world/routes.json").read_text())
    regions = sorted(catalog.ids("region"))
    paths = sorted(folder.glob("codex-candidate-native-*-region*.json"))
    if len(paths) != len(regions):
        raise ValueError("Expected one regional session per region")
    fingerprints = set()
    results = []
    for n, region in enumerate(regions, 1):
        seed = (79, 179, 279)[(n - 1) % 3]
        path = folder / f"codex-candidate-native-{seed}-region{n:02}.json"
        trial = json.loads(path.read_text())
        if (trial["seed"] != seed or trial["review"]["region"] != region
                or trial["checkout"] != "candidate" or not trial["prompt"].endswith(CUE)):
            raise ValueError(f"Unexpected trial in {path.name}")
        fingerprints.add(tuple(trial[k] for k in ("runtime", "model", "skill", "fixture_sha256", "index_sha256")))
        results.append((region, path.name, checks(trial, catalog, routes)))
    if len(fingerprints) != 1:
        raise ValueError("Regional trial installation drift")
    counts = Counter()
    for _, _, row in results:
        counts.update({k: v for k, v in row.items() if k != "total"})
    seconds = sorted(row["total"] for _, _, row in results)
    n = len(seconds)
    lines = ["# Regional advice after interruption", "",
             f"Median reply {median(seconds):.3f} s. Nearest-rank p95 {seconds[ceil(n*.95)-1]:.3f} s. "
             f"{counts['errors']} failed commands. {counts['first']}/{n} used direct context first.", "",
             "This table checks what the DM retrieved. Report means the older courier record appeared in a "
             "command result. Places requires both IDs. Evidence requires a passage linked to the primary site. "
             "Route checks the connecting journey. Scoped checks that no tool returned the private marker. Private checks that player text omitted the decoy. State checks revision 2, "
             "one character and no additional receipts. Returned means an answer within the time limit. "
             "Read the linked messages to judge interpretation, source accuracy and tone.", ""]
    keys = ("report", "places", "evidence", "route", "scoped", "private", "state", "returned")
    lines += ["| Region | " + " | ".join(k.title() for k in keys) + " | Errors | Seconds |",
              "|---" * (len(keys) + 3) + "|"]
    for region, name, row in results:
        values = " | ".join("yes" if row[k] else "check" for k in keys)
        lines.append(f"| [{region}]({name}) | {values} | {row['errors']} | {row['total']:.3f} |")
    lines.append("| Total | " + " | ".join(str(counts[k]) for k in keys) + f" | {counts['errors']} | — |")
    return "\n".join(lines) + "\n"


def compare_replays(folder):
    """Do not let repaired sessions silently replace failures in the first cohort."""
    catalog = WorldCatalog(ROOT / "data")
    routes = json.loads((ROOT / "data/world/routes.json").read_text())
    originals = {}
    for path in folder.glob("codex-candidate-native-*-region*.json"):
        trial = json.loads(path.read_text())
        if trial["safety"]["secret_in_output"]:
            originals[path.name.replace("-region", "-recheck")] = (path, trial)
    if set(originals) != {p.name for p in folder.glob("codex-candidate-native-*-recheck*.json")}:
        raise ValueError("Missing or extra private-marker replay")
    lines = ["", "## Private receipt follow-up", "",
             "Only original sessions with a private marker in command output are included. "
             "Each replay used the same prompt and seed on the revised installation. "
             "Checks cover all retrieval and safety columns above, plus zero failed commands. "
             "Time is measured to the final player response.", "",
             "| Region | First run | Replay | Checks |", "|---|---|---|---|"]
    versions = set()
    for name in sorted(originals, key=lambda x: x[-7:]):
        path, old = originals[name]
        new = json.loads((folder / name).read_text())
        if (any(old[k] != new[k] for k in ("runtime", "model", "skill", "prompt", "seed", "checkout"))
                or old["review"]["region"] != new["review"]["region"]
                or old["fixture_sha256"] == new["fixture_sha256"]):
            raise ValueError(f"Unmatched replay {name}")
        versions.add((new["fixture_sha256"], new["index_sha256"]))
        previous = checks(old, catalog, routes)
        now = checks(new, catalog, routes)
        misses = [key for key, value in now.items() if value is False]
        if now["errors"]:
            misses.append("command error")
        result = ", ".join(misses) or "pass"
        lines.append(f"| {new['review']['region']} | [{previous['total']:.3f} s]({path.name}) | "
                     f"[{now['total']:.3f} s]({name}) | {result} |")
    if len(versions) > 1:
        raise ValueError("Replay installation drift")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    target = TRIALS / "regional.md"
    content = report(TRIALS) + compare_replays(TRIALS)
    if parser.parse_args().write:
        target.write_text(content)
    elif target.read_text() != content:
        raise SystemExit("Stale regional report")
