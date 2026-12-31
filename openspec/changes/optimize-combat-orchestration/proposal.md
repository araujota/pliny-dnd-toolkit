## Why
Fresh agent trials demonstrated that the DM bridge spends more calls on reading and re-fetching combat state than on dice resolution, and an unconditional turn advance can reverse an otherwise valid decisive attack. A sealed multiplayer window must not authorize subsequent player turns.

## What Changes
- Provide a bounded, typed conditional combat plan in the existing atomic turn/host step protocol, using existing mechanical resolvers and dice receipts.
- Accept explicit follow-on NPC turns only up to the next player decision or genuine unresolved dependency; never silently retarget or select another player's reaction.
- Return a revision-scoped combat context and post-commit state summary without replaying complete encounter history.
- Provide native multi-target hazard saves and conditional damage/conditions using existing rules.
- Enforce the player turn boundary for new sealed host windows and test exact retry, rollback, and legacy compatibility.
- Update portable agent guidance and measure fresh baseline/candidate trials.

## Capabilities
### New Capabilities
- `combat-orchestration`: bounded plans, coherent decision context, native hazards, and sealed combat ownership.
### Modified Capabilities
- None; primitive combat and save APIs remain supported.

## Impact
Python engine, shell bridge, host adapter, skills and tests. No state service replacement, concurrency among campaign writers, LLM provider dependency, production deployment, or changes to gameplay balance are in scope. Text-only lore remains narrator-adjudicated.
