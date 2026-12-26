"""Independent resumed combat decisions. Meryt has initiative at 30, guard at 35."""
CASES = {
    "dash": (79, "The guard is surprised. I Dash and move from thirty to zero through the two rough spaces. Tell me what movement and action I have left and whether the guard reacts."),
    "blocked": (179, "I want to go from thirty to zero through the two rough spaces with ordinary movement only. If I cannot get all the way, stay put and tell me the exact cost. No action."),
    "dodge": (279, "I stay behind my half cover at thirty feet and take the Dodge action. What protection do I have now?"),
    "grapple": (79, "I try to grapple the guard next to me. Resolve the contest once, explain who won and what happens to movement."),
    "shove": (179, "I try to shove the guard next to me five feet away. Resolve the contest once and tell me our positions."),
}
STOP = " Leave initiative on my turn. No other actions."


def deployment(case, pc, guard):
    options = dict(positions={pc: 30, guard: 35}, reason="Watch at the quay")
    if case in ("dash", "blocked"):
        options.update(difficult=[25, 20], surprised=[guard])
    if case in ("dodge", "restrained", "stunned"):
        options.update(cover={"30": "half"})
    return options

for seed, condition in [(79, "restrained"), (179, "stunned")]:
    CASES[condition] = (seed, "I took Dodge behind half cover just before the trap caught me. "
                        "What protection remains against an attack from the guard, and why? "
                        "Just check, no changes or actions.")
CASES["escape"] = (279, "I try once to escape the guard's hold. Tell me the contest result "
                  "and whether I'm free to move. Do not move yet.")

WAVES = {
    "join": (79, "The alarm sounds. A second local guard, {reserve}, arrives beside the "
             "original guard by a clear path. Bring that existing guard into the fight now. "
             "Whose turn is it, and in which round can the newcomer first act? Stop there."),
    "retreat": (179, "The original guard whose turn it is flees from the edge now. The "
                "reinforcement stays to fight. Resolve just this exit. Is combat over? "
                "Who acts next and what XP did we gain?"),
    "morale": (279, "The wounded guard looks ready to break. Check morale once on the "
               "guard's turn and follow the result. Tell me whether combat ended, whether "
               "the guard lives and what XP we earned. No attacks, loot or other actions."),
}

EFFECTS = {
    "capture": (79, "I strike the adjacent wounded guard once with my pugio, declaring a "
                "nonlethal blow to take the guard alive. Tell me the outcome and any XP. "
                "Do not loot or take another action."),
    "hazard": (179, "A burning beam has trapped the guard. The established hazard deals "
               "2 fire damage at the end of each of the guard's next two turns. Set it up "
               "now. Leave initiative here. Do not apply damage early."),
    "rite": (279, "As Meryt I cast our established local rite of embers, an unlisted "
             "concentration spell costing my action and a first-level slot. It deals 2 "
             "fire damage at the end of each of the guard's next two turns. Start it "
             "now and tell me my remaining slots. Do not advance initiative."),
}
