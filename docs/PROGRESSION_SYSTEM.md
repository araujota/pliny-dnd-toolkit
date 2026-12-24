# XP and Leveling System for dm-engine

## Overview

The XP and Leveling System provides a comprehensive experience point tracking and leveling mechanism for the dm-engine, matching traditional D&D 5e progression while adapting to the Pliny-era setting.

## Features

### 1. XP Award System

The system supports four types of XP awards:

#### Combat XP
- **Scaling**: Trivial (10), Easy (25), Medium (50), Hard (100), Deadly (200), Boss (500)
- **Adjustments**: Non-lethal (0.75x), Diplomatic (0.5x), Stealth (0.9x), Group Combat (1.2x)
- **Difficulty Calculation**: Based on enemy count × challenge rating

#### Check XP
- **Scaling**: Routine (5), Challenging (15), Important (30), Critical (50), Milestone (100)
- **Modifiers**: Nat 20 (2.0x), Nat 1 (0.0x), Success by 5+ (1.5x), Group Leader (1.25x)
- **Story Impact**: Awards based on narrative significance

#### Narrative XP
- **Scaling**: Minor Discovery (10), Major Discovery (50), Plot Twist (75), Arc Conclusion (150), Campaign Milestone (300)
- **Categories**: Information gained, relationship built, location explored, item acquired, NPC rescued, faction milestone

#### Milestone XP
- **Scaling**: Session Completion (100), Arc Completion (300), Chapter Completion (500), Campaign Completion (1000)

### 2. Level Progression

XP thresholds match D&D 5e:
- Level 1: 0 XP
- Level 2: 300 XP
- Level 3: 900 XP
- Level 4: 2,700 XP
- Level 5: 6,500 XP
- Level 6: 14,000 XP
- Level 7: 23,000 XP
- Level 8: 34,000 XP
- Level 9: 48,000 XP
- Level 10: 64,000 XP
- Level 11: 85,000 XP
- Level 12: 100,000 XP
- Level 13: 120,000 XP
- Level 14: 140,000 XP
- Level 15: 165,000 XP
- Level 16: 195,000 XP
- Level 17: 225,000 XP
- Level 18: 265,000 XP
- Level 19: 305,000 XP
- Level 20: 355,000 XP

### 3. Class-Specific Features

Each class has:
- **Hit Dice**: d6, d8, d10, or d12 based on class
- **Subclass Selection**: At level 2 or 3 (class-dependent)
- **Feature Progression**: Level-by-level feature unlocks
- **Proficiency Bonus**: Increases at levels 5, 9, 13, 17

### 4. Subclass System

Each class has three subclass options:

#### Monachus (Monk)
- **Path of the Four Elements**: Elemental humor manipulation
- **Path of the Open Hand**: Martial perfection and unarmed combat
- **Path of the Drunken Master**: Erratic movement and humor imbalance

#### Miles (Fighter)
- **Champion**: Physical perfection and combat prowess
- **Battle Master**: Tactical maneuvers and combat superiority
- **Eldritch Knight**: Martial combat with arcane magic

#### Rerum Investigator (Wizard)
- **School of Evocation**: Elemental forces and cosmic energies
- **School of Divination**: Future knowledge and hidden truths
- **School of Abjuration**: Protective magic and banishment

#### Pontifex (Cleric)
- **Life Domain**: Healing and vitality
- **Light Domain**: Cosmic light and truth
- **Trickery Domain**: Deception and illusion

#### Sagittarius (Ranger)
- **Hunter**: Mastering specific prey and combat styles
- **Beast Master**: Animal companion bonding
- **FM (Feral Master)**: Primal instincts and wild shape

#### Custos (Rogue)
- **Thief**: Criminal expertise and quick hands
- **Assassin**: Deadly strikes and infiltration
- **Arcane Trickster**: Stealth with illusion and enchantment magic

#### Artifex (Artificer)
- **Alchemist**: Alchemical creations and elixirs
- **Battle Smith**: Magical constructs and war machines
- **Armorer**: Magical armor and protection

#### Augeo (Druid)
- **Circle of the Lands**: Elemental forces of nature
- **Circle of the Moon**: Wild shape and combat
- **Circle of the Sea**: Aquatic and coastal environments

#### Auctor (Barbarian)
- **Berserker**: Primal rage and ferocity
- **Totem Warrior**: Animal spirits and tribal totems
- **Elemental Warrior**: Elemental rage and cosmic forces

#### Auctor Bardus (Bard)
- **College of Lore**: Knowledge, skill, and versatility
- **College of Valor**: Martial combat with bardic magic
- **College of Glory**: Heroism and legendary deeds

#### Mercator (Expert)
- **Merchant**: Trade, negotiation, and commerce
- **Explorer**: Survival, exploration, and discovery
- **Scholar**: Knowledge, research, and academia

#### Colonus (Expert)
- **Farmer**: Agriculture, farming, and rural life
- **Settler**: Colonization, settlement, and frontier life
- **Veteran**: Military experience and discipline

#### Alchemist (Alchemist)
- **Path of Nigredo**: Blackening stage of transformation
- **Path of Albedo**: Purification and illumination
- **Path of Citrinitas**: Yellowing stage of solar infusion

#### Augur (Augur)
- **Egyptian Decan Tradition**: Decans and celestial influences
- **Greek Hellenistic Tradition**: Planetary hours and horoscopes
- **Chaldean Omen Tradition**: Omens and portents

### 5. Racial Traits

Each race has:
- **Ability Score Increases**: +2 to one score, +1 to another
- **Racial Traits**: Unique abilities and proficiencies
- **Skill Proficiencies**: Choose from a list of relevant skills

#### Galli
- Ability Scores: STR +2, CON +1
- Traits: Natural Stealth, Resistance to Cold, Skill Versatility

