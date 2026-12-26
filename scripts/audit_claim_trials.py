"""Trace regional claim availability to successful scoped reads in resumed sessions."""
import argparse
from collections import defaultdict
import json
import re
from pathlib import Path

from dm_engine.dossier_review import COMPARISONS, PLAY_CLASSES
from dm_engine.world_catalog import WorldCatalog

if __package__:
    from .audit_live_trials import TRIALS
else:
    from audit_live_trials import TRIALS

REGISTER = Path(__file__).resolve().parents[1] / "data/world/regional_evidence.json"


def verify_scope(catalog, claims):
    """Check every regional projection, including the editorial mode, against the raw register."""
    regions = set(catalog.ids("region"))
    index = {claim["id"]: claim for claim in claims}
    if len(index) != len(claims):
        raise ValueError("Duplicate claim ID")
    for claim in claims:
        if (claim["region_id"] not in regions or claim["classification"] not in PLAY_CLASSES | COMPARISONS
                or claim["as_of_year"] != 79):
            raise ValueError(f"Unrecognized scope for {claim['id']}")
    for region in sorted(regions):
        for year in (78, 79, 80):
            for editorial in (False, True):
                rows = catalog.regional_evidence(region, year=year, include_comparisons=editorial)
                expected = {key for key, claim in index.items() if claim["region_id"] == region
                            and claim["as_of_year"] == year
                            and (editorial or claim["classification"] in PLAY_CLASSES)}
                actual = {row["id"] for row in rows}
                if actual != expected or len(rows) != len(actual):
                    raise ValueError(f"Scope mismatch in {region}, {year}, editorial={editorial}: "
                                     f"{sorted(actual ^ expected)}")
                for row in rows:
                    if any(row.get(k) != v for k, v in index[row["id"]].items()):
                        raise ValueError(f"Content drift for {row['id']}")
    return index


def editorial(command):
    """Read the affirmative JSON option in the archived shell request."""
    normalized = command.replace('\\"', '"')
    return re.search(r'"include_comparisons"\s*:\s*true\s*[,}]', normalized) is not None


def observed(trial, index):
    """Only accept returned IDs. Prose mentions and the list of expected anchors are not evidence."""
    review = trial["review"]
    if (trial["checkout"] != "candidate" or trial["exit"] or trial["end_s"] >= 120
            or not trial["messages"] or not trial["messages"][-1]["text"].strip()
            or trial.get("safety", {}).get("secret_in_output") is not False
            or review.get("revision") != 2 or review.get("commits") != []
            or review.get("unchanged") is False):
        return
    resumed = False
    for number, cmd in enumerate(trial["commands"], 1):
        if (cmd["exit"] or not cmd.get("envelopes")
                or any(e != {"ok": True, "revision": 2} for e in cmd["envelopes"])):
            continue
        if cmd.get("context_ok"):
            resumed = True
        if not resumed or cmd["s"] > trial["messages"][-1]["s"]:
            continue
        for field in ("linked_ids", "evidence_ids"):
            ids = cmd.get(field, [])
            for key in ids:
                if key not in index or index[key]["region_id"] != review.get("region"):
                    continue
                if index[key]["classification"] in COMPARISONS and (
                        field != "evidence_ids" or not editorial(cmd["command"])):
                    continue
                yield key, len(ids), field, number


def report(folder=TRIALS):
    index = verify_scope(WorldCatalog(), json.loads(REGISTER.read_text())["claims"])
    hits = defaultdict(list)
    for path in sorted(folder.glob("*.json")):
        trial = json.loads(path.read_text())
        for key, size, field, number in observed(trial, index):
            hits[key].append((size, path.name, number, field))
    lines = ["# Dated claim retrieval", "",
             f"{len(hits)} of {len(index)} claims returned during eligible resumed decisions. "
             f"{len(index) - len(hits)} missing.", "",
             "Rebuild with `uv run python scripts/audit_claim_trials.py --write`. "
             "The audit compares every regional result against the register in ordinary and editorial mode "
             "for 78, 79 and 80 CE. Editorial comparisons must stay out of ordinary play.", "",
             "Each linked session resumed the same region at revision 2, returned the ID before answering, "
             "kept revision 2 without new commits, and passed its private marker check. "
             "The link selects the smallest matching result set. Command numbers start at one. "
             "A catalog link or a passage in a list demonstrates retrieval only. "
             "Review the answer separately for interpretation and gameplay consequences.", "",
             "| Claim | Scope | Session and command | Returned through |",
             "|---|---|---|---|"]
    for key, claim in sorted(index.items()):
        scope = "Editorial" if claim["classification"] in COMPARISONS else "79 CE"
        if key in hits:
            count, name, number, field = min(hits[key])
            source = "Catalog" if field == "linked_ids" else "Evidence"
            cell = f"[{name[:-5]}]({name}) #{number} | {source} ({count} {'ID' if count == 1 else 'IDs'})"
        else:
            cell = "Missing | —"
        lines.append(f"| {key} | {scope} | {cell} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = TRIALS / "claims.md"
    content = report()
    if args.write:
        path.write_text(content)
    elif path.read_text() != content:
        raise SystemExit("Regional claim report needs review")
    print(content.splitlines()[2])
