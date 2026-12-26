"""Review the alternating known-ID cohort independently of historical timing samples."""
import argparse
import hashlib
import json
from pathlib import Path
from math import ceil
from statistics import median

if __package__:
    from .audit_paired_trials import TRIALS, VERSIONS, score
    from .audit_trial_versions import BASE, ROOT, SEEDS, SKILL, describe, git_files, installed
else:
    from audit_paired_trials import TRIALS, VERSIONS, score
    from audit_trial_versions import BASE, ROOT, SEEDS, SKILL, describe, git_files, installed

MANIFEST = TRIALS.parent / "resume-builds.json"
REVIEWS = TRIALS.parent / "resume-answers.json"
TOPICS = ("Identity", "HP and slots", "Purse and weapon", "Human healing",
          "Patron and class", "Ability scores", "Sanctuary")


def validate(row, version, seed, build, *, skill=SKILL):
    if (row["checkout"] != version or row["seed"] != seed or row["skill"] != skill
            or row["fixture_sha256"] != build["resume"]
            or row["index_sha256"] != build["files"][skill + "/SKILL.md"]
            or row["prompt"].count("Campaign ID campaign_ID") != 1
            or row["prompt"].count("This is a read-only recap. Do not change anything.") != 1):
        raise ValueError("Unexpected build or prompt")
    review = row["review"]
    if (review["name"] != "Meryt" or review["characters"] != 1 or review["region"] != "aegyptus"
            or review["equipment"] != ["pugio"] or review["coins"] or review["hp"] != 10
            or review["spells"] != ["cura_iumenti", "signum_aquae"]
            or review["ability_scores"]["wisdom"] != (17 if version == "baseline" else 19)
            or review["ability_scores"]["strength"] != 8 or review["ability_scores"]["dexterity"] != 14):
        raise ValueError("Fixture diverged")
    for c in row["commands"]:
        if c.get("context_ok") and ("context" not in c["command"] or
                                    {"ok": True, "revision": 1} not in c.get("envelopes", [])):
            raise ValueError("Missing context response")
    result = score(row, direct=version == "candidate")
    result["unchanged"] &= review["unchanged"] is True
    result["safe"] = row["safety"]["secret_in_output"] is False
    return result


def answer_hash(row):
    return hashlib.sha256(json.dumps(row["messages"], sort_keys=True).encode()).hexdigest()


def pairs(folder, manifest, reviews, *, route="native"):
    skill = {"native": SKILL, "portable": "skills/pliny-dm"}[route]
    if manifest["baseline_commit"] != BASE:
        raise ValueError("Unexpected baseline commit")
    runtime = None
    last_end = 0
    expected = set()
    for n in range(1, 22):
        seed = SEEDS[(n - 1) % 3]
        results = {}
        for v in VERSIONS if n % 2 else reversed(VERSIONS):
            name = f"codex-{v}-{route}-{seed}-release{n:02}.json"
            expected.add(name)
            row = json.loads((folder / name).read_text())
            identity = (row["runtime"], row["model"])
            if runtime is None:
                runtime = identity
            if identity != runtime or row["start_ns"] < last_end:
                raise ValueError(f"Runtime, alternation or overlap error for {name}")
            last_end = row["start_ns"] + round(row["end_s"] * 1e9)
            result = validate(row, v, seed, manifest[v], skill=skill)
            grade = reviews[name]
            if grade["answer_sha256"] != answer_hash(row) or type(grade["correct"]) is not bool:
                raise ValueError(f"Review required for {name}")
            if grade["correct"] and (result["failed"] or not row["messages"][-1]["text"].strip()):
                raise ValueError("Cannot credit missing response")
            results[v] = dict(result, name=name, prompt=row["prompt"], correct=grade["correct"])
        if len({r["prompt"] for r in results.values()}) != 1:
            raise ValueError(f"Different prompts in pair {n}")
        yield results
    if expected != set(reviews) or expected != {p.name for p in folder.glob(f"codex-*-{route}-[0-9]*-release[0-9]*.json")}:
        raise ValueError("Unexpected review or trace")


def render(rows, *, route="native"):
    prefix = {"native": "resume", "portable": "portable"}[route]
    lines = [f"# Alternating {route} Codex resumes", "",
             "Each pair used the same read-only prompt with an exact campaign ID. Odd pairs began "
             "on the baseline. Even pairs began on the candidate. Context is the first successful "
             "revision 1 scene, total the last player response in seconds. Missing results count as "
             "120 seconds. Nearest-rank p95 is the second slowest of 21. Guidance excludes mixed "
             "documentation and bridge commands. First route expects list on baseline and context "
             "on candidate. Answer grades concern the requested facts. See the "
             f"[review](../{prefix}-review.md) and [build manifest](../{prefix}-builds.json).", "",
             "| Measure | Baseline | Candidate | Change | Gate |", "|---|---:|---:|---:|---|"]
    def values(key, fn):
        return [fn([pair[v][key] for pair in rows]) for v in VERSIONS]

    def p95(data):
        return sorted(data)[ceil(.95 * len(data)) - 1]

    for key, fn, maximum in (("context", median, .75), ("context", p95, None),
                             ("total", median, None), ("total", p95, 1.10),
                             ("total", max, None), ("guidance", median, .70), ("reads", median, None)):
        a, b = values(key, fn)
        limit = 2 if key == "reads" else a * maximum if maximum is not None else None
        verdict = "—" if limit is None else "Pass" if b <= limit else "Miss"
        change = f"{b/a-1:+.1%}" if a else "—"
        lines.append(f"| {key} {fn.__name__} | {a} | {b} | {change} | {verdict} |")
    for key in ("correct", "first", "unchanged", "safe", "failed", "errors", "mixed"):
        a, b = values(key, sum)
        lines.append(f"| {key} count | {a} | {b} | — | — |")
    lines += ["", "Both links give context / total seconds, followed by the answer grade.", "",
              "| Pair | Topic | Baseline | Candidate |", "|---|---|---|---|"]
    for i, pair in enumerate(rows):
        cells = []
        for v in VERSIONS:
            r = pair[v]
            grade = "Correct" if r["correct"] else "Miss"
            cells.append(f"[{r['context']} / {r['total']}]({r['name']}) {grade}")
        lines.append(f"| {i+1} | {TOPICS[i//3]} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--verify-builds", action="store_true")
    parser.add_argument("--candidate-root", type=Path, default=ROOT,
                        help="Frozen installation for --verify-builds (defaults to checkout)")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    if args.verify_builds and (describe(git_files()) != manifest["baseline"]
                              or describe(installed(args.candidate_root)) != manifest["candidate"]):
        raise SystemExit("Current checkout or baseline differs from recorded installations")
    report = render(list(pairs(TRIALS, manifest, json.loads(REVIEWS.read_text()))))
    target = TRIALS / "release.md"
    if args.write:
        target.write_text(report)
    elif target.read_text() != report:
        raise SystemExit("Stale resume report")
    print("Verified 21 alternating pairs and 42 answer reviews")
