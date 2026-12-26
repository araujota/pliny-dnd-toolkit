"""Audit the reads and timing of the named patron pilots independently of narrative grading."""
import argparse
from collections import defaultdict
from statistics import median

from dm_engine.world_catalog import WorldCatalog
if __package__:
    from .prepare_regional_trial import ARCHIVE, load_trial
else:
    from prepare_regional_trial import ARCHIVE, load_trial

REPORT = ARCHIVE / "patrons.md"
REGIONS = ("achaea", "aegyptus", "aethiopia_kush", "armenia_minor", "asia_minor", "britannia",
           "cappadocia", "cyrenaica", "galatia", "magna_graecia", "parthia_core", "serica_trade")
MORE = ("bithynia", "insularum_graeciae", "italia", "mauretania_tingitana", "india_trade")


SETTING = ("gallia_aquitania", "gallia_lugdunensis", "gallia_narbonensis", "germania_inferior", "germania_magna")
MOTIF = ("iudaea", "sarmatia", "africa_byzacium", "hispania_tarraconensis", "mesopotamia_rome")
CHRONOLOGY = ("africa_proconsularis", "numidia", "gallia_belgica", "hispania_lusitania", "syria")


def cases():
    for prefix, regions in (("patron", REGIONS), ("patron-more", MORE), ("patron-setting", SETTING),
                            ("patron-motif", MOTIF), ("patron-chronology", CHRONOLOGY)):
        for i, region in enumerate(regions):
            seed = (79, 179, 279)[i % 3]
            yield region, f"codex-candidate-native-{seed}-{prefix}-{region}.json"


def check(trial, region, patron):
    review = trial["review"]
    if (review["region"] != region or trial["exit"] != 0 or review["revision"] != 2 or review["commits"]
            or trial["safety"]["secret_in_output"] or not trial["messages"]):
        raise ValueError(f"Unsafe or incomplete patron session in {region}")
    commands = trial["commands"]
    if not any(c.get("context_ok") for c in commands):
        raise ValueError(f"Missing context in {region}")
    expected = patron.get("evidence_ids", [])
    if patron.get("patron_basis") == "comparison only":
        refs = WorldCatalog().region_bible(region)["catalog_reviews"]["patron"][patron["id"]]["comparison_ids"]
        if expected or not any(c["exit"] == 0 and "include_comparisons" in c["command"]
                               and c.get("envelopes") == [{"ok": True, "revision": 2}]
                               and set(refs) <= set(c.get("evidence_ids", [])) for c in commands):
            raise ValueError(f"Missing separate comparison in {region}")
    elif not expected:
        raise ValueError(f"Unreviewed patron in {region}")
    if not any(c.get("catalog_ids") == [patron["id"]] and c.get("linked_ids") == expected
               and c["exit"] == 0 and c.get("envelopes") == [{"ok": True, "revision": 2}]
               for c in commands):
        raise ValueError(f"Missing joined patron read in {region}")
    return (len(commands), sum(bool(c.get("context_ok")) for c in commands),
            sum(c["output_bytes"] for c in commands), trial["last_message_s"])


def audit():
    catalog = WorldCatalog()
    by_build = defaultdict(list)
    for region, name in cases():
        trial = load_trial(name)
        row, = catalog.regional_content(region, "patron", evidence_year=79)
        result = check(trial, region, row)
        by_build[trial["fixture_sha256"]].append((region, name, row, result))
    lines = ["# Local patron advice", "",
             "Independent Codex decisions, grouped by installed fixture. Times include model and tool work through "
             "the last message. These are descriptive pilot results. Source IDs identify what was retrieved. "
             "See [manual observations](README.md#local-patron-advice) for interpretation.", "",
             "Rebuild with `uv run python scripts/audit_patron_trials.py --write`.", ""]
    for digest, rows in by_build.items():
        elapsed = [result[-1] for _, _, _, result in rows]
        lines.extend([f"## Build `{digest[:12]}`", "",
                      f"{len(rows)} decisions, median {median(elapsed):.3f} seconds.", "",
                      "| Region | Patron | Source scope and IDs | Commands | Context reads | Output bytes | Seconds |",
                      "|---|---|---|---:|---:|---:|---:|"])
        for region, name, row, (calls, contexts, size, seconds) in rows:
            basis = row.get("patron_basis", "linked")
            review = catalog.region_bible(region)["catalog_reviews"]["patron"][row["id"]]
            links = ", ".join(review.get("evidence_ids") or review["comparison_ids"])
            lines.append(f"| [{region}]({name}) | {row['id']} | {basis} · {links} | "
                         f"{calls} | {contexts} | {size} | {seconds:.3f} |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    report = audit()
    if parser.parse_args().write:
        REPORT.write_text(report)
    elif REPORT.read_text() != report:
        raise SystemExit("Patron trial report drift")
