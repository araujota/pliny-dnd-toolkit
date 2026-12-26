"""Verify the native Codex creation cohort separately from resume evidence."""
import argparse
import json
from math import ceil
from statistics import median

if __package__:
    from .audit_paired_trials import TRIALS, VERSIONS, score
else:
    from audit_paired_trials import TRIALS, VERSIONS, score

CASES = (
    ("River of Reeds", "aegyptus"), ("The Bronze Road", "italia"),
    ("The Laurel Crown", "achaea"), ("The Tin Ship", "britannia"),
    ("The Eastern Harbour", "cyrenaica"), ("The Desert Caravan", "syria"),
    ("The Broken Seal", "iudaea"),
)


def cold_score(row, number):
    title, region = CASES[(number - 1) // 3]
    review = row["review"]
    commands = row["commands"]
    attempts = [c for c in commands if c.get("created")]
    result = score(row)
    expected = dict(title=title, region=region, master_seed=row["seed"],
                    characters=0, revision=0, campaign_count=1, commits=[])
    result["correct"] = len(attempts) == 1 and all(review.get(k) == v for k, v in expected.items())
    result["created"] = attempts[0]["s"] if result["correct"] else 120
    result["guidance"] = sum(c.get("guidance_bytes", 0) for c in commands)
    result["files"] = sum(c.get("files_read", 0) for c in commands)
    return result


def compare_cold(folder, *, cohort="fresh", route="native"):
    rows = []
    installations = {}
    paths = list(folder.glob(f"codex-*-{route}-*-{cohort}*.json"))
    if len(paths) != 42:
        raise ValueError("Expected 21 complete creation pairs")
    for n in range(1, 22):
        seed = (79, 179, 279)[(n - 1) % 3]
        pair = []
        for version in VERSIONS:
            path = folder / f"codex-{version}-{route}-{seed}-{cohort}{n:02}.json"
            trial = json.loads(path.read_text())
            if (trial["checkout"], trial["seed"]) != (version, seed):
                raise ValueError(f"Wrong checkout or seed in {path.name}")
            for key, value in [((version, seed), trial["fixture_sha256"]),
                               (version, trial["index_sha256"])]:
                if installations.setdefault(key, value) != value:
                    raise ValueError(f"Installation changed in {path.name}")
            pair.append(trial)
        for key in ("prompt", "runtime", "model", "skill"):
            if pair[0][key] != pair[1][key]:
                raise ValueError(f"Unmatched {key} in pair {n}")
        if CASES[(n - 1) // 3][0] not in pair[0]["prompt"]:
            raise ValueError(f"Wrong title in pair {n}")
        rows.append([cold_score(r, n) for r in pair])
    lines = [f"# {route.title()} Codex cold starts", "",
             "21 alternating pairs. Seconds from launch to successful list, verified creation and final text. "
             "A missing endpoint counts as 120 seconds. Guidance includes CLI help and documentation output "
             "after removing complete bridge JSON lines. Files estimates documentation paths in read commands, "
             "including bundled reads. Reads counts shell commands that read guidance.", "",
             "| Measure | Baseline | Candidate | Change |", "|---|---:|---:|---:|"]
    for key in ("listed", "created", "total", "guidance", "reads", "files"):
        for label, fn in [("median", median), ("p95", lambda x: sorted(x)[ceil(.95*len(x))-1])]:
            a, b = [fn([r[key] for r in group]) for group in zip(*rows)]
            change = f"{b/a-1:+.1%}" if a else "—"
            lines.append(f"| {key} {label} | {a} | {b} | {change} |")
    for key in ("first", "correct", "failed", "errors"):
        a, b = [sum(r[key] for r in group) for group in zip(*rows)]
        lines.append(f"| {key} count | {a} | {b} | — |")
    lines += ["", "First counts immediate successful list routing. Correct requires one creation, exact "
              "title, region and seed, revision zero and no characters or turns. Failed counts incomplete "
              "sessions. Errors counts commands. Each row gives baseline → candidate.", "",
              "| Pair | Region | List | Created | Total | Guidance | Files | Errors | Correct |",
              "|---|---|---|---|---|---|---|---|---|"]
    for n, (a, b) in enumerate(rows, 1):
        cells = [f"{a[k]} → {b[k]}" for k in ("listed", "created", "total", "guidance", "files", "errors", "correct")]
        lines.append(f"| {n} | {CASES[(n-1)//3][1]} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    report = TRIALS / "cold.md"
    if parser.parse_args().write:
        report.write_text(compare_cold(TRIALS))
    elif report.read_text() != compare_cold(TRIALS):
        raise SystemExit("Stale cold comparison")
