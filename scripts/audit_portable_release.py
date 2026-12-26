"""Audit matched portable trials without invoking a model or opening any campaign."""
import argparse
import json
from pathlib import Path

if __package__:
    from . import audit_trial_versions as builds
    from . import audit_resume_release as resume
    from .audit_creation_release import report as creation_report
    from .audit_cold_trials import cold_score
else:
    import audit_trial_versions as builds
    import audit_resume_release as resume
    from audit_creation_release import report as creation_report
    from audit_cold_trials import cold_score

SKILL = "skills/pliny-dm"
PATHS = tuple(SKILL if p == builds.SKILL else p for p in builds.PATHS)
ROOT = resume.TRIALS.parent
MANIFEST = ROOT / "portable-builds.json"
GRADES = ROOT / "portable-answers.json"


def verify_builds(manifest, candidate):
    if (manifest["baseline_commit"] != builds.BASE
            or builds.describe(builds.git_files(PATHS)) != manifest["baseline"]
            or builds.describe(builds.installed(candidate, PATHS)) != manifest["candidate"]):
        raise ValueError("Portable installation or baseline has changed")


def expected():
    for tag in ("release", "begin"):
        for n in range(1, 22):
            seed = builds.SEEDS[(n - 1) % 3]
            for version in resume.VERSIONS if n % 2 else reversed(resume.VERSIONS):
                yield f"codex-{version}-portable-{seed}-{tag}{n:02}.json", tag, n, seed, version


def inspect(folder, manifest, *, partial=False):
    names = {p.name for tag in ("release", "begin")
             for p in folder.glob(f"codex-*-portable-*-{tag}*.json")}
    schedule = list(expected())
    if not names or names != {r[0] for r in schedule[:len(names)]}:
        raise ValueError("Missing, substituted or extra portable trial")
    if not partial and len(names) != len(schedule):
        raise ValueError("Both complete portable cohorts are required")
    identity = None
    prior_end = 0
    prompts = {}
    rows = {}
    for name, tag, n, seed, version in schedule[:len(names)]:
        row = json.loads((folder / name).read_text())
        build = manifest[version]
        fingerprint = build["resume"] if tag == "release" else build["cold"][str(seed)]
        if (row["checkout"] != version or row["seed"] != seed or row["skill"] != SKILL
                or row["fixture_sha256"] != fingerprint
                or row["index_sha256"] != build["files"][SKILL + "/SKILL.md"]):
            raise ValueError(f"Wrong installation in {name}")
        current = row["runtime"], row["model"]
        if identity is None:
            identity = current
        if current != identity or row["start_ns"] < prior_end or row["end_s"] <= 0:
            raise ValueError(f"Runtime change, invalid duration or overlapping session in {name}")
        prior_end = row["start_ns"] + round(row["end_s"] * 1e9)
        if (prompts.setdefault((tag, n), row["prompt"]) != row["prompt"]
                or f"Use {SKILL}/SKILL.md" not in row["prompt"]):
            raise ValueError(f"Unmatched prompt in {name}")
        if tag == "release":
            resume.validate(row, version, seed, build, skill=SKILL)
        rows[name] = row
    return rows


def reports(folder, manifest, grades):
    rows = inspect(folder, manifest)
    if set(grades) != set(rows):
        raise ValueError("Review every player answer")
    groups = {"release": {}, "begin": {}}
    for name, tag, n, seed, version in expected():
        row, grade = rows[name], grades[name]
        if grade["answer_sha256"] != resume.answer_hash(row) or type(grade["correct"]) is not bool:
            raise ValueError(f"Answer changed in {name}")
        if grade["correct"] and (row["exit"] or not row["messages"] or row["end_s"] >= 120):
            raise ValueError(f"Missing or late answer in {name}")
        groups[tag][name] = grade
    paired = list(resume.pairs(folder, manifest, groups["release"], route="portable"))
    cold = creation_report(folder, manifest, route="portable")
    cold += "\n## Player answer review\n\n"
    for version in resume.VERSIONS:
        checked = [(grades[name]["correct"], cold_score(rows[name], n)["correct"])
                   for name, tag, n, _, v in expected() if tag == "begin" and v == version]
        cold += (f"- {version.title()} answered {sum(a for a, _ in checked)}/21 correctly. "
                 f"Both answer and save passed in {sum(a and b for a, b in checked)}/21.\n")
    return {"portable-resume.md": resume.render(paired, route="portable"),
            "portable-creation.md": cold}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-root", type=Path)
    parser.add_argument("--check-prefix", type=Path,
                        help="Check a running series in order without publishing estimates")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    if args.candidate_root:
        verify_builds(manifest, args.candidate_root)
    if args.check_prefix:
        observed = inspect(args.check_prefix, manifest, partial=True)
        print(f"Checked {len(observed)}/84 portable sessions. No release verdict.")
    else:
        for name, text in reports(resume.TRIALS, manifest, json.loads(GRADES.read_text())).items():
            path = resume.TRIALS / name
            if args.write:
                path.write_text(text)
            elif path.read_text() != text:
                raise SystemExit(f"Stale report at {name}")
        print("Verified both portable cohorts and 84 reviews")
