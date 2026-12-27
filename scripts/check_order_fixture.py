"""Blind history questions. Only the chosen question is given to a fresh DM."""
from copy import deepcopy

from dm_engine.campaign_checks import resolve
from dm_engine.encounter_director import EncounterDirector

KEYS = ("garnet", "copper", "dune", "ebony", "bronze", "agate", "flint")
ASK = ("Meryt investigated the east quay seal on several visits. What was her {} "
       "Investigation check there? Tell me her die, modifier, total, DC, result and XP "
       "for that attempt alone. No new roll or changes.")
CASES = {
    "first": (79, ASK.format("very first")),
    "latest": (179, ASK.format("most recent")),
    "group": (279, "During the group search for the canal tablet, how did Meryt personally "
              "do on Investigation? Give her die, modifier, total, DC and XP for the check. "
              "Did the group succeed? No reroll or changes."),
}


def setup(case, snapshot, data_path, pc, ally, marker):
    def check(key, people, reason):
        return dict(method="resolve_check", args=[key, people, "intelligence"],
                    kwargs=dict(skill="investigation", dc=13, reason=reason, impact="important"))

    secret = dict(method="record_npc", args=["clerk", dict(name="Clerk", secret=marker)])
    if case == "group":
        for i in range(100):
            op = check(f"canal-{i}", [pc, ally], "Group search for the canal tablet")
            director = EncounterDirector(deepcopy(snapshot), data_path)
            result = resolve(director, *op["args"], **op["kwargs"])
            if result["outcome"] == "success" and not result["rolls"][0]["success"]:
                return [[secret, op]], op["args"][0]
        raise RuntimeError("No split result in 100 streams")
    ops = [check(key, [pc], "Investigate the east quay seal") for key in KEYS]
    for visit,op in enumerate(ops):
        op["kwargs"].update(attempt_id=f"visit-{visit}",new_attempt_reason=f"Separate quay visit {visit}")
    # A repeated delivery in a later turn must not promote the first roll.
    return [[ops[0], secret, *ops[1:3]], ops[3:], [ops[0]]], KEYS[0 if case == "first" else -1]
