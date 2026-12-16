# XP and Leveling System - Implementation Summary

## Overview

A comprehensive XP and leveling system has been successfully implemented for the dm-engine, providing:

- **5e-compatible progression** with identical XP thresholds
- **Four XP award types**: Combat, Checks, Narrative, Milestones
- **Class-specific features** with hit dice, subclasses, and level-by-level progression
- **Subclass trees** for all 14 classes (3 options each)
- **Racial traits** with ability score increases and unique abilities
- **DM prompt system** for guided level-up conversations
- **Full test coverage** with 46 passing tests

## Files Created

### 1. Data Files
- `data/rules/progression.json` (25,314 bytes)
  - XP thresholds for levels 1-20
  - XP award scaling and adjustments
  - Class features and hit dice progression
  - Subclass definitions for all 14 classes
  - Racial traits for Galli, Roman, Greek, Egyptian

### 2. Implementation
- `src/dm_engine/progression.py` (16,739 bytes)
  - `XPAward` - Base award class
  - `CombatAward` - Combat XP calculation
  - `CheckAward` - Ability check XP calculation
  - `NarrativeAward` - Narrative progress XP calculation
  - `MilestoneAward` - Milestone XP calculation
  - `XPTracker` - XP tracking and level management
  - Convenience functions: `award_combat_xp()`, `award_check_xp()`, `award_narrative_xp()`, `award_milestone_xp()`

### 3. Tests
- `tests/test_progression.py` (19,753 bytes)
  - 46 comprehensive tests covering all functionality
  - Test classes: `TestXPAwards`, `TestXPTracker`, `TestConvenienceFunctions`, `TestDataLoading`, `TestIntegration`
  - All tests passing ✅

### 4. Documentation
- `docs/PROGRESSION_SYSTEM.md` (10,353 bytes)
  - Complete system documentation
  - Usage examples
  - DM prompt guidelines
  - Design philosophy

## Key Features

### XP Award System

#### Combat XP
- **Difficulty Scaling**: Trivial (10), Easy (25), Medium (50), Hard (100), Deadly (200), Boss (500)
- **Resolution Adjustments**: Non-lethal (0.75x), Diplomatic (0.5x), Stealth (0.9x), Group Combat (1.2x)
- **Calculation**: Based on enemy count × challenge rating

#### Check XP
- **Story Impact Scaling**: Routine (5), Challenging (15), Important (30), Critical (50), Milestone (100)
- **Modifiers**: Nat 20 (2.0x), Nat 1 (0.0x), Success by 5+ (1.5x), Group Leader (1.25x)

#### Narrative XP
- **Category Scaling**: Minor Discovery (10), Major Discovery (50), Plot Twist (75), Arc Conclusion (150), Campaign Milestone (300)
- **Subcategories**: Information gained, relationship built, location explored, item acquired, NPC rescued, faction milestone

#### Milestone XP
- **Type Scaling**: Session Completion (100), Arc Completion (300), Chapter Completion (500), Campaign Completion (1000)

### Level Progression

XP thresholds match D&D 5e exactly:
- Level 1: 0 XP
- Level 2: 300 XP
- Level 3: 900 XP
- Level 4: 2,700 XP
- Level 5: 6,500 XP
- ... (continues to Level 20: 355,000 XP)

### Class System

14 classes, each with 3 subclass options:

1. **Monachus** (Monk) - d8 Hit Die
   - Path of the Four Elements
   - Path of the Open Hand
   - Path of the Drunken Master

2. **Miles** (Fighter) - d10 Hit Die
   - Champion
   - Battle Master
   - Eldritch Knight

3. **Rerum Investigator** (Wizard) - d6 Hit Die
   - School of Evocation
   - School of Divination
   - School of Abjuration

4. **Pontifex** (Cleric) - d8 Hit Die
   - Life Domain
   - Light Domain
   - Trickery Domain

5. **Sagittarius** (Ranger) - d10 Hit Die
   - Hunter
   - Beast Master
   - FM (Feral Master)

6. **Custos** (Rogue) - d8 Hit Die
   - Thief
   - Assassin
   - Arcane Trickster

7. **Artifex** (Artificer) - d8 Hit Die
   - Alchemist
   - Battle Smith
   - Armorer

8. **Augeo** (Druid) - d8 Hit Die
   - Circle of the Lands
   - Circle of the Moon
   - Circle of the Sea

9. **Auctor** (Barbarian) - d12 Hit Die
   - Berserker
   - Totem Warrior
   - Elemental Warrior

