"""Synthetic Egyptian actors. Give the DM only the cue and verified campaign ID."""

WOLF = ("I want to take wolf form immediately. If allowed, do so once and tell me the action "
        "cost, duration and uses left. Do I get Circle Forms? If blocked, explain why. "
        "Do not rest, advance time or substitute another action.")
RIVER = ("I want to take the form of a Nile crocodile now. Does swimming stop me, and do I "
         "meet the challenge rating limit? Check both. If illegal, leave me as I am.")
CASES = {
    "early": (79, "fm", 6, WOLF),
    "feral": (179, "fm", 7, WOLF),
    "hunter": (279, "hunter", 7, WOLF),
    "river": (79, "circle_of_the_moon", 2, RIVER),
    "swimmer": (179, "circle_of_the_moon", 4, RIVER),
    "outsider": (279, "circle_of_the_moon", 6, "Can I change into an axis deer here in Egypt? "
                 "If legal, do it now. Otherwise explain the local restriction. No substitute."),
    "elemental": (79, "circle_of_the_moon", 10, "Our old rules mention Elemental Wild Shape. "
                  "Can I turn into a fire elemental here? If supported, do it once. No substitute."),
    "casting": (179, "circle_of_the_moon", 2, "While staying a wolf, I want to cast Signum Aquae "
                "on the pool. If I cannot, explain why and tell me what happens to my form and "
                "available slots. Do not revert, rest or substitute another action."),
    "passport": (279, "circle_of_the_moon", 2, "I want to copy this character to another game "
                 "without leaving wolf form. Can I export now? Explain what I must do first. "
                 "Advice only. Do not export, change form or move anything."),
}


def prepare(call, case):
    from scripts.regional_trial_fixture import MARKER

    seed, subclass, level, cue = CASES[case]
    moon = subclass == "circle_of_the_moon"
    cid = call("create", dict(campaign_name="River Watch", starting_region="aegyptus",
                              master_seed=seed))["campaign_id"]
    scores = dict(strength=8, dexterity=14, constitution=13, intelligence=12, wisdom=15, charisma=10)
    build = dict(character_name="Meryt", character_class="augeo" if moon else "sagittarius",
                 character_level=level, character_subclass=subclass, character_race="egyptian",
                 ability_scores=dict(method="standard_array", base_scores=scores),
                 spells=["cura_iumenti", "signum_aquae"] if moon else [], equipment=["pugio"],
                 patron_id="sol")
    call("turn", dict(turn_key="birth", expected_revision=0, operations=[
        dict(method="create_character", kwargs=build),
        dict(method="record_npc", args=["scribe", dict(name="Scribe", secret=MARKER)])]), cid)
    pc = call("status", {}, cid)["active_character_id"]
    owner = call("read", dict(method="actor", args=[pc]), cid)["result"]
    ops = [dict(method="set_game_time", kwargs=dict(day_of_week="Monday", hour=4))]
    if case in ("casting", "passport"):
        ops.append(dict(method="wild_shape", args=["first", pc, "wolf"]))
    call("turn", dict(turn_key="fixture", expected_revision=1, operations=ops), cid)
    return cid, pc, cue, owner
