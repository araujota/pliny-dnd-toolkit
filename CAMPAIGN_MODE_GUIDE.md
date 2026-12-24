# Campaign Mode - Quick Start Guide

## How to Enter the Campaign

### Option 1: Using the Launcher (Recommended)

```bash
python ~/dm-engine/campaign_launcher.py
```

This will show a welcome screen and launch the interactive campaign mode controller.

### Option 2: Using the CLI Directly

```bash
python ~/dm-engine/campaign_cli.py
```

### Option 3: From Python Code

```python
import sys
sys.path.insert(0, str(Path.home() / "dm-engine"))

from campaign_mode_manager import CampaignModeManager

manager = CampaignModeManager()
campaign = manager.enter_mode()
print(f"Entered: {campaign['campaign_name']}")
```

## Available Commands

Once in the campaign mode controller, use these commands:

### Basic Commands
- `/enter [campaign_id]` - Enter campaign mode (loads most recent or specific campaign)
- `/exit` - Exit campaign mode and save state
- `/status` - Show current campaign status
- `/list` - List all available campaigns
- `/help` - Show all available commands
- `/quit` - Exit campaign mode and quit

### Campaign Management
- `/create <campaign_name>` - Create a new campaign
- `/enter campaign_20261213_190739` - Enter a specific campaign

### Character Management
- `/characters` - Show character roster
- `/character <name>` - Set active character

### Session Management
- `/sessions` - Show session history
- `/session <summary>` - Add a new session

### Story Tracking
- `/hooks` - Show plot hooks (active and completed)

## Example Workflow

```bash
$ python ~/dm-engine/campaign_launcher.py

================================================================================
  PLINY HISTORICAL CAMPAIGN SETTING
  Campaign Mode Controller
================================================================================

Enter and exit the Pliny Historical Campaign Setting mode.
Track your campaign progress and always pick up where you left off.

Quick Start:
  /enter          - Enter most recent campaign
  /list           - List all campaigns
  /create <name>  - Create new campaign
  /help           - Show all commands
  /quit           - Exit and quit

================================================================================

================================================================================
PLINY HISTORICAL CAMPAIGN SETTING - MODE CONTROLLER
================================================================================

Welcome to the Pliny Historical Campaign Setting!
Type /help for available commands.

campaign> /list
Available campaigns (2):

  The Gladiator's Path
    ID: campaign_20261213_200748
    Sessions: 3
    Characters: 2
    Last session: 2026-12-13T20:07:48

  Test Campaign: The Merchant's Journey
    ID: campaign_20261213_200738
    Sessions: 0
    Characters: 0
    Last session: 2026-12-13T20:07:38

campaign> /enter campaign_20261213_200748
✓ Entered campaign: The Gladiator's Path
  Campaign ID: campaign_20261213_200748
  Sessions: 3
  Characters: 2
  Active character: char_20261213_200748

You are now in Pliny Historical Campaign mode.
Type /help for available commands.

campaign> /status
Campaign: The Gladiator's Path
Description: Created on 2026-12-13 20:07:48
Status: active
Session count: 3
Last session: 2026-12-13T20:07:48
Active character: char_20261213_200748
Character count: 2
Current arc: None
Active plot hooks: 2
Completed plot hooks: 1

campaign> /characters
Character roster (2):

  Marcus Valerius → ACTIVE
    Class: Fighter
    Race: Roman
    Level: 1
    Background: Gladiator
    Alignment: Chaotic Good

  Aelia Drusilla
    Class: Rogue
    Race: Roman
    Level: 1
    Background: Thief
    Alignment: Neutral Good

campaign> /hooks
Plot hooks:
  Active: 2
  Completed: 1

Active hooks:
  • The Mysterious Patron (ID: hook_002)
    Who is the patron offering freedom? What do they want?
    Priority: medium

  • The Patron's Identity (ID: hook_003)
    Discover who the mysterious patron really is and their true motives
    Priority: high

Completed hooks:
  ✓ Escape from Capua (ID: hook_001)

campaign> /session The party discovered that the mysterious patron is actually a Roman senator who wants to use them to overthrow a corrupt official.
✓ Added session #4
  Location: None
  Date: 2026-12-13T20:15:30

campaign> /exit
✓ Exited campaign: The Gladiator's Path
  Character: Marcus Valerius
  State saved successfully.

campaign> /quit
✓ Exited campaign: The Gladiator's Path
  Character: Marcus Valerius
  State saved successfully.
Goodbye!
```

## Creating Your First Campaign

