"""Cross-check every regional brief against live rules, placement and eligibility."""

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))
from dm_engine.actor_factory import ActorFactory
from dm_engine.dossier_review import PLAY_CLASSES
from scripts.validate_rules_data import validate_catalog_reviews

DESIGN = ROOT / "openspec/changes/expand-regional-magic-and-beasts"


def audit():
    factory = ActorFactory(ROOT / "data")
    catalog = factory.world
    policy = factory.player_spell_policy
    matrix = (DESIGN / "class-matrix.md").read_text()
    owners = dict(re.findall(r"^\| (\w) \| (\w+) \| \d+ \|", matrix, re.M))
    sharing = dict(
        re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", matrix.split("| Spell |")[1], re.M)
    )
    claims = json.loads((ROOT / "data/world/regional_evidence.json").read_text())[
        "claims"
    ]
    anchors = {
        c["id"]: c["region_id"] for c in claims if c["classification"] in PLAY_CLASSES
    }
    late = next(c["id"] for c in claims if c["classification"] not in PLAY_CLASSES)
    found = {"spell": set(), "creature": set()}
    pages = (DESIGN / "regional-sheets.md").read_text().split("\n## ")[1:]
    assert len(pages) == 32
    for page in pages:
        region = page.splitlines()[0]
        refs = dict(re.findall(r"^- ([A-E]) \[.+?\]\((https://\S+)\) ", page, re.M))
        foreign = next(cid for cid, home in anchors.items() if home != region)
        for kind in found:
            records = catalog.regional_content(region, kind, evidence_year=79)
            field = "display_name" if kind == "spell" else "name_en"
            ids = {r["definition"].get(field): r for r in records}
            if kind == "spell":
                briefs = re.findall(r"^- ([A-E]) ([A-Z])(\d) (.+?) — ", page, re.M)
                assert len(briefs) == 3
            else:
                briefs = [
                    (letter, None, None, name)
                    for letter, name in re.findall(
                        r"^- ([A-E]) (.+?) — ", page.split("### Spells")[0], re.M
                    )
                ]
                assert len(briefs) == 2
            for source, code, tier, name in briefs:
                row = ids[name]
                key = row["id"]
                assert key not in found[kind] and row["evidence"], (region, key)
                found[kind].add(key)
                definition = catalog.lookup(kind, key)
                if kind == "spell":
                    allowed = {owners[code]}
                    if name in sharing:
                        allowed.update(
                            owners.get(x, x) for x in sharing[name].split(", ")
                        )
                    actual = {
                        cls
                        for cls, entries in policy["classes"].items()
                        if key in entries
                    }
                    actual.update(
                        f"{cls}/{sub}"
                        for cls, subs in policy["subclasses"].items()
                        for sub, entries in subs.items()
                        if key in entries
                    )
                    assert actual == allowed and definition["level"] == int(tier), (
                        name,
                        actual,
                        allowed,
                    )
                    assert refs[source] in definition["pliny_refs"]
                else:
                    assert (
                        definition["region_ids"] == [region]
                        and refs[source] in definition["source_refs"]
                    )
                    for alias in definition["aliases"]:
                        assert [
                            r["id"]
                            for r in catalog.regional_content(
                                region, kind, creature_ids=[alias]
                            )
                        ] == [key]
                for invalid in (late, foreign, "missing-source"):
                    pack = {
                        "catalog_reviews": {
                            kind: {
                                key: dict(
                                    evidence_ids=[invalid], evidence_limit="control"
                                )
                            }
                        }
                    }
                    errors = []
                    validate_catalog_reviews(region, pack, catalog, anchors, errors)
                    assert errors == [
                        f"Invalid regional review {region}/{kind}/{key}"
                    ], errors
            try:
                catalog.regional_content(region, kind, evidence_year=80)
            except ValueError:
                pass
            else:
                raise AssertionError("Unsupported year accepted")
    return {kind: len(keys) for kind, keys in found.items()}


if __name__ == "__main__":
    print(audit())
