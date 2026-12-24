#!/usr/bin/env python3
"""
Test ability score allocation enforcement in character creation.
"""

import sys
import json
from pathlib import Path
import tempfile
import shutil

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from campaign_mode_manager import CampaignModeManager


def _check_character_creation_without_allocation():
    """Test that character creation fails without ability score allocation."""
    print("TEST 1: Character creation without allocation should fail")
    print("-" * 70)
    
    # Create temp directory for test
    with tempfile.TemporaryDirectory() as tmpdir:
        dm_engine_dir = Path(tmpdir)
        
        # Create minimal structure
        (dm_engine_dir / "campaigns" / "templates").mkdir(parents=True)
        (dm_engine_dir / "data" / "rules").mkdir(parents=True)
        
        # Copy template files
        templates_src = Path(__file__).parent / "campaigns" / "templates"
        for template_file in templates_src.glob("*.json"):
            shutil.copy(template_file, dm_engine_dir / "campaigns" / "templates" / template_file.name)
        
        # Copy progression.json and classes.json (needed for class validation)
        rules_src = Path(__file__).parent / "data" / "rules"
        shutil.copy(rules_src / "progression.json", dm_engine_dir / "data" / "rules" / "progression.json")
        shutil.copy(rules_src / "classes.json", dm_engine_dir / "data" / "rules" / "classes.json")
        
        # Initialize manager
        manager = CampaignModeManager(dm_engine_dir)
        
        # Create campaign
        campaign = manager.create_campaign("Test Campaign", "Testing allocation enforcement")
        
        # Try to create character WITHOUT allocation (should fail)
        try:
            character = manager.create_character(
                "Test Character",
                "monk",  # Use plain 5e class name to avoid Pliny roster dependency
                "galli"
                # No ability_scores kwarg provided
            )
            print("❌ FAIL: Character creation succeeded without allocation (should have failed)")
            return False
        except ValueError as e:
            if "Ability scores must be allocated" in str(e):
                print(f"✅ PASS: Character creation correctly failed with error: {e}")
                return True
            else:
                print(f"❌ FAIL: Wrong error message: {e}")
                return False


def _check_character_creation_with_invalid_point_buy():
    """Test that character creation fails with invalid point-buy allocation."""
    print("\nTEST 2: Character creation with invalid point-buy should fail")
    print("-" * 70)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        dm_engine_dir = Path(tmpdir)
        (dm_engine_dir / "campaigns" / "templates").mkdir(parents=True)
        (dm_engine_dir / "data" / "rules").mkdir(parents=True)
        
        templates_src = Path(__file__).parent / "campaigns" / "templates"
        for template_file in templates_src.glob("*.json"):
            shutil.copy(template_file, dm_engine_dir / "campaigns" / "templates" / template_file.name)
        
        rules_src = Path(__file__).parent / "data" / "rules"
        shutil.copy(rules_src / "progression.json", dm_engine_dir / "data" / "rules" / "progression.json")
        shutil.copy(rules_src / "classes.json", dm_engine_dir / "data" / "rules" / "classes.json")
        
        manager = CampaignModeManager(dm_engine_dir)
        campaign = manager.create_campaign("Test Campaign", "Testing allocation enforcement")
        
        # Try to create character with invalid point-buy (only 20 points spent)
        try:
            character = manager.create_character(
                "Test Character",
                "monk",  # Use plain 5e class name
                "galli",
                ability_scores={
                    'method': 'point_buy',
                    'base_scores': {
                        'strength': 10,      # 2 pts
                        'dexterity': 13,     # 5 pts
                        'constitution': 10,  # 2 pts
                        'intelligence': 10,  # 2 pts
                        'wisdom': 10,        # 2 pts
                        'charisma': 10       # 2 pts
                        # Total: 15 pts (should be 27)
                    }
                }
            )
            print("❌ FAIL: Character creation succeeded with invalid point-buy (should have failed)")
            return False
        except ValueError as e:
            if "Point-buy requires exactly 27 points" in str(e):
                print(f"✅ PASS: Character creation correctly failed with error: {e}")
                return True
            else:
                print(f"❌ FAIL: Wrong error message: {e}")
                return False