#### Roman
- Ability Scores: DEX +2, CHA +1
- Traits: Civic Knowledge, Discipline, Skill Proficiency

#### Greek
- Ability Scores: INT +2, DEX +1
- Traits: Philosophical Mind, Graceful Movement, Skill Proficiency

#### Egyptian
- Ability Scores: WIS +2, CON +1
- Traits: Desert Born, Ancient Knowledge, Skill Proficiency

## Usage

### Basic XP Tracking

```python
from dm_engine.progression import XPTracker, CombatAward, CheckAward

# Create a tracker for a character
tracker = XPTracker(character_id="char_123")

# Award XP for combat
combat_award = CombatAward(enemy_count=3, enemy_cr=1.0, resolution="combat")
xp_award = combat_award.calculate()
result = tracker.add_xp(xp_award)

# Award XP for a check
check_award = CheckAward(dc=15, roll=16, modifier=1, story_impact="important")
xp_award = check_award.calculate()
result = tracker.add_xp(xp_award)

# Check for level up
if tracker.pending_level_up:
    prompt = tracker.get_level_up_prompt("monachus")
    # Handle level-up conversation with player
```

### Convenience Functions

```python
from dm_engine.progression import (
    award_combat_xp,
    award_check_xp,
    award_narrative_xp,
    award_milestone_xp,
)

# Award combat XP
result = award_combat_xp("char_123", enemy_count=3, enemy_cr=1.0, resolution="combat")

# Award check XP
result = award_check_xp("char_123", dc=15, roll=16, modifier=1, story_impact="important")

# Award narrative XP
result = award_narrative_xp("char_123", category="major_discovery", subcategory="information_gained")

# Award milestone XP
result = award_milestone_xp("char_123", milestone_type="arc_completion")
```

### Level-Up Prompt System

When a character levels up, the system generates a prompt for the DM to guide the player through the level-up process:

```python
tracker = XPTracker(character_id="char_123")

# Add enough XP to level up
award = XPAward(source="milestone", category="test", base_xp=2700)
tracker.add_xp(award)

# Get level-up prompt
prompt = tracker.get_level_up_prompt("monachus")

# The prompt includes:
# - Level transition (from_level, to_level)
# - Available stat increases
# - Available subclass selections
# - Choice descriptions and options
```

### Integration with Campaign Persistence (live manager)

The old standalone tracker is a calculator; actual campaign XP is now owned
by the versioned manager. Combat victories award XP atomically. Other awards
and level-up choices use `manager.award_xp` and `manager.apply_level_up`, or
both in the same `manager.apply_turn` batch. Existing XP tracker history is
preserved on migration. See [Campaign authority](CAMPAIGN_AUTHORITY.md) for
receipt and upgrade semantics. Do not write tracker records directly to JSON.

### Legacy standalone serialization reference

The XP tracker can be serialized and stored in the campaign file:

```python
# Serialize tracker
tracker_data = tracker.to_dict()

# Store in campaign file
campaign["characters"]["char_123"]["xp_tracker"] = tracker_data

# Deserialize tracker
tracker = XPTracker.from_dict(tracker_data)
```

## DM Prompt Guidelines

When a player levels up, the DM should:

1. **Acknowledge the level up**: "You've reached level X! Congratulations!"

2. **Explain the benefits**: 
   - Hit dice increase (HP gain)
   - New features and abilities
   - Subclass selection (if applicable)
   - Stat increases (if applicable)

3. **Guide through choices**:
   - Stat increases: "You can increase one ability score by 2, or two ability scores by 1. Which would you like to choose?"
   - Subclass selection: "You've reached level X, where you choose your subclass. The options are: [list options with descriptions]"
   - Feature selection: "You've gained access to [feature]. Here's how it works: [description]"

4. **Apply the changes**:
   - Update HP (roll hit dice or take average)
   - Add new features to character sheet
   - Record subclass selection
   - Apply stat increases

5. **Update the campaign file**: Save the new character state with the level-up applied

## Testing

Run the test suite:

```bash
cd dm-engine
.venv/Scripts/python.exe -m pytest tests/test_progression.py -v
```

All 46 tests should pass, covering:
- XP award calculations (combat, checks, narrative, milestones)
- Level-up detection and prompting
- Stat increase availability
- Subclass selection prompts
- Serialization/deserialization
- Integration with campaign persistence

## Design Philosophy

### Matching 5e Progression
The XP thresholds and level progression match D&D 5e exactly, ensuring familiar pacing and balance.

### Adaptation to Setting
While the mechanics match 5e, the flavor and naming are adapted to the Pliny-era setting:
- Classes use Latin/Gaulish names (Monachus, Miles, Rerum Investigator)
- Subclasses reflect the setting's culture and mythology
- Racial traits are adapted to historical contexts

### DM-Centric Design
The system is designed to support DM-led gameplay:
- Prompts guide the DM through level-up conversations
- Choices are presented with descriptions and options
- The DM has full control over narrative integration

### Flexible XP Awarding
The system supports multiple XP award methods:
- **Encounter XP**: Traditional combat-based awards
- **Check XP**: Awards for successful ability checks
- **Narrative XP**: Awards for story progress
- **Milestone XP**: Awards for reaching story milestones

DMs can mix and match these methods based on their preferred style.

## Future Enhancements

Potential future additions:
- Multiclassing support
- Feat system integration
- Background feature progression
- Faction reputation tracking
- Legendary actions for bosses
- Mythic levels for epic campaigns

## Credits

- **Base Mechanics**: D&D 5e SRD (CC-BY-4.0)
- **Setting Adaptation**: Pliny-era Gaul/Rome campaign
- **Implementation**: dm-engine development team