```bash
campaign> /create "My Epic Adventure"
✓ Created campaign: My Epic Adventure
  Campaign ID: campaign_20261213_201500

Use /enter to start playing.

campaign> /enter
✓ Entered campaign: My Epic Adventure
  Campaign ID: campaign_20261213_201500
  Sessions: 0
  Characters: 0
  Active character: None

You are now in Pliny Historical Campaign mode.
Type /help for available commands.
```

## Creating a Character

Create a character using `/createpc` with JSON options or the Python API:

```python
from campaign_mode_manager import CampaignModeManager

manager = CampaignModeManager()
manager.enter_mode()

character = manager.create_character(
    "Marcus Valerius",
    "miles",
    "romani",
    ability_scores={"method": "standard_array", "base_scores": {
        "strength": 15, "dexterity": 14, "constitution": 13,
        "intelligence": 12, "wisdom": 10, "charisma": 8
    }}
)
```

## Integration with Game Master

As the Game Master, you can use the campaign mode to:

1. **Track campaign progress**: Use `/status` to see current state
2. **Manage characters**: Use `/characters` to see roster
3. **Track story**: Use `/hooks` to see plot hooks
4. **Log sessions**: Use `/session` to add session summaries
5. **Switch campaigns**: Use `/enter` to switch between campaigns
6. **Set game time**: Use `manager.set_game_time()` to advance in-game clock
7. **Set world flags**: Use `manager.set_world_flag()` to toggle narrative events (e.g., `vesuvius_rumbling`)
8. **Get turn context**: Call `manager.get_turn_context()` before narrating — the assembler produces region, wind, planetary hour, creature, humor, condition, flag, and language blocks that the DM must incorporate.

## Context-Driven Narration Workflow

Before each turn in Pliny mode:

1. **Call `get_turn_context()`** — returns a formatted string with all active blocks
2. **Read the blocks** — region (climate/terrain/element), wind (mechanical effects), planetary hour (DC bonuses), creatures (habitat-filtered), humor (dominant temperament), conditions, flags, languages
3. **Incorporate into narration** — never contradict injected blocks; use them as the sensory and mechanical baseline
4. **Apply mechanical effects** — planetary-hour DC modifiers, wind exhaustion saves, humoral ability bonuses

See `CAMPAIGN_MODE_README.md` → "Context Assembler" for the full block table and API usage.

## Tips

1. **Always exit properly**: Use `/exit` or `/quit` to save your state
2. **Check status**: Use `/status` to see where you are
3. **List campaigns**: Use `/list` to see available campaigns
4. **Track story**: Use `/hooks` to see plot hooks
5. **Log sessions**: Use `/session` to add session summaries

## Troubleshooting

### Can't enter campaign
- Check that campaigns exist: `/list`
- Create a new campaign: `/create <name>`
- Check campaign ID is correct

### Can't exit campaign
- Make sure you're in a campaign: `/status`
- Use `/exit` or `/quit`

### Can't find character
- Check character roster: `/characters`
- Use exact character name (case-insensitive)

### State not saving
- Always use `/exit` or `/quit` to save
- Check that campaign directory is writable
- Check campaign file exists

## Next Steps

1. **Create a campaign**: `/create "My Campaign"`
2. **Enter the campaign**: `/enter`
3. **Create characters**: Use Python API
4. **Play sessions**: `/session <summary>`
5. **Track story**: `/hooks`
6. **Exit when done**: `/exit`

## Files

- `campaign_launcher.py` - Main launcher with welcome screen
- `campaign_cli.py` - CLI interface with commands
- `campaign_mode_manager.py` - Core campaign management logic
- `campaign_mode_config.json` - Configuration file
- `campaigns/` - Campaign files directory
- `campaigns/templates/` - Template files

## Command Reference

| Command | Description | Example |
|---------|-------------|---------|
| `/enter` | Enter most recent campaign | `/enter` |
| `/enter <id>` | Enter specific campaign | `/enter campaign_20261213_190739` |
| `/exit` | Exit and save | `/exit` |
| `/status` | Show status | `/status` |
| `/list` | List campaigns | `/list` |
| `/create <name>` | Create campaign | `/create "My Campaign"` |
| `/characters` | Show roster | `/characters` |
| `/character <name>` | Set active character | `/character "Marcus Valerius"` |
| `/sessions` | Show history | `/sessions` |
| `/session <summary>` | Add session | `/session The party fought...` |
| `/hooks` | Show plot hooks | `/hooks` |
| `/help` | Show help | `/help` |
| `/quit` | Exit and quit | `/quit` |