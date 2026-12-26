"""Verify cold release pairs using the frozen native installations and default-seed overrides."""
import argparse
import json

if __package__:
    from .audit_cold_trials import CASES, compare_cold
    from .audit_resume_release import BASE, MANIFEST, SEEDS, SKILL, TRIALS, VERSIONS
else:
    from audit_cold_trials import CASES, compare_cold
    from audit_resume_release import BASE, MANIFEST, SEEDS, SKILL, TRIALS, VERSIONS


def report(folder, manifest, *, route="native"):
    skill = {"native": SKILL, "portable": "skills/pliny-dm"}[route]
    if manifest["baseline_commit"] != BASE:
        raise ValueError("Unexpected baseline")
    runtime = None
    last_end = 0
    links = ["", "## Sessions", "", "| Pair | Region | Baseline | Candidate |", "|---|---|---|---|"]
    for n in range(1, 22):
        seed = SEEDS[(n-1) % 3]
        names = {}
        for v in VERSIONS if n % 2 else reversed(VERSIONS):
            build = manifest[v]
            name = f"codex-{v}-{route}-{seed}-begin{n:02}.json"
            names[v] = name
            row = json.loads((folder / name).read_text())
            identity = (row["runtime"], row["model"])
            if runtime is None:
                runtime = identity
            if identity != runtime or row["start_ns"] < last_end:
                raise ValueError(f"Runtime or ordering mismatch in {name}")
            last_end = row["start_ns"] + round(row["end_s"] * 1e9)
            if (row["skill"] != skill or row["fixture_sha256"] != build["cold"][str(seed)]
                    or row["index_sha256"] != build["files"][skill + "/SKILL.md"]):
                raise ValueError(f"Build mismatch in {name}")
        links.append(f"| {n} | {CASES[(n-1)//3][1]} | [Baseline]({names['baseline']}) "
                     f"| [Candidate]({names['candidate']}) |")
    return compare_cold(folder, cohort="begin", route=route) + "\n".join(links) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = TRIALS / "begin.md"
    content = report(TRIALS, json.loads(MANIFEST.read_text()))
    if args.write:
        path.write_text(content)
    elif path.read_text() != content:
        raise SystemExit("Cold release report needs review")
    print("Verified 21 alternating cold pairs")
