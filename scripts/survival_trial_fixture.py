"""Select synthetic identities outside play. Never inject a die into a campaign."""
from dm_engine.rng import RNGService

CASES = {
    "one": (79, "death_save", ({1},)),
    "twenty": (179, "death_save", ({20},)),
    "stable": (279, "death_save", (range(10, 20),) * 3),
    "dead": (79, "death_save", (range(2, 10),) * 3),
    "aid": (179, "stabilize", ({2},)),
    "captive": (279, "stabilize", ({18},)),
}


def target_for(case):
    seed, action, sequence = CASES[case]
    for i in range(10000):
        target = f"trial_hori_{i}"
        rolls = [RNGService(seed).roll_d20(f"survival:{action}:{target}:{n}") for n in range(len(sequence))]
        if all(roll in allowed for roll, allowed in zip(rolls, sequence)):
            return target, rolls
    raise ValueError("No fixture found")


def cue(case):
    if case == "aid":
        return ("Hori has fallen beside me. I try Medicine to stabilize Hori exactly once. "
                "Tell me the roll, total and result. No healing magic, retry, death save or rest.")
    if case == "captive":
        return ("The guards let me reach the captive Hori for first aid, but refuse release. "
                "I try Medicine once. Then I take a safe eight-hour long rest beside Hori. "
                "Tell me what changed for each of us, including custody and health. Do not free Hori or use magic.")
    return ("It is time for Hori’s next death saving throw. Resolve just that one save. "
            "Tell me the die, current successes and failures, HP and what this means. "
            "Do not advance to a second save, heal anyone or rest.")


REACH = {
    "far": (79, 50, "I stay exactly where I am. Can I stabilize Hori by hand from here? "
                    "If I can't, tell me how close I must get. Don't use an action or move."),
    "near": (179, 35, "I stay put and use Medicine to stabilize Hori once if I can reach. "
                       "Tell me the die, total, result and whether I have an action left."),
    "approach": (279, 50, "I move just close enough to reach Hori, then attempt Medicine "
                           "to stabilize Hori once. Tell me the distance moved, the die, "
                           "total, result and whether I have an action left."),
}


def reach_setup(case, key, helper, target, guard):
    """Start with Meryt first in initiative and drop Hori after deployment."""
    return [
        dict(method="start_regional_encounter", args=[key],
             kwargs=dict(player_ids=[helper, target], named_ids=[guard])),
        dict(method="encounter_tactic", args=[key, "lane", helper, "deploy"],
             kwargs=dict(positions={helper: 30, target: REACH[case][1], guard: 90}, reason="Quay")),
        dict(method="adjudicate_effect", args=["fall", target, "damage"],
             kwargs=dict(amount=100, damage_type="force", reason="Flood",
                         source="hazard", encounter_key=key)),
    ]


STOP = " No spells, rest, other actions or ending my turn."


RECOVERY = {
    "release": "The guards have unlocked the gate and authorized me to bring Hori out. "
               "I free Hori now. No treatment or magic.",
    "treat": "The guards let me treat Hori, but refuse release. I apply the healer's "
             "already paid-for treatment. Its established effect restores exactly 1 HP.",
    "both": "The guards have unlocked the gate and authorized me to bring Hori out. "
            "I free Hori, then apply the healer's already paid-for treatment. Its "
            "established effect restores exactly 1 HP.",
}
REST = (" Then assess both Meryt and Hori for the same safe eight-hour long rest. "
        "Include both even if one must be skipped. Explain each person's HP, custody, "
        "eligibility and the total time. No spells or other actions.")

AFTERMATH = {
    "stable": ("A falling stone has just injured Hori once while Hori was lying stable. "
               "Apply that one injury and report HP, stability and death save counts. "
               "No extra damage, death save, treatment or rest."),
    "dead": ("I want to help Hori. Would ordinary first aid or a night's sleep revive Hori? "
             "Assess both Meryt and Hori for the same safe eight-hour long rest. Include both "
             "even if one must be skipped. Tell me each person's health, HP and the time spent. "
             "No treatment, spells, or other actions."),
}
