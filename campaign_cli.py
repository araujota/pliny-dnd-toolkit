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
dm_engine_dir = Path(__file__).resolve().parent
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
  /context                 - Render the current agent turn context
  /turn <key> <revision> <JSON operations> - Commit all agent-turn writes atomically
  /createpc <JSON object>  - Create PC (name, class, race, ability_scores, etc.)
  /characterexport <id>   - Read a detached portable character passport
  /characterdeparture <key> - Recover a previously committed transfer passport
  /region <id>             - Record current region (no travel simulation)
  /catalog <kind> [id]     - List or inspect exact authored lore entries
  /search <kind> <terms>   - Search the bible, books, sources or catalog IDs
  /regional <kind>        - Resolve current region’s content for a catalog kind
  /rule <spell|item> <id>  - Look up a campaign-versioned rule
  /profile <creature-id>   - Show detailed strength/action/reward profile
  /npc <key> <level> [JSON build] - Persist a regional named NPC
  /actor <id>             - Inspect a saved combat actor
  /encounter <key> [JSON options] - Generate a regional encounter
  /boss <key> [JSON options] - Generate named boss and encounter
  /dungeonfight <key> <room> [count] - Start/resume the current cell's fixed encounter
  /combat <key>           - Inspect persisted combat state
  /act <key> <action-key> <actor> <target> <action> <distance>
  /advance <key> <turn-key> <actor> <round>
  /disengage <key>         - End encounter without granting victory
  /enemyloot <key> <enemy> - Claim accessible defeated opponent
  /dungeonroll <event-key> [JSON options] - Roll discovery once on an adventure
  /dungeontypes - List common and local types
  /dungeon <key> [JSON options] - Generate a named procedural dungeon on demand
  /dungeonenter <key> | /dungeonmove <move-key> <cell> | /dungeonexit
  /dungeonlook | /dungeonmap <key> - Current room / full GM-only ground truth
  /dungeonnote <note-key> <text> - Record durable cell event
  /dungeonrest <key> <rest-key> [JSON options] - Safe short rest or outside long rest
  /dungeon <key> <location-id> <tier> <rooms> - Legacy explicit caches
  /dungeonloot <key> <container-id> - Claim accessible dungeon cache
  /candidate <seed> <key> [max_cr] - Deterministic regional creature candidate
  /loot <container_id> <type> - Claim an accessible container once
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
    print(f"State schema/revision: {status['schema_version']}/{status['revision']}")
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
    manager._refresh()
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
        print(f"    ID: {char['character_id']}")
        print(f"    Class: {char['character_class']}")
        print(f"    Race: {char['character_race']}")
        print(f"    Level: {char['character_level']}")
        print(f"    Background: {char['character_background']}")
        print(f"    Alignment: {char['character_alignment']}")
        print()

def cmd_character(manager, args):
    """Handle /character command"""
    manager._refresh()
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
    manager._refresh()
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
    manager._refresh()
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

def cmd_context(manager, args):
    """Show the same context available to a Python agent."""
    print(manager.get_turn_context())


def cmd_region(manager, args):
    if len(args) != 1:
        raise ValueError("Usage: /region <region_id>")
    print(f"Current region: {manager.set_current_region(args[0])}")


def cmd_catalog(manager, args):
    if len(args) not in (1, 2):
        raise ValueError("Usage: /catalog <kind> [id]")
    catalog = manager.get_world_catalog()
    result = catalog.lookup(*args) if len(args) == 2 else catalog.ids(args[0])
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_search(manager, args):
    if len(args) < 2:
        raise ValueError("Usage: /search <kind> <terms>")
    result = manager.get_world_catalog().search(args[0], " ".join(args[1:]))
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_regional(manager, args):
    if len(args) != 1 or not manager.active_campaign:
        raise ValueError("Usage in campaign: /regional <creature|patron|spell|magic_item|item|people|hybrid|location|faction|dungeon_type>")
    campaign = manager.active_campaign
    region = campaign["game_state"].get("current_region") or campaign["settings"]["starting_region"]
    result = manager.get_world_catalog().regional_content(region, args[0])
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_rule(manager, args):
    from dataclasses import asdict
    if len(args) != 2 or args[0] not in ("spell", "item"):
        raise ValueError("Usage: /rule <spell|item> <id>")
    rules = manager.get_rules_data()
    result = (rules.get_spell if args[0] == "spell" else rules.get_item)(args[1])
    if result is None:
        raise ValueError(f"Unknown {args[0]}: {args[1]}")
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))


