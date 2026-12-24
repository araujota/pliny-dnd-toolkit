#!/usr/bin/env python3
"""Maintain one canonical Pliny skill and byte-identical native mirrors.

Default checks only; --write refreshes repository-local mirrors. Never edits a
user's home/runtime configuration, never installs an agent globally.
"""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / ".agents/skills/pliny-dm/SKILL.md"
MIRRORS = [ROOT / ".claude/skills/pliny-dm/SKILL.md", ROOT / "skills/pliny-dm/SKILL.md"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only repository mirrors")
    opts = parser.parse_args()
    body = CANONICAL.read_bytes()
    drift = []
    for mirror in MIRRORS:
        if opts.write:
            mirror.parent.mkdir(parents=True, exist_ok=True)
            mirror.write_bytes(body)
        if not mirror.is_file() or mirror.read_bytes() != body:
            drift.append(str(mirror.relative_to(ROOT)))
    if drift:
        print("Skill mirror drift: " + ", ".join(drift) + ". Run scripts/sync_agent_skills.py --write.", file=sys.stderr)
        return 1
    print("Pliny DM canonical skill and native mirrors match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
