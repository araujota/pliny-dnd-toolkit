"""Check sanitized synthetic DM evidence. No network, campaign access or model calls."""
import argparse
import json
from pathlib import Path
import re

TRIALS = Path(__file__).resolve().parents[1] / "openspec/changes/improve-dm-readiness/trials"


def audit(folder):
    rows = []
    arcs = {}
    for path in sorted(folder.glob("*.json")):
        raw = path.read_text(encoding="utf-8")
        if re.search(r"/Users/|/home/|/private/tmp/|Bearer\s+\S+|campaign_\d{8}_|char_\d{8}_", raw, re.I):
            raise ValueError(f"Review redaction in {path.name}")
        trial = json.loads(raw)
        for key in ("commands", "messages"):
            times = [entry["s"] for entry in trial[key]]
            if times != sorted(times) or any(not 0 <= t <= trial["end_s"] for t in times):
                raise ValueError(f"Invalid timing in {path.name}")
        for key in ("fixture_sha256", "index_sha256"):
            if not re.fullmatch("[a-f0-9]{64}", trial[key]):
                raise ValueError(f"Missing installation fingerprint in {path.name}")
        review = trial["review"]
        match = re.fullmatch(r"(.+)-arc([0-9]+)", path.stem)
        if match:
            group, number = match.groups()
            last, digest, history = arcs.get(group, (0, trial["fixture_sha256"], []))
            if int(number) != last + 1 or digest != trial["fixture_sha256"]:
                raise ValueError(f"Missing decision or changed fixture in {path.name}")
            commits = sorted(review["commits"], key=lambda x: x["revision"])
            if commits[:len(history)] != history or [c["revision"] for c in commits] != list(range(1, review["revision"] + 1)):
                raise ValueError(f"Inconsistent receipt history in {path.name}")
            arcs[group] = int(number), digest, commits
        commands = trial["commands"]
        failures = sum(bool(c["exit"]) or any(e.get("ok") is False for e in c.get("envelopes", []))
                       for c in commands)
        elapsed = trial.get("last_message_s", trial["end_s"])
        status = "incomplete" if trial["exit"] or not trial["messages"] or elapsed >= 120 else "returned"
        rows.append(f"| [{path.stem}]({path.name}) | {status} | {elapsed:.3f} | {len(commands)} | "
                    f"{failures} | {sum(c['output_bytes'] for c in commands)} | {review['revision']} |")
    if not rows:
        raise ValueError("No trial evidence")
    return "\n".join(["# Live trial index", "",
        f"{len(rows)} recorded trials. See [review notes](README.md) for exclusions and gameplay judgments.",
        "Returned means a response arrived within the time limit. A failed command can be recovered. "
        "Output bytes include game responses and documentation. Blank campaign revisions appear as None.",
        "", "| Trace | Process | Final seconds | Commands | Failed commands | Output bytes | Revision |",
        "|---|---|---:|---:|---:|---:|---:|", *rows, ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    index = TRIALS / "index.md"
    report = audit(TRIALS)
    if args.write:
        index.write_text(report, encoding="utf-8")
    elif index.read_text(encoding="utf-8") != report:
        raise SystemExit("Refresh the live trial index with --write")