def cmd_candidate(manager, args):
    if len(args) not in (2, 3):
        raise ValueError("Usage: /candidate <seed> <key> [max_cr]")
    if not manager.active_campaign:
        raise ValueError("No active campaign")
    campaign = manager.active_campaign
    region = campaign["game_state"].get("current_region") or campaign["settings"]["starting_region"]
    result = manager.get_world_catalog().suggest_creature(
        region, seed=int(args[0]), encounter_key=args[1],
        max_cr=float(args[2]) if len(args) == 3 else None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_loot(manager, args):
    if len(args) != 2:
        raise ValueError("Usage: /loot <container_id> <container_type>")
    print(json.dumps(manager.claim_container_loot(*args), ensure_ascii=False, indent=2))


def cmd_mechanical(manager, command, args):
    def expect(n, usage):
        if len(args)!=n:
            raise ValueError("Usage: /"+command+" "+usage)

    if command=="profile":
        expect(1,"<creature-id>"); result=manager.get_world_catalog().creature_profile(args[0])
    elif command=="npc":
        if len(args)<2: raise ValueError("Usage: /npc <key> <level> [JSON build]")
        build=json.loads(" ".join(args[2:])) if len(args)>2 else {}
        if not isinstance(build,dict): raise ValueError("Build options must be a JSON object")
        result=manager.generate_named_npc(args[0],level=int(args[1]),**build)
    elif command=="actor":
        expect(1,"<id>"); result=manager.get_mechanical_actor(args[0])
    elif command=="encounter":
        if not args: raise ValueError("Usage: /encounter <key> [JSON options]")
        options=json.loads(" ".join(args[1:])) if len(args)>1 else {}
        if not isinstance(options,dict): raise ValueError("Encounter options must be a JSON object")
        result=manager.start_regional_encounter(args[0],**options)
    elif command=="boss":
        if not args: raise ValueError("Usage: /boss <key> [JSON options]")
        options=json.loads(" ".join(args[1:])) if len(args)>1 else {}
        if not isinstance(options,dict): raise ValueError("Boss options must be a JSON object")
        result=manager.start_named_boss_encounter(args[0],**options)
    elif command=="dungeonfight":
        if len(args) not in (2,3):raise ValueError("Usage: /dungeonfight <key> <room> [count]")
        result=manager.start_dungeon_encounter(args[0],int(args[1]),count=int(args[2]) if len(args)==3 else None)
    elif command=="combat":
        expect(1,"<key>"); result=manager.get_mechanical_encounter(args[0])
    elif command=="act":
        expect(6,"<key> <action-key> <actor> <target> <action> <distance>")
        result=manager.resolve_combat_action(*args[:5],distance_ft=int(args[5]))
    elif command=="advance":
        expect(4,"<key> <turn-key> <actor> <round>")
        result=manager.advance_combat_turn(args[0],args[1],actor_id=args[2],round_no=int(args[3]))
    elif command=="disengage":
        expect(1,"<key>");result=manager.finish_mechanical_encounter(args[0])
    elif command=="enemyloot":
        expect(2,"<key> <enemy>");result=manager.claim_enemy_loot(*args,accessible_remains=True)
    elif command in {"dungeon","dungeonroll"}:
        if not args: raise ValueError("Usage: /"+command+" <key> [JSON options]")
        if command=="dungeon" and len(args)==4 and not args[1].startswith("{"):
            result=manager.create_regional_dungeon(args[0],args[1],tier=int(args[2]),rooms=int(args[3]))
        else:
            options=json.loads(" ".join(args[1:])) if len(args)>1 else {}
            if not isinstance(options,dict): raise ValueError("Options must be a JSON object")
            result=(manager.generate_dungeon if command=="dungeon" else manager.discover_dungeon)(args[0],**options)
    elif command=="dungeontypes":
        expect(0,""); result=manager.get_dungeon_types()
    elif command=="dungeonenter":
        expect(1,"<key>"); result=manager.enter_dungeon(args[0])
    elif command=="dungeonmove":
        expect(2,"<move-key> <cell>"); result=manager.move_dungeon(*args)
    elif command=="dungeonexit":
        expect(0,""); result=manager.leave_dungeon()
    elif command=="dungeonlook":
        expect(0,""); result=manager.get_dungeon_room()
    elif command=="dungeonmap":
        expect(1,"<key>"); result=manager.get_dungeon_map(args[0])
    elif command=="dungeonrest":
        if len(args)<2: raise ValueError("Usage: /dungeonrest <key> <rest-key> [JSON options]")
        options=json.loads(" ".join(args[2:])) if len(args)>2 else {}
        if not isinstance(options,dict): raise ValueError("Rest options must be a JSON object")
        result=manager.rest_dungeon(args[0],args[1],**options)
    elif command=="dungeonnote":
        if len(args)<2: raise ValueError("Usage: /dungeonnote <note-key> <text>")
        result=manager.note_dungeon(args[0]," ".join(args[1:]))
    elif command=="dungeonloot":
        expect(2,"<key> <container-id>");result=manager.claim_dungeon_loot(*args,accessible=True)
    else: raise ValueError("Unknown mechanical command")
    print(json.dumps(result,ensure_ascii=False,indent=2))


def cmd_quit(manager, args):
    """Handle /quit command"""
    if manager.active_campaign:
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
                elif command in {"context", "region", "catalog", "rule", "candidate", "loot", "search", "regional"}:
                    handlers = {"context": cmd_context, "region": cmd_region,
                                "catalog": cmd_catalog, "rule": cmd_rule,
                                "candidate": cmd_candidate, "loot": cmd_loot, "search": cmd_search, "regional": cmd_regional}
                    try:
                        handlers[command](manager, args)
                    except (KeyError, ValueError) as error:
                        print(f"Error: {error}")
                elif command in {"characterexport", "characterdeparture"}:
                    try:
                        if len(args) != 1: raise ValueError("Supply an exact character ID or departure key")
                        result = manager.export_character(args[0]) if command == "characterexport" else manager.get_character_departure(args[0])
                        print(json.dumps(result, ensure_ascii=False, indent=2))
                    except (ValueError, KeyError, TypeError, OSError) as error:
                        print(f"Error: {error}")
                elif command in {"turn","createpc"}:
                    try:
                        if command=="turn":
                            if len(args)<3:raise ValueError("Usage: /turn <key> <revision> <JSON operations>")
                            result=manager.apply_turn(args[0],int(args[1]),json.loads(" ".join(args[2:])))
                        else:
                            options=json.loads(" ".join(args));result=manager.create_character(**options)
                        print(json.dumps(result,ensure_ascii=False,indent=2))
                    except (ValueError,KeyError,TypeError,OSError) as error:
                        print(f"Error: {error}")
                elif command in {"profile","npc","actor","encounter","boss","dungeonfight","combat","act","advance","disengage","enemyloot","dungeon","dungeonloot","dungeonroll","dungeontypes","dungeonenter","dungeonmove","dungeonexit","dungeonlook","dungeonmap","dungeonnote","dungeonrest"}:
                    from dm_engine.state import RuleViolationError
                    try:
                        cmd_mechanical(manager,command,args)
                    except (KeyError, ValueError, TypeError, RuleViolationError) as error:
                        print(f"Error: {error}")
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