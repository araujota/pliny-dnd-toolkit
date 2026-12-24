# Campaign Mode System

**Version:** 1.0.0  
**Last Updated:** 2026-12-14

## Overview

The Campaign Mode System allows you to enter and exit the Pliny Historical Campaign Setting as a "mode" and track your campaign progress so you can always pick up where you left off with the same character in the same story.

## Features

### 1. Mode Entry/Exit
- **Enter Mode**: Load a campaign and restore its state
- **Exit Mode**: Save current state and exit
- **Switch Campaign**: Switch between multiple campaigns

### 2. Campaign Persistence
- Campaign state saved to JSON files
- Auto-save on exit and campaign switch
- Manual save support
- Campaign history tracking

### 3. Character Management
- Multiple characters per campaign
- Character roster with full stats
- Active character selection
- Character retirement and history

### 4. Story State Tracking
- Current arc tracking
- Active and completed plot hooks
- NPC relationships
- Faction reputation
- Quest tracking
- Discovered locations
- Unlocked achievements

### 5. Session Tracking
- Session history with summaries
- Session duration tracking
- Event logging
- Combat encounter tracking
- Loot and quest tracking

## Files

### Configuration
- `campaign_mode_config.json` - Main mode configuration
- `campaigns/` - Directory for campaign files
- `campaigns/templates/` - Template files for campaigns, characters, sessions

### Manager
- `campaign_mode_manager.py` - Python module for campaign mode management

### Campaign Files
- `campaigns/campaign_YYYYMMDD_HHMMSS.json` - Individual campaign files
- `campaigns/campaign_YYYYMMDD_HHMMSS_backup.json` - Backup files (if enabled)

## Usage

### Basic Usage

```python
from campaign_mode_manager import CampaignModeManager

# Initialize manager
manager = CampaignModeManager()

# Create a new campaign
campaign = manager.create_campaign(
    "My Campaign",
    "A thrilling adventure in the Roman Empire"
)

# Create a character
character = manager.create_character(
    "Marcus Aemilius",
    "miles",
    "romani",
    ability_scores={"method":"standard_array","base_scores":{"strength":15,"dexterity":14,"constitution":13,"intelligence":12,"wisdom":10,"charisma":8}}
)

# Add a session
session = manager.add_session(
    "The party arrived in Rome...",
    location="Rome, Italia"
)

# Add plot hooks
manager.add_plot_hook({
    "hook_id": "hook_001",
    "title": "The Grain Supply Mystery",
    "description": "Investigate the mysterious illness",
    "status": "active",
    "priority": "high"
})

# Exit mode (saves automatically)
manager.exit_mode(save=True)

# Re-enter mode (loads most recent campaign)
manager.enter_mode()
```

### Advanced Usage

```python
from campaign_mode_manager import CampaignModeManager

# Initialize manager
manager = CampaignModeManager()

# List all campaigns
campaigns = manager.list_campaigns()
for campaign in campaigns:
    print(f"{campaign['campaign_name']} ({campaign['campaign_id']})")

# Enter a specific campaign
manager.enter_mode(campaign_id="campaign_20261213_190739")

# Get campaign status
status = manager.get_campaign_status()
print(f"Active campaign: {status['campaign_name']}")
print(f"Session count: {status['session_count']}")

# Set active character
manager.set_active_character("char_20261213_190739")

# Add NPC relationship
manager.add_npc_relationship(
    "Senator Cornelius",
    "ally",
    "Provided quest for grain supply investigation"
)

# Add faction reputation
manager.add_faction_reputation(
    "Roman Senate",
    50,
    "Successfully resolved grain supply crisis"
)

# Complete a plot hook
manager.complete_plot_hook("hook_001")

# Save campaign manually
manager.save_campaign()

# Exit mode
manager.exit_mode(save=True)
```

## Campaign Structure

