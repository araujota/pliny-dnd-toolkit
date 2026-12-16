#!/usr/bin/env python3
"""
Campaign Mode CLI Interface
Enter and exit Pliny Historical Campaign Setting mode with simple commands
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Add dm-engine to path
dm_engine_dir = Path.home() / "dm-engine"
sys.path.insert(0, str(dm_engine_dir))

from campaign_mode_manager import CampaignModeManager

def print_banner():
    """Print campaign mode banner"""
    print("=" * 80)
    print("PLINY HISTORICAL CAMPAIGN SETTING - MODE CONTROLLER")
    print("=" * 80)
    print()

def print_help():
    """Print help information"""
    print("""
Available Commands:
  /enter [campaign_id]     - Enter campaign mode (loads most recent or specific campaign)
  /exit                    - Exit campaign mode and save state
  /status                  - Show current campaign status
  /list                    - List all available campaigns
  /create [name]           - Create new campaign
  /characters              - Show character roster
  /character [name]        - Set active character
  /sessions                - Show session history
  /session                 - Add new session
  /hooks                   - Show plot hooks
  /help                    - Show this help message
  /quit                    - Exit campaign mode and quit

Examples:
  /enter                   - Enter most recent campaign
  /enter campaign_20261213_190739  - Enter specific campaign
  /create "My New Campaign" - Create new campaign
  /character "Marcus Valerius" - Set active character
