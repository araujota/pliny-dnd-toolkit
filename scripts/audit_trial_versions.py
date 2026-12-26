"""Verify historical timing cohorts without reading any campaign saves or invoking agents."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

if __package__:
    from .audit_paired_trials import TRIALS, compare
    from .audit_cold_trials import compare_cold
else:
    from audit_paired_trials import TRIALS, compare
    from audit_cold_trials import compare_cold

ROOT = Path(__file__).resolve().parents[1]
BASE = "ec34309c6756daf8063505ec041215541c5877df"
MANIFEST = TRIALS.parent / "timing-versions.json"
SKILL = ".agents/skills/pliny-dm"
PATHS = ("src", "data", "docs", SKILL, "campaign_mode_manager.py", "scripts/pliny_agent.py", "campaigns/templates")
SEEDS = (79, 179, 279)


def git_files(paths=PATHS):
    archive = subprocess.check_output(["git", "archive", BASE, *paths], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        return {Path(i.name): tar.extractfile(i).read() for i in tar if i.isfile()}


def installed(root, paths=PATHS):
    files = {}
    for rel in paths:
        item = root / rel
        for path in (item.rglob("*") if item.is_dir() else [item]):
            if path.is_symlink():
                raise ValueError(f"Unexpected symlink in {rel}")
            if path.is_file() and path.suffix != ".pyc" and "__pycache__" not in path.parts:
                files[path.relative_to(root)] = path.read_bytes()
    return files


def describe(files, cold=True):
    """Use the exact native runner byte stream. Templates historically sat outside its hash."""
    def fixture(seed=None):
        digest = hashlib.sha256()
        for path, data in sorted(files.items()):
            if path.parts[0] == "campaigns":
                continue
            if seed and path.name == "campaign_mode_manager.py":
                needle = b"master_seed = randbits(32)"
                if data.count(needle) != 1:
                    raise ValueError("Expected one default seed draw")
                data = data.replace(needle, f"master_seed = {seed}".encode())
            digest.update(path.as_posix().encode() + b"\0" + data + b"\0")
        return digest.hexdigest()

    return dict(resume=fixture(),
                cold={str(k): fixture(k) for k in SEEDS} if cold else {},
                files={p.as_posix(): hashlib.sha256(b).hexdigest() for p, b in sorted(files.items())})


def check(manifest, folder=TRIALS):
    if manifest["baseline_commit"] != BASE:
        raise ValueError("Unexpected baseline")
    for tag, checkout, build in (("paired", "baseline", "baseline"), ("paired", "candidate", "paired"),
                                 ("direct", "candidate", "direct"), ("fresh", "baseline", "baseline"),
                                 ("fresh", "candidate", "direct")):
        version = manifest["builds"][build]
        for number in range(1, 22):
            seed = SEEDS[(number - 1) % 3]
            path = folder / f"codex-{checkout}-native-{seed}-{tag}{number:02}.json"
            row = json.loads(path.read_text())
            expected = version["cold"][str(seed)] if tag == "fresh" else version["resume"]
            if (row["fixture_sha256"] != expected or row["index_sha256"] != version["files"][SKILL + "/SKILL.md"]
                    or row["skill"] != SKILL or row["runtime"] != manifest["runtime"]
                    or row["model"] != manifest["model"] or row["seed"] != seed or row["checkout"] != checkout):
                raise ValueError(f"Installation mismatch in {path.name}")
    for name, content in [("paired", compare(folder)), ("direct", compare(folder, True)),
                          ("cold", compare_cold(folder))]:
        if (folder / (name + ".md")).read_text() != content:
            raise ValueError(f"Stale {name} report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-base", action="store_true", help="Reconstruct the historical Git archive")
    parser.add_argument("--write-from", nargs=2, type=Path, metavar=("PAIRED_ROOT", "DIRECT_ROOT"))
    args = parser.parse_args()
    if args.write_from:
        paired, direct = args.write_from
        first = json.loads((TRIALS / "codex-baseline-native-79-paired01.json").read_text())
        manifest = dict(baseline_commit=BASE, runtime=first["runtime"], model=first["model"],
                        builds=dict(baseline=describe(git_files()), paired=describe(installed(paired), False),
                                    direct=describe(installed(direct))))
    else:
        manifest = json.loads(MANIFEST.read_text())
    check(manifest)
    if args.verify_base and manifest["builds"]["baseline"] != describe(git_files()):
        raise ValueError("Baseline does not match the Git archive")
    if args.write_from:
        MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    current = describe(installed(ROOT), False)
    difference = set(current["files"].items()) ^ set(manifest["builds"]["direct"]["files"].items())
    print(f"105 historical timing traces verified. {len({name for name, _ in difference})} files differ "
          "between the direct resume installation and this checkout.")


if __name__ == "__main__":
    main()