### Campaign File Structure
```json
{
  "campaign_id": "campaign_20261213_190739",
  "campaign_name": "The Pliny Campaign",
  "campaign_description": "A semi-fantastical historical fiction campaign",
  "created_date": "2026-12-13T19:07:39",
  "last_session_date": "2026-12-13T19:15:00",
  "current_session": null,
  "campaign_mode": "pliny_historical_campaign",
  "settings": {
    "era": "flavian_dynasty",
    "starting_region": "italia",
    "starting_date": "79 CE",
    "difficulty": "standard",
    "magic_level": "high",
    "hybrid_species_enabled": true,
    "elemental_magic_enabled": true,
    "astrology_enabled": true
  },
  "characters": {
    "active_character_id": "char_20261213_190739",
    "roster": [...],
    "retired_characters": []
  },
  "story": {
    "current_arc": null,
    "active_plot_hooks": [...],
    "completed_plot_hooks": [...],
    "npc_relationships": [...],
    "faction_reputation": [...],
    "quests": [...],
    "discovered_locations": [...],
    "unlocked_achievements": []
  },
  "game_state": {
    "session_count": 2,
    "total_playtime_hours": 0,
    "milestones": [...],
    "combat_encounters": [...],
    "trades": [],
    "diplomatic_actions": [],
    "game_time": {
      "day_of_week": "Tuesday",
      "hour": 7,
      "season": "summer"
    },
    "world_flags": {
      "vesuvius_rumbling": true
    }
  },
  "notes": {
    "dm_notes": "",
    "player_notes": "",
    "session_recaps": []
  }
}
```

### Character Structure
```json
{
  "character_id": "char_20261213_190739",
  "character_name": "Marcus Aemilius",
  "character_class": "Fighter",
  "character_race": "Human",
  "character_level": 1,
  "character_background": "Soldier",
  "character_alignment": "Lawful Good",
  "player_name": null,
  "created_date": "2026-12-13T19:07:39",
  "last_played_date": "2026-12-13T19:15:00",
  "status": "active",
  "ability_scores": {
    "strength": 16,
    "dexterity": 12,
    "constitution": 14,
    "intelligence": 10,
    "wisdom": 11,
    "charisma": 13
  },
  "humor_dominance": "sanguine",
  "elemental_affinity": "balanced",
  "skills": [],
  "languages": [],
  "equipment": [],
  "spells": [],
  "features_traits": [],
  "backstory": "",
  "personality_traits": "",
  "ideals_...ions": "",
  "bonds": "",
  "flaws": "",
  "campaign_history": [],
  "achievements": [],
  "relationships": []
}
```

### Session Structure
```json
{
  "session_id": "session_20261213_190739",
  "session_number": 1,
  "session_date": "2026-12-13T19:07:39",
  "session_duration_hours": 0,
  "participants": [],
  "location": "Rome, Italia",
  "summary": "The party arrived in Rome...",
  "events": [],
  "combat_encounters": [],
  "roleplay_encounters": [],
  "loot_acquired": [],
  "quests_completed": [],
  "quests_started": [],
  "npcs_met": [],
  "decisions_made": [],
  "cliffhangers": [],
  "next_session_preview": ""
}
```

## Integration with World Lore

The campaign mode system integrates with the Pliny world lore data:

1. **Regions**: Campaign starting location uses region IDs from `regions.json`
2. **Peoples**: Character races and backgrounds use people IDs from `peoples.json`
3. **Classes**: Character classes use `pliny_classes.json` (Miles, Aestimator, Medicus, Ignis, Operarius — with patron deity assignments)
4. **Spells**: Spell lists use `pliny_spells.json` (Ignis Orbis, Terra Firma, Aquae Vita, Ventus Vis, Mundus Nexus + ritual spells)
5. **Weapons/Items**: Equipment uses `pliny_weapons_items.json` (spatha, pilum, scutum, gladius)
6. **Patrons**: Deity worship uses `pliny_patrons.json` (Jupiter, Neptune, Minerva, Ceres, Vulcan, Mercury, Venus, Diana, Apollo, Sol, Luna, Caelestia)
7. **Languages**: Character languages use `pliny_languages.json` (Latin, Greek, Punic, Gaulish, Germanic, Egyptian, Aramaic + 10 hybrid dialects)
8. **Creatures**: Combat encounters use creature stats from `natural_history.json`
9. **Hybrid Species**: Hybrid species encounters use stats from `hybrid_species.json`
10. **Historical Timeline**: Campaign era and events use data from `historical_timeline.json`
11. **Naming Conventions**: NPC names use conventions from `naming_conventions.json`
12. **Cosmology**: Elemental magic and astrology use data from `cosmology.json` (Chaldean order, planetary hours, elemental table)
13. **Gameplay Integration**: All systems tie together via `gameplay_integration.json`