""")

def cmd_enter(manager, args):
    """Handle /enter command"""
    campaign_id = args[0] if args else None
    
    try:
        if campaign_id:
            campaign = manager.enter_mode(campaign_id=campaign_id)
        else:
            campaign = manager.enter_mode()
        
        print(f"✓ Entered campaign: {campaign['campaign_name']}")
        print(f"  Campaign ID: {campaign['campaign_id']}")
        print(f"  Sessions: {campaign['game_state']['session_count']}")
        print(f"  Characters: {len(campaign['characters']['roster'])}")
        print(f"  Active character: {campaign['characters']['active_character_id']}")
        print()
        print("You are now in Pliny Historical Campaign mode.")
        print("Type /help for available commands.")
        
    except ValueError as e:
        print(f"✗ Error: {e}")
        print("Use /list to see available campaigns, or /create to make a new one.")

def cmd_exit(manager, args):
    """Handle /exit command"""
    try:
        exit_summary = manager.exit_mode(save=True)
        print(f"✓ Exited campaign: {exit_summary['campaign_name']}")
        print(f"  Character: {exit_summary['character_name']}")
        print(f"  State saved successfully.")
        
    except Exception as e:
        print(f"✗ Error: {e}")

def cmd_status(manager, args):
    """Handle /status command"""
    status = manager.get_campaign_status()
    
    if status['status'] == 'inactive':
        print("Not in campaign mode.")
        print("Use /enter to enter a campaign.")
        return
    
    print(f"Campaign: {status['campaign_name']}")
    print(f"Description: {status['campaign_description']}")
    print(f"Status: {status['status']}")
    print(f"Session count: {status['session_count']}")
    print(f"Last session: {status['last_session_date']}")
    print(f"Active character: {status['active_character_id']}")
    print(f"Character count: {status['character_count']}")
    print(f"Current arc: {status['current_arc'] or 'None'}")
    print(f"Active plot hooks: {status['active_plot_hooks']}")
    print(f"Completed plot hooks: {status['completed_plot_hooks']}")

def cmd_list(manager, args):
    """Handle /list command"""
    campaigns = manager.list_campaigns()
    
    if not campaigns:
        print("No campaigns found.")
        print("Use /create to make a new campaign.")
        return
    
    print(f"Available campaigns ({len(campaigns)}):")
    print()
    
    for campaign in campaigns:
        print(f"  {campaign['campaign_name']}")
        print(f"    ID: {campaign['campaign_id']}")
        print(f"    Sessions: {campaign['session_count']}")
        print(f"    Characters: {campaign['character_count']}")
        print(f"    Last session: {campaign['last_session_date']}")
        print()

def cmd_create(manager, args):
    """Handle /create command"""
    if not args:
        print("Usage: /create <campaign_name>")
        return
    
    campaign_name = " ".join(args)
    
    try:
        campaign = manager.create_campaign(
            campaign_name,
            f"Created on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        print(f"✓ Created campaign: {campaign['campaign_name']}")
        print(f"  Campaign ID: {campaign['campaign_id']}")
        print()
        print("Use /enter to start playing.")
        
    except Exception as e:
        print(f"✗ Error: {e}")

def cmd_characters(manager, args):
    """Handle /characters command"""
    if not manager.active_campaign:
        print("Not in campaign mode. Use /enter first.")
        return
    
    roster = manager.active_campaign['characters']['roster']
    
    if not roster:
        print("No characters in roster.")
        return
    
    print(f"Character roster ({len(roster)}):")
    print()
    
    for char in roster:
        active_marker = " → ACTIVE" if char['character_id'] == manager.active_campaign['characters']['active_character_id'] else ""
        print(f"  {char['character_name']}{active_marker}")
        print(f"    Class: {char['character_class']}")
        print(f"    Race: {char['character_race']}")
        print(f"    Level: {char['character_level']}")
        print(f"    Background: {char['character_background']}")
        print(f"    Alignment: {char['character_alignment']}")
        print()

def cmd_character(manager, args):
    """Handle /character command"""
    if not args:
        print("Usage: /character <character_name>")
        return
    
    character_name = " ".join(args)
    
    if not manager.active_campaign:
        print("Not in campaign mode. Use /enter first.")
        return
    
    # Find character by name
    for char in manager.active_campaign['characters']['roster']:
        if char['character_name'].lower() == character_name.lower():
            try:
                manager.set_active_character(char['character_id'])
                print(f"✓ Active character set to: {char['character_name']}")
                return
            except Exception as e:
                print(f"✗ Error: {e}")
                return
    
    print(f"✗ Character '{character_name}' not found in roster.")

def cmd_sessions(manager, args):
    """Handle /sessions command"""
    if not manager.active_campaign:
        print("Not in campaign mode. Use /enter first.")
        return
    
    session_history = manager.active_campaign.get('session_history', [])
    
    if not session_history:
        print("No sessions recorded yet.")
        return
    
    print(f"Session history ({len(session_history)}):")
    print()
    
    for session in session_history:
        print(f"  Session #{session['session_number']} - {session['session_date']}")
        print(f"    Location: {session['location']}")
        print(f"    Summary: {session['summary'][:100]}...")
        print()

def cmd_session(manager, args):
    """Handle /session command"""
    if not args:
        print("Usage: /session <summary>")
        return
    
    summary = " ".join(args)
    
    try:
        session = manager.add_session(summary)
        print(f"✓ Added session #{session['session_number']}")
        print(f"  Location: {session['location']}")
        print(f"  Date: {session['session_date']}")
        
    except Exception as e:
        print(f"✗ Error: {e}")

def cmd_hooks(manager, args):
    """Handle /hooks command"""
    if not manager.active_campaign:
        print("Not in campaign mode. Use /enter first.")
        return
    
    story = manager.active_campaign['story']
    active_hooks = story['active_plot_hooks']
    completed_hooks = story['completed_plot_hooks']
    
    print(f"Plot hooks:")
    print(f"  Active: {len(active_hooks)}")
    print(f"  Completed: {len(completed_hooks)}")
    print()
    
    if active_hooks:
        print("Active hooks:")
        for hook in active_hooks:
            print(f"  • {hook['title']} (ID: {hook['hook_id']})")
            print(f"    {hook['description']}")
            print(f"    Priority: {hook['priority']}")
            print()
    
    if completed_hooks:
        print("Completed hooks:")
        for hook in completed_hooks:
            print(f"  ✓ {hook['title']} (ID: {hook['hook_id']})")
            print()

def cmd_quit(manager, args):
    """Handle /quit command"""
    cmd_exit(manager, args)
    print("Goodbye!")
    sys.exit(0)

def main():
    """Main CLI loop"""
    manager = CampaignModeManager()
    
    print_banner()
    print("Welcome to the Pliny Historical Campaign Setting!")
    print("Type /help for available commands.")
    print()
    
    # Check if already in a campaign
    status = manager.get_campaign_status()
    if status['status'] == 'active':
        print(f"Currently in campaign: {status['campaign_name']}")
        print()
    
    while True:
        try:
            # Get user input
            user_input = input("campaign> ").strip()
            
            if not user_input:
                continue
            
            # Parse command
            if user_input.startswith('/'):
                parts = user_input[1:].split()
                if not parts:
                    continue
                
                command = parts[0].lower()
                args = parts[1:]
                
                # Execute command
                if command == 'enter':
                    cmd_enter(manager, args)
                elif command == 'exit':
                    cmd_exit(manager, args)
                elif command == 'status':
                    cmd_status(manager, args)
                elif command == 'list':
                    cmd_list(manager, args)
                elif command == 'create':
                    cmd_create(manager, args)
                elif command == 'characters':
                    cmd_characters(manager, args)
                elif command == 'character':
                    cmd_character(manager, args)
                elif command == 'sessions':
                    cmd_sessions(manager, args)
                elif command == 'session':
                    cmd_session(manager, args)
                elif command == 'hooks':
                    cmd_hooks(manager, args)
                elif command == 'help':
                    print_help()
                elif command == 'quit':
                    cmd_quit(manager, args)
                else:
                    print(f"✗ Unknown command: /{command}")
                    print("Type /help for available commands.")
            else:
                print(f"✗ Invalid input: {user_input}")
                print("Commands start with /. Type /help for available commands.")
        
        except KeyboardInterrupt:
            print("\n")
            cmd_exit(manager, args=[])
            print("Goodbye!")
            break
        
        except EOFError:
            print("\n")
            cmd_exit(manager, args=[])
            print("Goodbye!")
            break

if __name__ == "__main__":
    main()