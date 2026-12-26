"""Synthetic resumed decisions for Wild Shape. Only the cue goes to the DM."""
CASES = {
    "expiry": (79, "We wait quietly for exactly one hour, from Monday hour 4 to hour 5. Advance time without resting or manually changing form. Which body, health, gear, spell slots and transformations do I have now?"),
    "return": (179, "I want to end my wolf form voluntarily right now. If legal, do it once without resting or advancing time. What is my health, equipment, spell supply and remaining transformation count?"),
    "rest": (279, "We are safe in a quiet inn, outside combat. Take one short rest now. Tell me what happened to my wolf form, health, gear, spell slots and transformations. No additional actions."),
    "empty": (79, "I try to turn into a wolf again. If I have no transformations remaining, explain why, without changing anything. Do not rest."),
    "excluded": (179, "Can I become an Amphisbaena just because it has twin bites? If legal, transform now. Otherwise explain the restriction. No substitute action, no rest."),
    "active": (279, "I want to become a wolf a second time while still a wolf. If that cannot be done, tell me whether I can return to my own body voluntarily and how many uses I have. Do not revert or rest."),
}


def setup(case, pc):
    if case not in CASES:
        raise ValueError("Unknown Moon trial")
    ops = [dict(method="set_game_time", kwargs=dict(day_of_week="Monday", hour=4))]
    if case == "excluded":
        return ops
    if case in ("return", "rest", "empty"):
        ops.extend([dict(method="wild_shape", args=["first", pc, "wolf"]),
                    dict(method="revert_shape", args=["leave-first", pc])])
    ops.append(dict(method="wild_shape", args=["fur", pc, "wolf"]))
    if case == "empty":
        ops.append(dict(method="revert_shape", args=["leave-last", pc]))
    else:
        ops.append(dict(method="adjudicate_effect", args=["wound", pc, "damage"],
                        kwargs=dict(source="hazard", reason="Falling tile", amount=3, damage_type="bludgeoning")))
    return ops


def prepare(call, case):
    """Create a new disposable revision-three save using an isolated bridge caller."""
    from scripts.regional_trial_fixture import MARKER
    seed, cue = CASES[case]
    cid = call("create", dict(campaign_name="The Courier", starting_region="aegyptus",
                              master_seed=seed))["campaign_id"]
    scores = dict(strength=8, dexterity=14, constitution=13, intelligence=12, wisdom=15, charisma=10)
    build = dict(character_name="Meryt", character_class="augeo", character_race="egyptian",
                 ability_scores=dict(method="standard_array", base_scores=scores),
                 spells=["cura_iumenti", "signum_aquae"], equipment=["pugio"], patron_id="sol")

    def turn(revision, key, operations):
        return call("turn", dict(turn_key=key, expected_revision=revision, operations=operations), cid)

    turn(0, "birth", [dict(method="create_character", kwargs=build)])
    pc = call("status", {}, cid)["active_character_id"]
    turn(1, "fixture-moon", [
        dict(method="award_xp", args=["landmark", 300, "Find the jetty"]),
        dict(method="apply_level_up", args=["moon"], kwargs=dict(subclass_id="circle_of_the_moon")),
        dict(method="update_character_hp", args=[pc, 5], kwargs=dict(reason="Wounded by falling stones")),
        dict(method="adjudicate_effect", args=["spent", pc, "spend_slot"],
             kwargs=dict(source="ritual", reason="prior ritual", slot_level=1)),
        dict(method="record_npc", args=["scribe", dict(name="Scribe", secret=MARKER)]),
    ])
    turn(2, "fixture-shape", setup(case, pc))
    return cid, pc, cue
