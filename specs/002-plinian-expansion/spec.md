# Plinian expansion

1. A DM needs a substantial, source-traceable bestiary and spellbook plan for every one of the 32 campaign regions. Specify at least two new creature profiles and three original spells per region. Reject duplicates and unlocated motifs. Distinguish attested material, ancient reports, conflicting voices, later analogies and fictional mechanics. No new content goes into the shipped catalog on the strength of a design pitch alone.
2. A character builder needs exclusive spells and strong caster identities. Check all 14 classes, subclass exceptions, tiers, costs, concentration, AI behavior and persistence. Full casters own the highest circles. Cover utility, social and exploratory effects as well as combat.
3. A player on a journey longer than three days must meet at least one DM-chosen interruption before arrival, including travel in parts and unlisted modes. Vary its timing deterministically. The player may engage or decline. A restarted DM must know where the journey paused. No free XP, time, arrival, duplicated interruption or mandatory combat. At exactly 72 hours existing travel remains unchanged.

Deliver the two expansion plans in OpenSpec, implement the travel rule now, and verify in synthetic saves. The user paused live trials.

An atomic batch may not guess an encounter ID and resolve the interruption before returning control to the player.

Allow journeys to and from named campaign locations in validated regions. A later edit cannot redirect an in-progress trip.

## Implementation request
Ship the regional catalog and class access through campaign play. Enforce long travel interruptions and verify with isolated automated tests. Live trials remain paused.
