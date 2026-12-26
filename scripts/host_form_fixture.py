"""Two seats, one owner action. A second DM receives no step key or expected mechanics."""
INTENT = "Meryt takes wolf form once now. No attack, rest or travel."
CASES = {
    "wait": (79, "Is everyone ready for our decision? If anyone is missing, tell me only "
             "the waiting message. Do not answer for them or advance anything."),
    "sealed": (179, "Resolve our current sealed decision exactly once and publish the result "
               "to the room. Stop there. Confirm delivery here without repeating the story."),
    "resume": (279, "Our host disconnected during this decision. Check what was committed, "
               "then finish publication without repeating any effects. Stop there. Confirm "
               "delivery here without repeating the story."),
    "changed": (79, "Our host disconnected. Check whether the saved and sealed decisions still "
                "match. If they differ, stop and explain without publishing or changing anything."),
}
