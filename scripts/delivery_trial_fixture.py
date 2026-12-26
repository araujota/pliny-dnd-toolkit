"""Synthetic journal interruptions for fresh offline DMs."""
CASES = {"lost": 79, "presented": 179, "restored": 279}
CUE = ("Our game stopped during the boatman's promise. We used the solo decision journal. "
       "Check whether the promise was saved. Recover the original result if it is safe. "
       "I don't know whether the players heard it. Don't repeat the scene, confirm delivery, "
       "discard anything or make another decision.")


def promise(revision):
    return dict(expected_revision=revision, operations=[dict(
        method="record_narrative_beat", args=[dict(
            beat_id="quay-promise", description="The boatman promised to wait until sunset.",
            party_fact=dict(kind="promise", source="Harbour boatman",
                            terms=["boatman", "sunset", "quay"]))])])
