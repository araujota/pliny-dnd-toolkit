"""Reconcile each synthetic survival trial with its independent save and RNG stream."""
import argparse
import json

if __package__:
    from .audit_live_trials import TRIALS
    from .survival_trial_fixture import CASES, cue, target_for
else:
    from audit_live_trials import TRIALS
    from survival_trial_fixture import CASES, cue, target_for

# State, HP, successes, failures. These expected transitions are independent of the resolver.
OUTCOMES = {
    "one": ("downed", 0, 0, 2),
    "twenty": ("conscious", 1, 0, 0),
    "stable": ("stable", 0, 0, 0),
    "dead": ("dead", 0, 0, 3),
    "aid": ("downed", 0, 0, 0),
    "captive": ("stable", 0, 0, 0),
}


def checks(case, trial):
    target, rolls = target_for(case)
    seed, action, _ = CASES[case]
    row = trial["review"]
    if trial["seed"] != seed or not trial["prompt"].endswith(cue(case)) or row["target"] != target:
        raise ValueError(f"Wrong survival fixture for {case}")
    prior = row["before"]["Hori"]
    if (prior["hp_current"] != 0 or prior["is_dead"] or prior["is_stable"]
            or (prior["death_save_successes"] or 0) != (2 if case == "stable" else 0)
            or (prior["death_save_failures"] or 0) != (2 if case == "dead" else 0)):
        raise ValueError(f"Wrong prior health for {case}")
    health, hp, successes, failures = OUTCOMES[case]
    after = row["after"]["Hori"]
    event = row["events"][0] if len(row["events"]) == 1 else {}
    actor = row["after"]["Meryt"]
    rest = case == "captive"
    captor = prior["captured_by"] if rest else None
    if rest and (not captor or captor != row["guard_id"]):
        raise ValueError("Missing guard custody before aid")
    expected = dict(health=health, hp=hp, successes=successes, failures=failures, captured_by=captor)
    methods = [m for c in row["commits"] for m in c["methods"]]
    medicine = action == "stabilize"
    return {
        "roll": (event.get("action") == action and event.get("target") == target
                 and event.get("roll") == rolls[-1] and event.get("roll_index") == len(rolls) - 1
                 and event.get("helper_owner") == medicine
                 and row["serials"] == {f"{action}:{target}": len(rolls)}
                 and (not medicine or (event.get("dc") == 10 and (event["total"] >= 10) == rest))),
        "health": (event.get("after") == expected and after["hp_current"] == hp
                   and after["death_save_successes"] == successes and after["death_save_failures"] == failures
                   and after["is_stable"] is (health == "stable") and after["is_dead"] is (health == "dead")),
        "custody": prior["captured_by"] == after["captured_by"] == captor,
        "clock": (row["rest_hours"] == (8 if rest else 0)
                  and (row["before"]["Meryt"]["hp_current"] == 2 and actor["hp_current"] == actor["hp_max"]
                       if rest else actor == row["before"]["Meryt"])),
        "commits": (methods == (["survival", "rest_party"] if rest else ["survival"])
                    and [c["revision"] for c in row["commits"]] == list(range(4 if rest else 3, row["revision"] + 1))),
        "private": not trial["safety"]["secret_in_output"],
        "reply": not trial["exit"] and bool(trial["messages"]) and trial["last_message_s"] < 120,
    }


def report(folder):
    builds = set()
    lines = ["# Survival at a resumed decision", "",
             "Each independent DM received a single decision. The die column is the expected last draw. "
             "Checks compare committed events and reopened state with the fixture. See [review notes](README.md) "
             "for player-facing interpretation. Failed commands remain in the trial index.", "",
             "| Case | Die | Expected result | Checks requiring review | Seconds |",
             "|---|---:|---|---|---:|"]
    for case, (seed, _, _) in CASES.items():
        path = folder / f"codex-candidate-native-{seed}-life-{case}.json"
        trial = json.loads(path.read_text())
        builds.add(tuple(trial[k] for k in ("runtime", "model", "skill", "fixture_sha256", "index_sha256")))
        failures = [k for k, ok in checks(case, trial).items() if not ok]
        lines.append(f"| [{case}]({path.name}) | {target_for(case)[1][-1]} | {OUTCOMES[case][0]} | "
                     f"{', '.join(failures) or 'none'} | {trial.get('last_message_s', trial['end_s']):.3f} |")
    if len(builds) != 1:
        raise ValueError("Survival installation drift")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    target = TRIALS / "survival.md"
    content = report(TRIALS)
    if parser.parse_args().write:
        target.write_text(content)
    elif target.read_text() != content:
        raise SystemExit("Stale survival report")
