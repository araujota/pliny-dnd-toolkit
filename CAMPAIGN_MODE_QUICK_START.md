# Campaign Mode Quick Start Guide

## What You Can Do Now

You can now enter and exit the Pliny Historical Campaign Setting as a "mode" and track your campaign progress so you can always pick up where you left off with the same character in the same story.

## Quick Start

### 1. Enter the Campaign Mode

```python
from campaign_mode_manager import CampaignModeManager

# Initialize the manager
manager = CampaignModeManager()

# Enter the most recent campaign (or create a new one)
campaign = manager.enter_mode()
print(f"Entered: {campaign['campaign_name']}")
```

### 2. Create a Character

```python
# Create a new character
character = manager.create_character(
    "Marcus Aemilius",      # Character name
    "miles",              # Character class
    "romani",             # Culture
    ability_scores={"method":"standard_array","base_scores":{"strength":15,"dexterity":14,"constitution":13,"intelligence":12,"wisdom":10,"charisma":8}},
    character_background="Soldier",
    character_alignment="Lawful Good"
)
print(f"Created: {character['character_name']}")
```

### 3. Add a Session

```python
# Add a session summary
session = manager.add_session(
    "The party arrived in Rome and met with Senator Cornelius...",
    location="Rome, Italia",
    events=["Met Senator Cornelius", "Received quest"],
    npcs_met=["Senator Cornelius"]
)
print(f"Added session #{session['session_number']}")
```

### 4. Track Plot Hooks

```python
# Add a plot hook
manager.add_plot_hook({
    "hook_id": "hook_001",
    "title": "The Grain Supply Mystery",
    "description": "Investigate the mysterious illness",
    "status": "active",
    "priority": "high"
})

# Complete a plot hook later
manager.complete_plot_hook("hook_001")
```

### 5. Track NPC Relationships

```python
# Add an NPC relationship
manager.add_npc_relationship(
    "Senator Cornelius",
    "ally",
    "Provided quest for grain supply investigation"
)
```

### 6. Track Faction Reputation

```python
# Add or update faction reputation
manager.add_faction_reputation(
    "Roman Senate",
    50,
    "Successfully resolved grain supply crisis"
)
```

### 7. Exit the Mode

```python
# Exit the mode (saves automatically)
exit_summary = manager.exit_mode(save=True)
print(f"Exited: {exit_summary['campaign_name']}")
```

### 8. Re-enter the Mode (Pick Up Where You Left Off)

```python
# Re-enter the mode (loads most recent campaign)
campaign = manager.enter_mode()
print(f"Re-entered: {campaign['campaign_name']}")

# Your character, story state, and progress are all preserved!
status = manager.get_campaign_status()
print(f"Active character: {status['active_character_id']}")
print(f"Plot hooks: {status['active_plot_hooks']}")
```

## What Gets Saved

When you exit the mode, the following are saved:

1. **Campaign State**
   - Campaign name, description, settings
   - Current era, starting region, difficulty
   - Magic level, hybrid species enabled, etc.

2. **Character Roster**
   - All characters with full stats
   - Active character selection
   - Character history and achievements

3. **Story State**
   - Current arc
   - Active and completed plot hooks
   - NPC relationships
   - Faction reputation
   - Quests and discovered locations

4. **Game State**
   - Session count
   - Session history with summaries
   - Events, combat encounters, loot
   - Milestones and achievements

5. **Notes**
   - DM notes
   - Player notes
   - Session recaps

## Example Workflow

Here's a complete example of how to use the campaign mode:

```python
from campaign_mode_manager import CampaignModeManager

# Initialize manager
manager = CampaignModeManager()

# Create a new campaign
campaign = manager.create_campaign(
    "The Pliny Campaign",
    "A semi-fantastical historical fiction campaign in the Roman Empire era"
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
    "The party arrived in Rome and met with Senator Cornelius.",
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

# Add NPC relationship
manager.add_npc_relationship(
    "Senator Cornelius",
    "ally",
    "Provided quest for grain supply investigation"
)

# Exit mode (saves automatically)
manager.exit_mode(save=True)

# Later... re-enter mode (pick up where you left off)
manager.enter_mode()

# Your progress is preserved!
status = manager.get_campaign_status()
print(f"Campaign: {status['campaign_name']}")
print(f"Sessions: {status['session_count']}")
print(f"Plot hooks: {status['active_plot_hooks']}")
```

## Files

- `campaign_mode_config.json` - Mode configuration
- `campaign_mode_manager.py` - Python module for campaign management
- `campaigns/` - Directory for campaign files
- `campaigns/templates/` - Template files for campaigns, characters, sessions
- `CAMPAIGN_MODE_README.md` - Full documentation

## Next Steps

1. **Create your campaign** - Use `manager.create_campaign()` to create a new campaign
2. **Create your character** - Use `manager.create_character()` to create your character
3. **Play your campaign** - Use `manager.add_session()` to add session summaries
4. **Track your story** - Use `manager.add_plot_hook()`, `manager.add_npc_relationship()`, etc.
5. **Exit and re-enter** - Use `manager.exit_mode()` and `manager.enter_mode()` to pick up where you left off

## Tips

1. **Always exit properly** - Use `manager.exit_mode(save=True)` to save your progress
2. **Create backups** - Manually backup campaign files periodically
3. **Track your character** - Update character stats, equipment, and backstory as you play
4. **Log sessions** - Add session summaries to track your story
5. **Use plot hooks** - Track story threads with `manager.add_plot_hook()` and `manager.complete_plot_hook()`

## Integration with World Lore

The campaign mode system integrates with the Pliny world lore data:

- **Regions**: Campaign starting location uses region IDs from `regions.json`
- **Peoples**: Character races and backgrounds use people IDs from `peoples.json`
- **Creatures**: Combat encounters use creature stats from `natural_history.json`
- **Hybrid Species**: Hybrid species encounters use stats from `hybrid_species.json`
- **Historical Timeline**: Campaign era and events use data from `historical_timeline.json`
- **Naming Conventions**: NPC names use conventions from `naming_conventions.json`
- **Cosmology**: Elemental magic and astrology use data from `cosmology.json`
- **Gameplay Integration**: All systems tie together via `gameplay_integration.json`

## Questions?

- Check `CAMPAIGN_MODE_README.md` for full documentation
- Check `campaigns/templates/` for template files
- Check `campaign_mode_config.json` for configuration options
