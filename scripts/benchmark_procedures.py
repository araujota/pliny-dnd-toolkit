"""Evaluate section routing, reference coverage and delivery without a campaign."""

from pathlib import Path
import sys
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dm_engine.procedures import ROWS, procedures, sections, fetch, route  # noqa: E402


def measure(path, search=None):
    first = five = full = total = mandatory = 0
    misses = []
    for line in path.read_text().splitlines():
        expected, mode, query = line.split("|")
        assert expected in ROWS
        total += 1
        matches = search(query)["tools"] if search and mode != "guest" else []
        data = procedures(
            query, mode=mode, budget=6000, methods=[r["method"] for r in matches]
        )
        ranked = data["ranked"]
        first += ranked[:1] == [expected]
        five += expected in ranked
        if ranked[:1] != [expected]:
            misses.append([query, expected, ranked])
        received = {r["id"] for r in data["sections"]}
        needed = {"voice", "footer"} | ({mode} if mode != "solo" else set())
        mandatory += needed <= received and set(data["required"]) <= received
        # Count full multi-section texts containing anything beyond the
        # expected task, mandatory sections and their prerequisites.
        selected = {expected, *ROWS[expected]["requires"], *data["required"]}
        for doc in {row["file"] for row in data["sections"]}:
            file_ids = {k for k, row in ROWS.items() if row["file"] == doc}
            if len(file_ids) > 1 and file_ids <= received and file_ids - selected:
                full += 1
                break
    return dict(
        total=total,
        first=first,
        five=five,
        mandatory=mandatory,
        unnecessary_full=full,
        errors=misses,
    )


def coverage():
    for uid, row in ROWS.items():
        assert fetch(uid)["body"]
        assert route(uid, mode=row["modes"][0])["ranked"][0] == uid
    for file in {row["file"] for row in ROWS.values()}:
        actual = {
            fetch(uid)["title"] for uid, row in ROWS.items() if row["file"] == file
        }
        assert actual == {
            k
            for k, v in sections(file).items()
            if len("\n".join(v).strip().splitlines()) > 1
        }


def cross_catalog(search):
    """Use only older requests whose expected method has one solo procedure."""
    from scripts.benchmark_tool_delivery import requests

    count = first = five = 0
    missed = []
    for path in sorted((ROOT / "tests/fixtures").glob("tool_*.txt")):
        for name, query in requests(path.name):
            expected = [
                key
                for key, row in ROWS.items()
                if name in row["operations"] and "solo" in row["modes"]
            ]
            if len(expected) != 1:
                continue
            methods = [r["method"] for r in search(query)["tools"]]
            ranked = route(query, methods=methods)["ranked"]
            count += 1
            first += ranked[:1] == expected
            five += expected[0] in ranked
            if expected[0] not in ranked:
                missed.append(query)
    return dict(total=count, first=first, five=five, missed=missed)


def holdout():
    """Replay recorded independent heading selections separately from live ranking."""
    folder = ROOT / "specs/013-dm-procedures"
    cases = (folder / "holdout.txt").read_text().splitlines()
    records = (folder / "reader.txt").read_text().splitlines()
    first = five = delivered = 0
    for case, record in zip(cases, records, strict=True):
        expected, mode, _ = case.split("|")
        choices = record.split()
        first += choices[0] == expected
        five += expected in choices[:5]
        result = procedures(section=choices[0], mode=mode, budget=12000)
        delivered += not result["overflow"] and choices[0] in {
            r["id"] for r in result["sections"]
        }
    return dict(total=len(cases), first=first, five=five, delivered=delivered)


if __name__ == "__main__":
    coverage()
    print("independent reader", holdout())
    print("held-out standalone", measure(ROOT / "specs/013-dm-procedures/holdout.txt"))
    sys.path.insert(0, str(ROOT))
    from scripts.benchmark_tool_delivery import (
        TemporaryDirectory,
        shutil,
        CampaignModeManager,
        read_handlers,
    )

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for folder in ("campaigns/templates", "data"):
            shutil.copytree(ROOT / folder, root / folder)
        manager = CampaignModeManager(root)
        manager.create_campaign(
            "Procedure benchmark", starting_region="italia", master_seed=79
        )
        search = read_handlers(manager)["search_tools"]
        print("cross_catalog", cross_catalog(search))
        print(
            "held-out guided",
            measure(ROOT / "specs/013-dm-procedures/holdout.txt", search),
        )
        for path in sorted((ROOT / "tests/fixtures").glob("procedure_*.txt")):
            print(path.stem, "guided", json.dumps(measure(path, search)))
    for path in sorted((ROOT / "tests/fixtures").glob("procedure_*.txt")):
        print(path.stem, json.dumps(measure(path), ensure_ascii=False))
