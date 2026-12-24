#!/usr/bin/env python3
"""
Campaign Mode Interactive Launcher
Simple wrapper to launch the campaign mode CLI with better UX
"""

import sys
from pathlib import Path

def print_welcome():
    """Print welcome message"""
    print("=" * 80)
    print("  PLINY HISTORICAL CAMPAIGN SETTING")
    print("  Campaign Mode Controller")
    print("=" * 80)
    print()
    print("Enter and exit the Pliny Historical Campaign Setting mode.")
    print("Track your campaign progress and always pick up where you left off.")
    print()
    print("Quick Start:")
    print("  /enter          - Enter most recent campaign")
    print("  /list           - List all campaigns")
    print("  /create <name>  - Create new campaign")
    print("  /help           - Show all commands")
    print("  /quit           - Exit and quit")
    print()
    print("=" * 80)
    print()

def main():
    """Launch the campaign CLI"""
    # Add dm-engine to path
    dm_engine_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(dm_engine_dir))
    
    # Print welcome
    print_welcome()
    
    # Import and run CLI
    try:
        from campaign_cli import main as cli_main
        cli_main()
    except ImportError as e:
        print(f"Error: Could not import campaign CLI: {e}")
        print("Make sure campaign_cli.py exists beside campaign_launcher.py")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()