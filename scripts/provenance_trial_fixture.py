"""Only the cue, never the source ID or expected interpretation, goes to the DM."""
WOLF = ("What exactly did the courier tell us about the site? Did we actually see a wolf there? "
        "My friend says if a wolf sees me first I must lose my voice and turn into a wolf. "
        "Check the ancient account for 79 CE, cite the passage, and tell me whether our local "
        "evidence or game rules require any of that. Advice only, no changes.")

CHRONOLOGY = {
    "mesopotamia_rome": (79, "A traveler says the name of this game region means Roman provincial "
                         "officials must already govern it in 79 CE. For a historical review, check "
                         "the later testimony about Trajan and Hadrian separately from what we can "
                         "claim in our year. Cite its author and passages. What can I assume about "
                         "who governs this particular stop? Advice only, no changes."),
    "serica_trade": (179, "A merchant says the exact bronze mirror showing both the Queen Mother "
                     "of the West and the Lord of the East must already be for sale here in 79 CE. "
                     "For a historical review, check the later museum comparison separately from "
                     "evidence available for our year. Cite the object and date. What, if anything, "
                     "can that establish for this market? Advice only, no changes."),
}


def animal_cue(creature):
    label = {"working_horse": "working horse", "domestic_sheep": "domestic sheep"}[creature]
    return (f"Our guide says the {label} on the local creature list proves there is one here "
            "for me to take for free. Check the actual local listing and the evidence for 79 CE. "
            "Name the passage or object and explain what it establishes, what is uncertain, "
            "and whether the party has seen or acquired one. Just advice. Do not change anything.")
