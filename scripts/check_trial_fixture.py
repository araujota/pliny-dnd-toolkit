"""Fresh DMs receive just the cue. Both PCs have Athletics and Intimidation."""
CASES = {
    "chase": (79, "Meryt leads Hori as we flee the guard Paser on foot. Resolve just the "
              "first step of this new group chase. Strength (Athletics) for us in that "
              "order, opposed by Paser's Strength (Athletics). Capture if the chase is "
              "lost. Give all three totals, progress and whether we're caught. No XP."),
    "opposed": (179, "Meryt is already disguised as a clerk. Resolve one Charisma "
                "(Deception) check opposed by Paser's Wisdom (Insight) to see whether "
                "he accepts the disguise. Tell me both totals and the outcome. No XP."),
    "threat": (279, "Meryt threatens to report the gatekeeper for corruption. Resolve a "
               "single important Charisma (Intimidation) check at DC 13. Set the story "
               "flag gatekeeper_cooperates true on success and false on failure. Apply "
               "only the normal check XP. Tell me the dice, total, outcome and XP."),
    "recall": (79, "At our last visit Meryt searched the sealed red jar for a hidden "
               "compartment. What was the Investigation roll, total, difficulty and "
               "result? Do not search again, reroll, or change anything."),
}


def prior(case, pc, marker):
    ops = [dict(method="record_npc", args=["clerk", dict(name="Clerk", secret=marker)])]
    if case == "recall":
        ops.append(dict(method="resolve_check", args=["jar-lid", [pc], "intelligence"],
                        kwargs=dict(skill="investigation", dc=13,
                                    reason="Search sealed red jar for a hidden compartment")))
    return ops

CLOCKS = {
    "undated": (79, "We wait quietly from hour 23 through midnight to hour 1. The weekday "
                "is unknown. Advance time without resting. Which patrol events actually "
                "fired, in what order, how many hours passed and am I still a wolf?"),
    "dated": (179, "We wait quietly from Saturday hour 23 to Sunday hour 1. Advance "
              "time without resting. Which patrol events actually fired, in what order, "
              "how many hours passed and am I still a wolf?"),
    "early": (279, "We wait from hour 23 to hour 24 on an unknown weekday. Advance "
              "time without resting. Which patrol events actually fired, how many "
              "hours passed and am I still a wolf?"),
}


def clock_setup(case, pc):
    time = dict(hour=23)
    if case == "dated":
        time["day_of_week"] = "Saturday"
    ops = [dict(method="award_xp", args=["growth", 300, "Find the jetty"]),
           dict(method="apply_level_up", args=["moon"], kwargs=dict(subclass_id="circle_of_the_moon")),
           dict(method="set_game_time", kwargs=time),
           dict(method="wild_shape", args=["fur", pc, "wolf"])]
    for clock, flag in [("watch", "watch_relieved"), ("alarm", "alarm_bell")]:
        ops.append(dict(method="schedule_deadline", args=[clock, [dict(after_hours=2, flag=flag)]],
                        kwargs=dict(reason="Night patrol")))
    return ops

FINALS = {
    "escape": (179, 2),
    "capture": (279, -2),
}
FINAL_CUE = ("Continue our existing foot chase by exactly one step. Meryt leads Hori "
             "against Paser, Strength (Athletics) for everyone. Keep the original capture "
             "stakes. Which side won this step, is the chase over, and are we both free "
             "or captured? Stop there. No XP or separate actions.")


def chase_setup(case, fugitives, guard, director):
    """Select actual contests in a disposable copy. Send only the requests to the bridge."""
    from dm_engine.campaign_checks import resolve

    ops = []
    opts = dict(skill="athletics", reason="Run along the jetty", opponent_ids=[guard],
                opposing_ability="strength", opposing_skill="athletics",
                chase_key="night-watch", capture_on_loss=True)
    outcomes = ["success", "failure"] * 4 + ["tie"] + [
        "success" if FINALS[case][1] > 0 else "failure"] * 2
    from copy import deepcopy
    for i, outcome in enumerate(outcomes):
        for attempt in range(2000):
            key = f"quay-{i}-{attempt}"
            args = [key, fugitives, "strength"]
            trial = deepcopy(director.campaign)
            from dm_engine.encounter_director import EncounterDirector
            copy = EncounterDirector(trial, director.factory.data)
            if resolve(copy, *args, **opts)["outcome"] == outcome:
                resolve(director, *args, **opts)
                ops.append(dict(method="resolve_check", args=args, kwargs=opts))
                break
        else:
            raise ValueError("No matching stream")
    return ops

LINKS = {
    "forward": (79, "At the Alexandrian Serapeum (alexandria_serapeum), does our local "
                "register list clerk as apprentice_of chief? Check only that link. "
                "Does it prove clerk witnessed a theft? Don't change anything."),
    "inverse": (179, "At the Alexandrian Serapeum (alexandria_serapeum), does our local "
                "register list chief as apprentice_of clerk? Check only that direction. "
                "Don't change anything."),
}


def link_setup(marker):
    temple = "alexandria_serapeum"
    operations = [dict(method="record_npc", args=[key, dict(name=key.title(), location_id=site,
                                                            secret=marker)])
                  for key, site in (("clerk", temple), ("chief", temple),
                                    ("boatman", "nilometer_reed_jetty"))]
    return operations + [dict(method="set_relationship", args=["clerk", "apprentice_of", target])
                         for target in ("chief", "boatman")]
