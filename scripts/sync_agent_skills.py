#!/usr/bin/env python3
"""Verify the complete pliny-dm package or refresh repository mirrors."""
import argparse
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = (".agents/skills/pliny-dm", ".claude/skills/pliny-dm", "skills/pliny-dm")


def verify(root=ROOT, *, write=False):
    """The canonical table of contents is the explicit file manifest."""
    canonical, *mirrors = [root / directory for directory in PACKAGES]
    index = canonical / "SKILL.md"
    body = index.read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)]+)\)", body)
    if not links or any(not re.fullmatch(r"references/[a-z0-9-]+\.md", link) for link in links):
        raise ValueError(f"Invalid procedure links in {index}")
    if len(body.split()) > 800:
        raise ValueError(f"Entry exceeds 800 words: {index}")
    files = {"SKILL.md", *links}
    errors = []
    for directory in (canonical, *mirrors):
        for name in sorted(files):
            path = directory / name
            if path.is_symlink() or not path.resolve().is_relative_to(directory.resolve()):
                raise ValueError(f"Unsafe skill path: {path}")
            if directory != canonical and write:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((canonical / name).read_bytes())
            if not path.is_file() or not path.stat().st_size or path.read_bytes() != (canonical / name).read_bytes():
                errors.append(path)
        for path in (directory / "references").rglob("*.md"):
            if path.relative_to(directory).as_posix() not in files:
                errors.append(path)
        if directory == canonical and errors:
            break
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only repository mirrors")
    try:
        errors = verify(write=parser.parse_args().write)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if errors:
        print("Missing, changed or unlisted skill files:", *errors, sep="\n", file=sys.stderr)
        return 1
    print("Pliny DM canonical skill and native mirrors match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