def _check_character_creation_with_valid_point_buy():
    """Test that character creation succeeds with valid point-buy allocation."""
    print("\nTEST 3: Character creation with valid point-buy should succeed")
    print("-" * 70)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        dm_engine_dir = Path(tmpdir)
        (dm_engine_dir / "campaigns" / "templates").mkdir(parents=True)
        (dm_engine_dir / "data" / "rules").mkdir(parents=True)
        
        templates_src = Path(__file__).parent / "campaigns" / "templates"
        for template_file in templates_src.glob("*.json"):
            shutil.copy(template_file, dm_engine_dir / "campaigns" / "templates" / template_file.name)
        
        progression_src = Path(__file__).parent / "data" / "rules" / "progression.json"
        shutil.copy(progression_src, dm_engine_dir / "data" / "rules" / "progression.json")
        
        manager = CampaignModeManager(dm_engine_dir)
        campaign = manager.create_campaign("Test Campaign", "Testing allocation enforcement")
        
        # Create character with valid point-buy (27 points)
        try:
            character = manager.create_character(
                "Test Character",
                "monk",
                "galli",
                ability_scores={
                    'method': 'point_buy',
                    'base_scores': {
                        'strength': 10,      # 2 pts
                        'dexterity': 15,     # 9 pts
                        'constitution': 13,  # 5 pts
                        'intelligence': 10,  # 2 pts
                        'wisdom': 14,        # 7 pts
                        'charisma': 10       # 2 pts
                        # Total: 27 pts
                    }
                }
            )
            
            print(f"✅ PASS: Character creation succeeded")
            print(f"   Character ID: {character['character_id']}")
            print(f"   Final scores: {character['ability_scores']}")
            
            # Verify racial/class bonuses were applied
            # Galli: STR +2, CON +1
            # Monachus (monk): DEX +2, WIS +1
            expected = {
                'strength': 12,      # 10 + 2 (Galli)
                'dexterity': 17,     # 15 + 2 (Monachus)
                'constitution': 14,  # 13 + 1 (Galli)
                'intelligence': 10,  # 10 + 0
                'wisdom': 15,        # 14 + 1 (Monachus)
                'charisma': 10       # 10 + 0
            }
            
            if character['ability_scores'] == expected:
                print(f"✅ PASS: Racial/class bonuses applied correctly")
                return True
            else:
                print(f"❌ FAIL: Bonuses not applied correctly")
                print(f"   Expected: {expected}")
                print(f"   Got: {character['ability_scores']}")
                return False
                
        except ValueError as e:
            print(f"❌ FAIL: Character creation failed unexpectedly: {e}")
            return False


def _check_character_creation_with_valid_standard_array():
    """Test that character creation succeeds with valid standard array."""
    print("\nTEST 4: Character creation with valid standard array should succeed")
    print("-" * 70)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        dm_engine_dir = Path(tmpdir)
        (dm_engine_dir / "campaigns" / "templates").mkdir(parents=True)
        (dm_engine_dir / "data" / "rules").mkdir(parents=True)
        
        templates_src = Path(__file__).parent / "campaigns" / "templates"
        for template_file in templates_src.glob("*.json"):
            shutil.copy(template_file, dm_engine_dir / "campaigns" / "templates" / template_file.name)
        
        progression_src = Path(__file__).parent / "data" / "rules" / "progression.json"
        shutil.copy(progression_src, dm_engine_dir / "data" / "rules" / "progression.json")
        
        manager = CampaignModeManager(dm_engine_dir)
        campaign = manager.create_campaign("Test Campaign", "Testing allocation enforcement")
        
        # Create character with valid standard array
        try:
            character = manager.create_character(
                "Test Character",
                "monk",
                "galli",
                ability_scores={
                    'method': 'standard_array',
                    'base_scores': {
                        'strength': 8,
                        'dexterity': 15,
                        'constitution': 13,
                        'intelligence': 10,
                        'wisdom': 14,
                        'charisma': 12
                    }
                }
            )
            
            print(f"✅ PASS: Character creation succeeded")
            print(f"   Character ID: {character['character_id']}")
            print(f"   Final scores: {character['ability_scores']}")
            
            # Verify racial/class bonuses were applied
            expected = {
                'strength': 10,      # 8 + 2 (Galli)
                'dexterity': 17,     # 15 + 2 (Monachus)
                'constitution': 14,  # 13 + 1 (Galli)
                'intelligence': 10,  # 10 + 0
                'wisdom': 15,        # 14 + 1 (Monachus)
                'charisma': 12       # 12 + 0
            }
            
            if character['ability_scores'] == expected:
                print(f"✅ PASS: Racial/class bonuses applied correctly")
                return True
            else:
                print(f"❌ FAIL: Bonuses not applied correctly")
                print(f"   Expected: {expected}")
                print(f"   Got: {character['ability_scores']}")
                return False
                
        except ValueError as e:
            print(f"❌ FAIL: Character creation failed unexpectedly: {e}")
            return False


def test_character_creation_without_allocation():
    assert _check_character_creation_without_allocation()


def test_character_creation_with_invalid_point_buy():
    assert _check_character_creation_with_invalid_point_buy()


def test_character_creation_with_valid_point_buy():
    assert _check_character_creation_with_valid_point_buy()


def test_character_creation_with_valid_standard_array():
    assert _check_character_creation_with_valid_standard_array()


if __name__ == "__main__":
    print("=" * 70)
    print("ABILITY SCORE ALLOCATION ENFORCEMENT TESTS")
    print("=" * 70)
    print()
    
    results = []
    
    results.append(_check_character_creation_without_allocation())
    results.append(_check_character_creation_with_invalid_point_buy())
    results.append(_check_character_creation_with_valid_point_buy())
    results.append(_check_character_creation_with_valid_standard_array())
    
    print()
    print("=" * 70)
    print(f"RESULTS: {sum(results)}/{len(results)} tests passed")
    print("=" * 70)
    
    if all(results):
        print("✅ All tests passed!")
        sys.exit(0)
    else:
        print("❌ Some tests failed")
        sys.exit(1)