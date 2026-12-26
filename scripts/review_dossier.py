"""Print one proposed paragraph review without granting approval or changing data."""
import argparse
import json
from pathlib import Path

from dm_engine.dossier_review import FIELDS, fingerprint

WORLD = Path(__file__).resolve().parents[1] / "data/world"


def inspect_field(region, field, world=WORLD):
    evidence = json.loads((world / "regional_evidence.json").read_text())
    dossier = json.loads((world / "research_bible.json").read_text())["regions_79"][region]
    review = evidence["paragraph_reviews"][region][field]
    rows = {c["id"]: c for c in evidence["claims"] if c["region_id"] == region
            and c["as_of_year"] == dossier["as_of_year"]}
    selected = [rows[key] for key in review["claims"]]
    digest = fingerprint(dossier[field], selected, review["limit"])
    return dict(region=region, year=dossier["as_of_year"], field=field, text=dossier[field],
                sources=selected, limit=review["limit"], recorded=review["sha256"],
                proposed=digest, unchanged=digest == review["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region")
    parser.add_argument("field", choices=FIELDS)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_field(args.region, args.field), indent=2, ensure_ascii=False))
    except KeyError as exc:
        parser.error(f"Missing region, mapping or local evidence record {exc}")
