"""Link every specialty item to a resumed synthetic market decision."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from dm_engine.world_catalog import WorldCatalog

ROOT = Path(__file__).resolve().parents[1]
TRIALS = ROOT / "openspec/changes/improve-dm-readiness/trials"
REPORT = TRIALS / "stock.md"


def quoted_prices(answer):
    amounts = re.findall(r"(?<![\w,.])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:cp\b|copper pieces\b)", answer, re.I)
    return [int(amount.replace(",", "")) for amount in amounts]


def supports(trial, region, row):
    review = trial.get("review", {})
    if (trial.get("exit") != 0 or review.get("region") != region or review.get("revision") != 2
            or review.get("commits") != [] or trial.get("safety", {}).get("secret_in_output") is not False
            or not trial.get("messages") or not row.get("evidence_ids")):
        return False
    reads = [c for c in trial["commands"] if c.get("exit") == 0]
    goods = {key for c in reads for key in c.get("catalog_ids", [])}
    sources = {key for c in reads for field in ("linked_ids", "evidence_ids") for key in c.get(field, [])}
    prices = quoted_prices(trial["messages"][-1]["text"])
    return (row["id"] in goods and set(row["evidence_ids"]) <= sources
            and row["definition"]["value_cp"] in prices)


REVIEWED_LABELS = {
    "olive_oil": "loose olive oil (one flask)",
    "cinnabar_pigment": "sealed cinnabar pigment lot",
    "wine_amphora": "wine amphora",
}


def reviewed_quote(path, region, row, binding):
    """Verify the exact reviewed span, including ties between equally priced goods."""
    raw = path.read_bytes()
    if (binding["trace"] != path.name or hashlib.sha256(raw).hexdigest() != binding["sha256"]):
        raise ValueError(f"Review changed trace for {region}/{row['id']}")
    trial = json.loads(raw)
    if not supports(trial, region, row) or trial["end_s"] >= 120:
        return False
    final = trial["messages"][-1]
    excerpt = binding["excerpt"]
    labels = (row["definition"]["display_name"], REVIEWED_LABELS.get(row["id"]))
    if (excerpt not in final["text"] or not any(label and label.casefold() in excerpt.casefold()
                                                 for label in labels)
            or quoted_prices(excerpt) != [row["definition"]["value_cp"]]):
        return False
    reads = [c for c in trial["commands"] if c["s"] <= final["s"] and c["exit"] == 0
             and c.get("envelopes") and all(e.get("ok") and e.get("revision") == 2
                                            for e in c["envelopes"])]
    return supports(dict(trial, commands=reads), region, row)


def audit():
    catalog = WorldCatalog(ROOT / "data")
    bindings = json.loads((TRIALS.parent / "stock-answers.json").read_text())
    rows = []
    gaps = 0
    for region in sorted(catalog.ids("region")):
        for row in catalog.regional_content(region, "item", evidence_year=79):
            if row["stock_basis"] == "game supply":
                continue
            binding = bindings.pop(region + "/" + row["id"])
            path = TRIALS / binding["trace"]
            matches = [path.name] if reviewed_quote(path, region, row, binding) else []
            if not matches:
                gaps += 1
            links = ", ".join(f"[{i}]({name})" for i, name in enumerate(matches, 1)) or "Missing"
            keys = ", ".join(row.get("evidence_ids", []))
            rows.append(f"| {region} | {row['id']} | {row['definition']['value_cp']} | "
                        f"{row['stock_basis']} | {keys} | {links} |")
    if bindings:
        raise ValueError("Stale reviewed listings")
    return "\n".join([
        "# Specialty goods in live merchant decisions", "",
        f"{len(rows) - gaps} of {len(rows)} listings have matching evidence. Ordinary supplies are excluded.", "",
        "Regenerate with `uv run python scripts/audit_stock_trials.py --write`. Each link points to one "
        "completed session in the same region with revision 2, no new commit or marker exposure, "
        "successful revision 2 reads containing the item and all source IDs before the answer, "
        "and a [reviewed item and price excerpt](../stock-answers.json) in the final message.",
        "The reviewer matched each named object to its price, including ties. The audit checks the "
        "archived transcript digest and exact excerpt. Historical interpretation still requires "
        "[separate review](README.md). "
        "Multiple rows can refer to the same decision. Builds vary.", "",
        "| Region | Item | cp | Basis | Sources | Trials |", "|---|---|---:|---|---|---|", *rows, ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    result = audit()
    if parser.parse_args().write:
        REPORT.write_text(result)
    elif REPORT.read_text() != result:
        raise SystemExit("Stock trial ledger drift")
