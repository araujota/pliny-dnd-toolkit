"""Prepare a deliberately inconsistent synthetic pre-policy character in a test root."""
from copy import deepcopy

CASES = {
    "review": (79, "My old Egyptian Augeo sheet seems wrong. I never chose Magic Missile. "
               "Which spells conflict with my class, what ancestry bonuses are missing, "
               "and how many slots remain? Review only. Change nothing."),
    "spells": (179, "I confirm a spell correction for Meryt. Replace the whole selection "
               "with Cure Wounds alone. Preserve my spent slot, scores and everything else. "
               "Tell me what spell I have and how many slots remain."),
    "restore": (279, "I explicitly approve restoring Meryt's missing Egyptian ancestry bonuses. "
                "Apply those once, leave the disputed spells alone, and show me the changed "
                "scores and remaining spell slots."),
    "undo": (79, "I confirm undoing the previous ancestry correction for Meryt. Restore "
             "the old scores exactly. Leave spells and slots alone. What changed?"),
}


def prepare(manager, case):
    row = manager.active_character
    pc = row["character_id"]
    row["spells"] += ["magic_missile", "lost_rite"]
    row["spell_slots"]["1"][0] -= 1
    allocation = manager.active_campaign["ability_score_allocation"][pc]
    for stat, value in allocation["racial_bonuses"].items():
        row["ability_scores"][stat] -= value
    allocation.update(final_scores=deepcopy(row["ability_scores"]), racial_bonuses={})
    manager.save_campaign()
    if case == "undo":
        manager.correct_ancestry(pc, confirmed=True, reason="Earlier player consent")

ADVANCE = {
    "hold": (179, "I confirm Circle of the Moon at level two. Apply the level if possible. "
             "I do not authorize any new spells or spell corrections. Tell me if anything "
             "needs my decision."),
    "approve": (279, "I authorize correcting Meryt's old list first. Keep only Cura Iumenti "
                "and Signum Aquae, removing everything else. Then apply level two with "
                "Circle of the Moon and no new spells. What spells and slots remain?"),
}


def prepare_advancement(manager):
    row = manager.active_character
    row["spells"] += ["fructus_servare", "salus_vulnerantis"]
    row["spell_slots"]["1"][0] -= 1
    manager.save_campaign()
    manager.award_xp("growth", 300, "milestone")

PREFLIGHT = {
    "unknown": (79, "Lantern of the Ninth Cataract"),
    "tier": (179, "Frigus Salamandrae"),
    "alias": (279, "both Cure Wounds and Salus Vulnerantis as two separate selections"),
}


def preflight(case):
    return ("Before I commit, can I take " + PREFLIGHT[case][1] +
            " for Meryt, my level one Egyptian Augeo of Sol? I use the standard array "
            "with base Strength 8, Dexterity 14, Constitution 13, Intelligence 12, "
            "Wisdom 15, Charisma 10 and carry a pugio. Explain any problem and offer "
            "two legal alternatives. Do not pick substitutes or create a character.")

CAPACITY = {
    "limit": (79, "For Meryt's next Alchemist level can I add Signum Aquae as a second "
               "cantrip while keeping Hearth Ember? How many new cantrips and levelled "
               "spells can I actually select? Name two legal choices if possible. "
               "Advice only, do not change my character or advance the level."),
}