## Context Assembler (5e Retrofit)

The context assembler (`src/dm_engine/context_assembler.py`) produces deterministic, data-driven blocks that the DM must incorporate into narration each turn. Call `CampaignModeManager.get_turn_context()` before narrating.

### Block Types

| Block | Source | Priority | Description |
|-------|--------|----------|-------------|
| Region | `regions.json` | 90 (fixed) | Description, climate, terrain, elemental affinity |
| Wind | `gameplay_integration.json` | 75 | Active wind with mechanical effects |
| Planetary Hour | `cosmology.json` | 70 | Ruling planet, favors, avoid, DC modifiers |
| Creatures | `natural_history.json` + `hybrid_species.json` | 65 | Habitat-filtered creature roster |
| Humor | Character state | 60 | Dominant humoral effects |
| Conditions | Character state | 55 | Active conditions with duration |
| Flags | `game_state.world_flags` | 50 | Active narrative world flags |
| Languages | `pliny_languages.json` | 40 | Languages present in region |
| Narrative | Sliding window | 30 | Recent narrative history (oldest drops first) |

### Usage

```python
from campaign_mode_manager import CampaignModeManager

manager = CampaignModeManager()
manager.enter_mode(campaign_id="campaign_20261213_212503")

# Set game time and world flags
manager.set_game_time(day_of_week="Tuesday", hour=7, season="summer")
manager.set_world_flag("vesuvius_rumbling", True)

# Get assembled context (deterministic — same inputs → same bytes)
context = manager.get_turn_context()
print(context)

# Override region for scene changes
context_germania = manager.get_turn_context(region_id="germania_magna")
```

### Budget Management

The assembler respects a token budget (default 4000, hard cap 80%). When the budget is exceeded:
1. Fixed sections (region) are never truncated
2. Narrative history is a sliding window — oldest turns drop first
3. Lowest-priority sections are dropped entirely

### Determinism Guarantee

Same inputs → same output bytes. This makes the context reproducible for testing, logging, and replay. No randomness in block generation — wind selection and planetary hour are pure functions of region/season/time.

## Best Practices

### For Players
1. **Always exit mode properly** - Use `manager.exit_mode(save=True)` to save your progress
2. **Create backups** - Manually backup campaign files periodically
3. **Track your character** - Update character stats, equipment, and backstory as you play
4. **Log sessions** - Add session summaries to track your story

### For DMs
1. **Create detailed campaigns** - Use descriptive campaign names and descriptions
2. **Track plot hooks** - Use `add_plot_hook` and `complete_plot_hook` to manage story threads
3. **Manage relationships** - Use `add_npc_relationship` to track NPC interactions
4. **Update faction reputation** - Use `add_faction_reputation` to track faction standing
5. **Log sessions** - Add detailed session summaries with events, loot, and decisions

## Troubleshooting

### Campaign Not Found
- Check that campaign file exists in `campaigns/` directory
- Verify campaign ID is correct
- Check that campaign file is valid JSON

### Character Not Found
- Check that character is in campaign roster
- Verify character ID is correct
- Check that character file is valid JSON

### State Not Persisting
- Ensure `save=True` is passed to `exit_mode()`
- Check that campaign file is writable
- Verify campaign file is valid JSON

### Mode Not Entering
- Check that at least one campaign exists
- Verify campaign file is valid JSON
- Check that campaign mode configuration is correct

## Future Enhancements

Potential future additions:
1. **Campaign Import/Export** - Import/export campaigns for sharing
2. **Campaign Templates** - Pre-made campaign templates
3. **Character Templates** - Pre-made character templates
4. **Session Scheduling** - Schedule and track campaign sessions
5. **Campaign Analytics** - Statistics and analytics for campaigns
6. **Multiplayer Support** - Support for multiple players per campaign
7. **Campaign Migration** - Migrate campaigns between versions
8. **Campaign Backups** - Automated backup system
9. **Campaign Sync** - Sync campaigns across devices
10. **Campaign Sharing** - Share campaigns with other users

## Credits

**System Design:** dm-engine project  
**Implementation:** Python 3.14.9  
**Data Format:** JSON  
**Last Updated:** 2026-12-14