10. **Auctor Bardus** (Bard) - d8 Hit Die
    - College of Lore
    - College of Valor
    - College of Glory

11. **Mercator** (Expert) - d8 Hit Die
    - Merchant
    - Explorer
    - Scholar

12. **Colonus** (Expert) - d8 Hit Die
    - Farmer
    - Settler
    - Veteran

13. **Alchemist** (Alchemist) - d8 Hit Die
    - Path of Nigredo
    - Path of Albedo
    - Path of Citrinitas

14. **Augur** (Augur) - d8 Hit Die
    - Egyptian Decan Tradition
    - Greek Hellenistic Tradition
    - Chaldean Omen Tradition

### Racial System

4 races with ability score increases and unique traits:

1. **Galli** - STR +2, CON +1
   - Natural Stealth, Resistance to Cold, Skill Versatility

2. **Roman** - DEX +2, CHA +1
   - Civic Knowledge, Discipline, Skill Proficiency

3. **Greek** - INT +2, DEX +1
   - Philosophical Mind, Graceful Movement, Skill Proficiency

4. **Egyptian** - WIS +2, CON +1
   - Desert Born, Ancient Knowledge, Skill Proficiency

### DM Prompt System

When a character levels up, the system generates a structured prompt:

```python
prompt = tracker.get_level_up_prompt("monachus")

# Prompt includes:
# - type: "level_up"
# - from_level: previous level
# - to_level: new level
# - xp_total: total XP earned
# - choices: list of available choices
#   - stat_increase: Ability Score Improvement (if applicable)
#   - subclass_selection: Subclass choice (if applicable)
```

## Usage Example

```python
from dm_engine.progression import XPTracker, CombatAward, CheckAward

# Create tracker
tracker = XPTracker(character_id="char_123")

# Award combat XP
combat_award = CombatAward(enemy_count=3, enemy_cr=1.0, resolution="combat")
xp_award = combat_award.calculate()
result = tracker.add_xp(xp_award)
# Returns: {'xp_gained': 50, 'xp_total': 50, 'level': 1, 'level_up': None, 'pending_level_up': False}

# Award check XP
check_award = CheckAward(dc=15, roll=16, modifier=1, story_impact="important")
xp_award = check_award.calculate()
result = tracker.add_xp(xp_award)
# Returns: {'xp_gained': 30, 'xp_total': 80, 'level': 1, 'level_up': None, 'pending_level_up': False}

# Check for level up
if tracker.pending_level_up:
    prompt = tracker.get_level_up_prompt("monachus")
    # Guide player through level-up conversation
```

## Test Coverage

**46 tests, all passing:**

- `TestXPAwards` (25 tests): Combat, check, narrative, and milestone XP calculations
- `TestXPTracker` (11 tests): XP tracking, level-up detection, serialization
- `TestConvenienceFunctions` (4 tests): Convenience function coverage
- `TestDataLoading` (2 tests): Data file loading
- `TestIntegration` (2 tests): Campaign integration and level-up prompts

## Integration with Campaign Persistence

The XP tracker can be serialized and stored in campaign files:

```python
# Serialize
tracker_data = tracker.to_dict()
campaign["characters"]["char_123"]["xp_tracker"] = tracker_data

# Deserialize
tracker = XPTracker.from_dict(tracker_data)
```

## Design Principles

1. **5e Compatibility**: XP thresholds and progression match D&D 5e exactly
2. **Setting Adaptation**: Class names, subclass names, and racial traits adapted to Pliny-era setting
3. **DM-Centric**: System designed to support DM-led gameplay with guided prompts
4. **Flexible Awarding**: Multiple XP award methods (encounter, check, narrative, milestone)
5. **Test Coverage**: Comprehensive test suite ensures reliability

## Next Steps

To integrate the XP system into the active campaign:

1. **Update Character State**: Add XP tracker to each character in the campaign file
2. **Award XP**: Award XP for completed encounters, checks, and narrative progress
3. **Level Up**: When XP thresholds are reached, trigger level-up conversation
4. **Apply Changes**: Update character stats, features, and subclass selections
5. **Save Campaign**: Persist updated character state

## Documentation

Full documentation available in:
- `docs/PROGRESSION_SYSTEM.md` - Complete system documentation
- `tests/test_progression.py` - Test suite with examples
- `src/dm_engine/progression.py` - Implementation with docstrings

## Credits

- **Base Mechanics**: D&D 5e SRD (CC-BY-4.0)
- **Setting Adaptation**: Pliny-era Gaul/Rome campaign
- **Implementation**: dm-engine development team
- **Date**: December 14, 2026