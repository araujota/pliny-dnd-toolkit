"""Paired synthetic discovery benchmark. Run from the repository root."""

import json
from pathlib import Path
from statistics import median
import sys
import subprocess
import shutil
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.document_operations import (
    ROOT,
    CampaignModeManager,
    read_handlers,
)


def requests(filename="tool_requests.txt"):
    for row in (ROOT / "tests/fixtures" / filename).read_text().splitlines():
        name, *queries = row.split("|")
        for query in queries:
            yield name, query


def evaluate(search, filename="tool_requests.txt"):
    top = found = 0
    misses = []
    times = []
    sizes = []
    for name, query in requests(filename):
        start = perf_counter_ns()
        result = search(query)
        times.append((perf_counter_ns() - start) / 1e6)
        sizes.append(len(json.dumps(result, separators=(",", ":"))))
        names = [x["method"] for x in result.get("tools", result.get("operations", []))]
        top += names[:1] == [name]
        found += name in names[:5]
        if names[:1] != [name]:
            misses.append((query, name, names[:1], name in names[:5]))
    return dict(
        n=len(times),
        first=top,
        five=found,
        median_chars=median(sizes),
        max_chars=max(sizes),
        median_ms=round(median(times), 3),
        p95_ms=round(sorted(times)[int(0.95 * len(times))], 3),
    ), misses


def shell_metrics(root, cid, new):
    # Same subprocess boundary used by a DM. Include JSON decoding and process startup.
    def timed(command, body):
        start = perf_counter_ns()
        response = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/pliny_agent.py"),
                command,
                "--root",
                str(root),
                "--campaign",
                cid,
            ],
            input=json.dumps(body),
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        row = json.loads(response.stdout)
        assert row["ok"] and row["campaign_id"] == cid
        return (perf_counter_ns() - start) / 1e6

    samples = []
    for query in [
        "attack",
        "who knows the prince is disguised",
        "sell equipment",
        "roll dice",
        "read inscription",
    ] * 2:
        samples.append(
            timed(
                "read",
                dict(method="search_tools" if new else "operations", args=[query]),
            )
        )
    out = dict(median_shell_ms=round(median(samples), 2))
    if new:
        combined = []
        separate = []
        for _ in range(10):
            combined.append(
                timed("context", dict(query="guard", guide=dict(intent="attack")))
            )
            separate.append(
                timed("context", dict(query="guard"))
                + timed("read", dict(method="turn_guide", args=["attack"]))
            )
        out.update(
            combined_ms=round(median(combined), 2),
            separate_ms=round(median(separate), 2),
        )
    return out


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for folder in ("campaigns/templates", "data"):
            shutil.copytree(ROOT / folder, root / folder)
        m = CampaignModeManager(root)
        m.create_campaign("Test", starting_region="italia", master_seed=79)
        handlers = read_handlers(m)
        metrics, misses = evaluate(
            handlers.get("search_tools", handlers["operations"]),
            "tool_blind.txt"
            if "--blind" in sys.argv
            else "tool_transfer.txt"
            if "--transfer" in sys.argv
            else "tool_conversation.txt"
            if "--conversation" in sys.argv
            else "tool_requests.txt",
        )
        if "--shell" in sys.argv:
            metrics.update(
                shell_metrics(root, m.active_campaign_id, "search_tools" in handlers)
            )
        print(json.dumps(metrics))
        if "--errors" in sys.argv:
            for query, expected, actual, found in misses:
                print("+" if found else "-", query, expected, actual)
