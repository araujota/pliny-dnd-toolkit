"""Rebuild the 79 CE coverage ledger using the agent-facing catalog queries."""
import argparse
import json
from pathlib import Path
from collections import Counter

from dm_engine.world_catalog import WorldCatalog
from dm_engine.wild_shape import category

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "openspec/changes/improve-dm-readiness/region-ledger.md"


def audit():
    catalog = WorldCatalog(ROOT / "data")
    rules = json.loads((ROOT / "data/rules/wild_shape.json").read_text())
    routes = json.loads((ROOT / "data/world/routes.json").read_text())
    counts = Counter()
    stock = Counter()
    patron_reviews = Counter()
    treasure_reviews = Counter()
    creature_reviews = Counter()
    rows = []
    coverage = []
    reviewed_fields = 0
    for region in sorted(catalog.ids("region")):
        dossier = catalog.region_bible(region)
        if dossier["as_of_year"] != 79:
            raise ValueError(region)
        locations, cultures, factions, patrons, goods, magic, creatures = (
            catalog.regional_content(region, kind) for kind in
            ("location", "people", "faction", "patron", "item", "magic_item", "creature"))
        dated_creatures = catalog.regional_content(region, "creature", evidence_year=79)
        if [c["id"] for c in dated_creatures] != [c["id"] for c in creatures]:
            raise ValueError(f"Creature evidence changed eligibility in {region}")
        for entry in dated_creatures:
            for field, ids_field in (("evidence", "evidence_ids"), ("fauna_evidence", "fauna_evidence_ids")):
                if [claim["id"] for claim in entry[field]] != entry.get(ids_field, []):
                    raise ValueError(f"Unresolved {field} for {region}/{entry['id']}")
            if entry["evidence"]:
                creature_reviews["linked"] += 1
            elif entry["fauna_evidence"]:
                creature_reviews["fauna"] += 1
            else:
                creature_reviews["unlinked"] += 1
        ids = {place["id"] for place in locations}
        departures = [k for k, route in routes.items() if ids.intersection(route["endpoints"])]
        ordinary = [c["creature_id"] for c in catalog.region_creatures(region, include_speculative=True)
                    if category(rules,c["creature_id"],c["definition"])=="ordinary"]
        issues = []
        unlinked = []
        for patron in patrons:
            default = "linked" if patron.get("evidence_ids") else "unreviewed"
            patron_reviews[patron.get("patron_basis", default)] += 1
        for item in magic:
            basis = item.get("magic_basis", "linked" if item.get("evidence_ids") else "unreviewed")
            treasure_reviews[basis] += 1
        stock.update(row["stock_basis"] for row in goods)
        supplies = [row["id"] for row in goods if row["stock_basis"] == "game supply"]
        for kind, records in (("people", cultures), ("patron", patrons), ("item", goods),
                              ("magic", magic), ("creature", creatures)):
            for record in records:
                if kind == "item" and record["id"] in supplies:
                    continue
                definition = record["definition"]
                if record.get("patron_basis") == "comparison only" or record.get("magic_basis") == "comparison only":
                    continue
                if not record.get("fauna_evidence_ids") and not record.get("evidence_ids") and not definition.get("evidence_ids") and not definition.get("evidence_status", "").startswith("invented"):
                    unlinked.append(f"{kind}/{record.get('id', record.get('creature_id'))}")
        if unlinked:
            issues.append("sources")
        if len(ordinary)<2:
            issues.append("fauna")
        if not departures:
            issues.append("route")
        if any("(later)" in ref for ref in dossier["source_refs"]):
            issues.append("late")
        for label,values in zip(("places","people","voices","beliefs","goods","magic","encounters"),
                                (locations,cultures,factions,patrons,goods,magic,creatures)):
            if not values:
                issues.append(label)
        counts.update(issues)
        totals = " | ".join(str(len(x)) for x in (locations,cultures,factions,patrons,goods,magic,creatures,ordinary))
        table_row = f"| {region} | {totals} | {', '.join(departures) or '—'} | {', '.join(issues)} |"
        detail = [f"### {region}", ""]
        for creature in creatures:
            if creature.get("fauna_evidence_ids"):
                detail.append(f"- Animal testimony `{creature['id']}` · " + ", ".join(creature["fauna_evidence_ids"]) + ".")
        if supplies:
            detail.append("- Ordinary game supplies with no local origin claim · " + ", ".join(supplies) + ".")
        for kind, entries in dossier.get("catalog_reviews", {}).items():
            for key, review in entries.items():
                label = review.get("patron_basis") or review.get("magic_basis") or ("Provenance caution" if review.get("caution_only") else "Reviewed")
                detail.append(f"- {label} `{kind}/{key}` · {', '.join(review.get('evidence_ids') or review['comparison_ids'])}. "
                              f"{review['evidence_limit']}")
        for entry in locations:
            place = entry["definition"]
            keys = place.get("evidence_ids", [])
            support = ", ".join(keys) if keys else place["evidence_status"]
            detail.append(f"- {place['name']} (`{entry['id']}`) · {support}.")
        for faction in factions:
            group = faction["definition"]
            detail.append(f"- **{group['name']}** — {group['goal']}")
        for key in departures:
            route = routes[key]
            anchors = " ↔ ".join(route["endpoints"])
            detail.append(f"- `{key}` · {anchors}. [{route['source']}]({route['url']}). {route['uncertainty']}")
        evidence = catalog.regional_evidence(region, year=79, include_comparisons=True)
        coverage.append(len(evidence))
        links = {}
        for row in evidence:
            for field in row.get("dossier_links", {}):
                links.setdefault(field, []).append(row["id"])
        reviewed_fields += len(links)
        for field, keys in sorted(links.items()):
            detail.append(f"- Reviewed `{field}` · {', '.join(keys)}")
        for claim in evidence:
            detail.append(f"- `{claim['id']}` · [{claim['author']}, {claim['passage']}]({claim['url']}). "
                          f"**{claim['classification']}**. {claim['detail']} {claim['uncertainty']} Fictional viewpoint — {claim['fictional_viewpoint']}")
        for claim in catalog.fauna_evidence(region, year=79):
            detail.append(f"- `{claim['id']}` · [{claim['author']}, {claim['passage']}]({claim['url']}). "
                          f"{claim['detail']} {claim['uncertainty']}")
        if unlinked:
            detail.append("- Linked catalog records needing structured review · " + ", ".join(unlinked) + ".")
        detail.append(f"- Remaining dossier leads include {' · '.join(dossier['source_refs'])}.")
        rows.append((table_row, "\n".join(detail)))
    summary = ", ".join(f"{k} ({v})" for k,v in sorted(counts.items()))
    return "\n".join([
        "# Regional play audit for 79 CE","",
        "Player intent — Find a local contact, identify a belief or trade good, encounter wildlife and travel onward.",
        "Run `uv run python scripts/audit_regional_play.py` to compare the ledger with the live catalog. Use `--write` after reviewing changes.",
        "Counts measure reachable entries per region. Voices are fictional factions and their playable goals. Beliefs count patron links. Encounters use the default creature query. Ordinary fauna include speculative candidates before class and movement restrictions.",
        f"Patrons — {patron_reviews['linked']} with historical or literary links, "
        f"{patron_reviews['fictional figure']} fictional figures with contextual links, "
        f"{patron_reviews['comparison only']} with later or undated comparisons only, "
        f"{patron_reviews['unreviewed']} unreviewed.",
        f"Enchanted listings — {sum(treasure_reviews.values())} total, "
        f"{treasure_reviews['linked']} with scoped evidence, "
        f"{treasure_reviews['comparison only']} with only undated or later comparisons, "
        f"{treasure_reviews['unreviewed']} unreviewed. No linkage authenticates an enchantment.",
        f"Stock listings — {sum(stock.values())} total, {stock['game supply']} ordinary game supplies, "
        f"{stock['reviewed association']} reviewed associations, {stock['provenance caution']} provenance cautions and "
        f"{stock['unverified association']} unverified associations. Shared goods count once per region.",
        f"Creature listings — {sum(creature_reviews.values())} total, {creature_reviews['linked']} with scoped reports, "
        f"{creature_reviews['fauna']} with fauna evidence only, {creature_reviews['unlinked']} without dated evidence. "
        "A report may establish only a setting or a limit on the story. No lookup proves a party sighting.",
        f"Reviewed passages and objects — {sum(coverage)} across {sum(bool(n) for n in coverage)} of {len(rows)} regions. Each supports only its stated claim.",
        f"Dossier paragraphs linked to reviewed evidence — {reviewed_fields} of {3 * len(rows)}. Untagged paragraphs remain research leads.",
        "",f"Open exceptions by region count — {summary}.",
        "The sources flag identifies catalog records needing review. Comparison-only patrons and enchanted objects have no affirmative 79 CE support. Fictional figures use sources for context only. Ordinary game supplies are listed separately and have no verified provenance. Some have separate manual reviews or fauna references. See the list for each region. Late marks explicitly dated later testimony. Check other citations for date as well. Fauna marks fewer than two ordinary species. Route marks no authored departure. Keep unverified historical detail out of factual narration. Resolve retrieval failures before adding records.",
        "","| Region | Places | Peoples | Voices | Beliefs | Goods | Magic | Encounters | Ordinary | Departures | Exceptions |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
        *(row for row,_ in rows),"","## Local stakes and source leads","",
        "Reviewer — Codex. Route IDs identify adaptations for 79 CE. Read each source as evidence for the stated location or corridor only. Travel times, access, hazards and dialogue are fictional. See fauna_evidence.json for dated animal associations and claim-review.md for individual historical readings.","",
        "\n\n".join(detail for _,detail in rows),""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    result = audit()
    if parser.parse_args().write:
        REPORT.write_text(result)
    elif REPORT.read_text()!=result:
        raise SystemExit("Regional audit drift")
