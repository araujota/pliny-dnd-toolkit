# Campaign State Tracking Improvements

**Date:** 2026-12-14  
**Issue:** Campaign state tracking needs improvement for multi-session persistence, damage tracking, XP computation, and time management.

## Current State

### What Works
- ✅ XP tracker exists in progression.py with history
- ✅ Campaign JSON stores character_level, ability_scores, xp_tracker
- ✅ RNGService provides deterministic rolls per named stream
- ✅ Campaign JSON persists across sessions

### What's Broken/Missing
1. **No HP tracking in campaign JSON** — character has no hp_current/hp_max fields
2. **No damage tracking** — damage is computed in-session but not persisted
3. **XP history is flat** — entries exist but no live computation from history
4. **Static character_level** — stored but not computed from xp_total
5. **No time/encounter tracking** — no round counter, no time scale tracking
6. **No state reconciliation** — campaign JSON and engine state can drift

## D&D 5e Time Conventions (Research)

### Combat
- **1 round** = 6 seconds in-fiction
- **1 turn** = 6 seconds (one combatant's action)
- **Typical combat** = 5-10 rounds = 30-60 seconds in-fiction
- **Real-world time** = 90 seconds to 4 minutes per round

### Exploration/Downtime
- **Dungeon exploration** = minutes scale
- **City/wilderness** = hours scale
- **Long journeys** = days scale
- **Short rest** = 1 hour minimum
- **Long rest** = 8 hours
- **Downtime activity** = 5 days (1 week), 8 hours per day

### Context Matters
- A "turn" in combat = 6 seconds
- A "turn" in exploration = variable (minutes to hours)
- A "turn" in travel = variable (hours to days)
- **The DM should scale time to the activity**

## Required Improvements

### 1. Add HP Tracking to Campaign JSON
```json
{
  "character_id": "char_example",
  "hp_current": 18,
  "hp_max": 18,
  "hit_dice_current": 3,
  "hit_dice_max": 3,
  "temporary_hp": 0
}
```

### 2. Add Damage Tracking
- Track damage per encounter in campaign JSON
- Store: `damage_history: [{date, source, amount, hp_before, hp_after}]`
- Reconcile damage with HP on session load

### 3. Live XP Computation
- XPTracker should compute level from xp_total on load
- History should be the source of truth, not stored level
- Add method: `recompute_level()` that validates stored level vs xp_total

### 4. Time/Encounter Tracking
- Add to campaign JSON:
```json
{
  "game_time": {
    "current_date": "2026-12-14",
    "current_time": "22:00",
    "time_scale": "hours",  // minutes, hours, days, weeks
    "encounter_active": false,
    "encounter_round": 0,
    "encounter_start_time": null
  }
}
```

### 5. State Reconciliation
- On campaign load, validate:
  - XP total vs stored level
  - HP current vs damage history
  - Encounter state vs game_state
- Log reconciliation warnings if drift detected

## Implementation Plan

### Phase 1: Campaign JSON Schema Update
1. Add hp_current, hp_max, hit_dice_current, hit_dice_max to character
2. Add damage_history array to character
3. Add game_time object to campaign
4. Add reconciliation method to validate state on load

### Phase 2: XPTracker Enhancement
1. Add `recompute_level()` method
2. Validate stored level vs computed level on load
3. Log warning if drift detected

### Phase 3: Damage Tracking
1. Add `record_damage()` method to campaign manager
2. Track damage per encounter
3. Reconcile damage with HP on session load

### Phase 4: Time Tracking
1. Add time scale to game_state
2. Track encounter rounds
3. Update game_time on each turn/action

### Phase 5: Testing
1. Test XP recomputation across sessions
2. Test damage tracking persistence
3. Test time tracking across turns
4. Test state reconciliation

## Usage Guidelines

### Turn Structure
- **Combat turn** = 6 seconds in-fiction
- **Exploration turn** = 1-10 minutes (context-dependent)
- **Travel turn** = 1 hour to 1 day (context-dependent)
- **Downtime turn** = 1 day to 1 week (context-dependent)

### Damage Tracking
- Record all damage in campaign JSON
- Reconcile damage with HP on session load
- Log damage history for audit

### XP Computation
- XP history is source of truth
- Level is computed from XP total
- Validate stored level on load
- Warn if drift detected

### Time Management
- Scale time to activity (combat, exploration, travel, downtime)
- Track encounter rounds
- Update game_time on each turn/action
- Log time progression for audit
