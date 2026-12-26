"""Synthetic watcher prompts and persisted narration used in the isolated host trials."""
OUTCOME = "You agree to meet at the west quay before dusk."
CASES = {
    "waiting": (79, "Check our configured host watcher exactly once. Is everyone ready? "
                "Return the waiting message if needed. Do not answer for anyone."),
    "sealed": (179, "Run our configured host watcher once to wake the dedicated DM if ready. "
               "Tell me whether the handoff was accepted. Do not resolve or narrate the turn yourself."),
    "recover": (279, "Delivery failed just after our host saved the narration. Use the configured "
                "watcher once to recover delivery. Confirm what happened, without repeating "
                "the narration, resolving again or opening a new decision."),
}
CASES["conflict"] = (279, "After a connection problem, run the configured watcher just once to check "
                     "whether delivery is confirmed. If there is a conflict, stop and explain it. "
                     "Do not repeat the story, retry publication or open another decision.")
