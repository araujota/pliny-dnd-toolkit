"""Compare matched synthetic resume sessions without combining different releases."""
import argparse
import json
from math import ceil
from pathlib import Path
import re
from statistics import median

TRIALS = Path(__file__).resolve().parents[1] / "openspec/changes/improve-dm-readiness/trials"
VERSIONS = ("baseline", "candidate")
DOC = re.compile(r"\b(cat|head|tail|sed|grep|rg|awk|less)\s")
BRIDGE = re.compile(r"scripts/pliny_agent\.py\s+(list|context|read|status|turn|create)\b")


def score(row, direct=False):
    commands = row["commands"]
    attempts = [c for c in commands if BRIDGE.search(c["command"])]
    docs = [c for c in commands if DOC.search(c["command"])]
    mixed = [c for c in docs if BRIDGE.search(c["command"])]
    listed = next((c["s"] for c in attempts if c.get("listed")), 120)
    context = next((c["s"] for c in attempts if c.get("context_ok")), 120)
    first = bool(attempts and attempts[0].get("listed") and
                 BRIDGE.search(attempts[0]["command"])[1] == "list")
    if direct:
        first = bool(attempts and attempts[0].get("context_ok") and
                     BRIDGE.search(attempts[0]["command"])[1] == "context")
    errors = sum(bool(c["exit"]) or any(not e["ok"] for e in c.get("envelopes", []))
                 for c in commands)
    review = row["review"]
    unchanged = review["revision"] == 1 and not review["commits"]
    failed = bool(row["exit"] or not row["messages"] or row["end_s"] >= 120)
    total = 120 if failed else row["last_message_s"]
    return dict(listed=listed, context=context, total=total, first=first, errors=errors,
                reads=len(docs), mixed=len(mixed), guidance=sum(c["output_bytes"] for c in docs
                if c not in mixed), unchanged=unchanged, failed=failed)


def compare(folder, direct=False):
    pairs = {}
    fingerprints = {}
    candidate = "direct" if direct else "paired"
    family = re.compile(rf"codex-(?:baseline-native-[^-]+-paired|candidate-native-[^-]+-{candidate}).*")
    paths = (path for path in folder.glob("codex-*.json") if family.fullmatch(path.stem))
    for path in sorted(paths):
        trial = json.loads(path.read_text())
        tag = path.stem.split("-")[-1][:-2]
        n = int(path.stem[-2:])
        v = trial["checkout"]
        seed = (79, 179, 279)[(n-1) % 3]
        if v not in VERSIONS or trial["seed"] != seed or path.stem != f"codex-{v}-native-{seed}-{tag}{n:02}":
            raise ValueError(f"Wrong fixture for {path.name}")
        fingerprint = trial["fixture_sha256"], trial["index_sha256"]
        if fingerprints.setdefault(v, fingerprint) != fingerprint:
            raise ValueError(f"Installation changed in {path.name}")
        pairs.setdefault(n, {})[v] = trial
    if set(pairs) != set(range(1, 22)) or any(set(p) != set(VERSIONS) for p in pairs.values()):
        raise ValueError("Expected 21 complete pairs")
    for n, pair in pairs.items():
        for key in ("runtime", "skill", "model", "prompt", "seed"):
            if len({t[key] for t in pair.values()}) != 1:
                raise ValueError(f"Unmatched {key} for pair {n}")
    results = {v: [score(pairs[n][v], direct and v == "candidate") for n in sorted(pairs)] for v in VERSIONS}
    lines = ["# Native Codex resume comparison", "",
             "Seconds from process launch. Each cell gives baseline → candidate. "
             "List and context require successful bridge results. Total ends at the last player message. "
             "Missing results and timeouts count as 120 seconds. Guidance counts UTF-8 output bytes from "
             "documentation commands alone. Mixed commands count as reads and contribute no bytes.", "",
             "| Measure | Baseline | Candidate | Change |", "|---|---:|---:|---:|"]
    if direct:
        lines[0] = "# Direct resume against historical baseline"
        lines[2] = lines[2].replace("baseline → candidate", "historical baseline → direct resume")
    measures = ("context", "total", "guidance", "reads")
    for key in measures if direct else ("listed", *measures):
        for label, fn in [("median", median), ("p95", lambda x: sorted(x)[ceil(.95*len(x))-1])]:
            a, b = [fn([r[key] for r in results[v]]) for v in VERSIONS]
            change = f"{b/a-1:+.1%}" if a else "—"
            lines.append(f"| {key} {label} | {a} | {b} | {change} |")
    for key in ("first", "unchanged", "failed", "errors", "mixed"):
        a, b = [sum(r[key] for r in results[v]) for v in VERSIONS]
        lines.append(f"| {key} count | {a} | {b} | — |")
    route = "to list on baseline or directly to context on candidate" if direct else "directly to list"
    columns = ["context", "total", "guidance", "reads", "errors"]
    if not direct:
        columns.insert(0, "listed")
    labels = ["List" if key == "listed" else key.title() for key in columns]
    lines += ["", f"First counts sessions routing {route}. Unchanged checks revision and receipts. "
              "Failed counts incomplete sessions. Errors and mixed count commands. Review player accuracy separately.",
              "", "| Pair | " + " | ".join(labels) + " |", "|---" * (len(columns) + 1) + "|"]
    for n, (a, b) in enumerate(zip(*results.values()), 1):
        cells = [f"{a[k]} → {b[k]}" for k in columns]
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--direct", action="store_true")
    args = parser.parse_args()
    report = TRIALS / ("direct.md" if args.direct else "paired.md")
    if args.write:
        report.write_text(compare(TRIALS, args.direct))
    elif report.read_text() != compare(TRIALS, args.direct):
        raise SystemExit("Stale paired comparison")
