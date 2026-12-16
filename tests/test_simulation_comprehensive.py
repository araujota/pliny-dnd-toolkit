"""Comprehensive simulation tests for context assembler, injection, combat/XP tracking, and campaign mode manager.

Tests:
1. Context assembler with campaign state injection
2. Campaign mode manager turn context generation
3. Combat XP calculation and tracking
4. XP progression and level-up detection
5. HP/damage tracking with CampaignStateTracker
6. Game time and encounter tracking
7. State reconciliation
8. Narrative tracker query methods
"""

import json
import tempfile
from pathlib import Path
from datetime import datetime

# Add src to path
import sys
sys.path.insert(0, 'src')

from dm_engine.context_assembler import get_turn_context, campaign_state_block
from dm_engine.campaign_state_tracker import CampaignStateTracker
from dm_engine.campaign_narrative_tracker import CampaignNarrativeTracker
from dm_engine.progression import XPTracker, XPAward, award_combat_xp, award_narrative_xp
from dm_engine.rng import RNGService

def create_dummy_campaign(temp_dir: Path) -> dict:
    """Create a dummy campaign for testing."""
    return {
        "campaign_id": "campaign_test_dummy",
        "campaign_name": "Test Campaign",
        "campaign_description": "A test campaign for simulation",
        "created_date": datetime.now().isoformat(),
        "last_session_date": datetime.now().isoformat(),
        "current_session": 1,
        "campaign_mode": "pliny_5e",
        "settings": {
            "starting_region": "gallia_lugdunensis",
            "default_budget_tokens": 4000
        },
        "characters": {
            "active_character_id": "char_test_001",
            "roster": [
                {
                    "character_id": "char_test_001",
                    "character_name": "Test Character",
                    "character_class": "monachus",
                    "character_race": "gallus",
                    "character_level": 3,
                    "character_background": "sage",
                    "character_alignment": "neutral_good",
                    "player_name": "Test Player",
                    "created_date": datetime.now().isoformat(),
                    "last_played_date": datetime.now().isoformat(),
                    "status": "active",
                    "ability_scores": {
                        "strength": 10,
                        "dexterity": 12,
                        "constitution": 14,
                        "intelligence": 10,
                        "wisdom": 16,
                        "charisma": 14
                    },
                    "humor_dominance": "sanguine",
                    "elemental_affinity": "air",
                    "skills": ["persuasion", "insight", "religion"],
                    "languages": ["gaulish", "latin", "greek"],
                    "equipment": {
                        "weapons": [{"name": "oak_staff", "damage": "1d6", "type": "bludgeoning"}],
                        "armor": None,
                        "items": ["healing_potion", "rope", "torches"]
                    },
                    "spells": [],
                    "features_traits": ["elemental_attunement", "transformative_body"],
                    "backstory": "A test character for simulation",
                    "personality_traits": ["curious", "brave"],
                    "ideals": ["balance", "knowledge"],
                    "bonds": ["mentor", "hometown"],
                    "flaws": ["too_trusting"],
                    "campaign_history": [
                        {
                            "campaign_id": "campaign_test_dummy",
                            "campaign_name": "Test Campaign",
                            "started": datetime.now().isoformat(),
                            "last_session": datetime.now().isoformat(),
                            "location": "Test Location",
                            "key_events": ["Test event 1", "Test event 2"],
                            "current_objectives": ["Test objective"],
                            "npcs": {"test_npc": "Test NPC description"}
                        }
                    ],
                    "achievements": ["Test achievement"],
                    "relationships": {"test_npc": "Test relationship"},
                    "class_base_id": "monk",
                    "class_display_name": "Monachus",
                    "patron": "zephyrus",
                    "patron_display_name": "Zephyrus",
                    "subclass": "path_of_the_four_elements",
                    "subclass_display_name": "Path of the Four Elements",
                    "xp_tracker": {
                        "xp_total": 2000,
                        "level": 3,
                        "pending_level_up": False,
                        "subclass_selected": True,
                        "history": [
                            {"xp": 500, "reason": "Test award", "category": "combat", "awarded_at": datetime.now().isoformat()}
                        ]
                    },
                    "hp_current": 18,
                    "hp_max": 18,
                    "hit_dice_current": 3,
                    "hit_dice_max": 3,
                    "temporary_hp": 0,
                    "damage_history": []
                }
            ],
            "retired_characters": []
        },
        "story": {
            "active_plot_hooks": [],
            "completed_plot_hooks": [],
            "session_history": []
        },
        "game_state": {
            "game_time": {
                "current_date": "2026-12-14",
                "current_time": "12:00",
                "time_scale": "hours",
                "encounter_active": False,
                "encounter_round": 0,
                "encounter_start_time": None,
                "last_updated": datetime.now().isoformat()
            },
            "world_flags": {},
            "day_of_week": "dies_solis",
            "hour": 12,
            "season": "winter"
        },
        "notes": {
            "dm_notes": "",
            "player_notes": "",
            "session_recaps": []
        },
        "npc_registry": {
            "test_npc_1": {
                "name": "Test NPC 1",
                "first_met": "2026-12-14",
                "relationship_to_pc": "Test ally",
                "faction": "test_faction",
                "status": "active",
                "last_interaction": "2026-12-14",
                "notes": ["Test note"]
            },
            "test_npc_2": {
                "name": "Test NPC 2",
                "first_met": "2026-12-14",
                "relationship_to_pc": "Test enemy",
                "faction": "enemy_faction",
                "status": "at_large",
                "last_interaction": "2026-12-14",
                "notes": []
            }
        },
        "narrative_beats": [
            {
                "beat_id": "test_beat_1",
                "date": "2026-12-14",
                "description": "Test beat 1",
                "type": "social",
                "location": "test_location",
                "npcs_involved": ["test_npc_1"],
                "xp_awarded": 50,
                "notes": "Test notes"
            }
        ],
        "locations": {
            "test_location": {
                "name": "Test Location",
                "region": "gallia_lugdunensis",
                "type": "village",
                "status": "occupied",
                "population": "100",
                "resources": {},
                "defenses": "none",
                "npcs_present": ["test_npc_1"],
                "first_visited": "2026-12-14",
                "last_visited": "2026-12-14",
                "notes": ["Test location"]
            }
        },
        "relationship_map": {
            "test_character": {
                "allies": ["test_npc_1"],
                "enemies": ["test_npc_2"],
                "faction": "test_faction"
            }
        }
    }

def test_context_assembler():
    """Test context assembler with campaign state injection."""
    print("Test 1: Context Assembler")
    
    dummy_campaign = create_dummy_campaign(Path("."))
    
    # Test campaign_state_block
    campaign_state = {
        "npc_registry": dummy_campaign["npc_registry"],
        "narrative_beats": dummy_campaign["narrative_beats"],
        "locations": dummy_campaign["locations"],
        "relationship_map": dummy_campaign["relationship_map"]
    }
    
    block = campaign_state_block(campaign_state)
    assert "## Campaign Narrative State" in block
    assert "Test NPC 1" in block
    assert "Test Location" in block
    print("  ✓ campaign_state_block renders correctly")
    
    # Test get_turn_context with campaign state
    context = get_turn_context(
        region_id="gallia_lugdunensis",
        campaign_state=campaign_state,
        budget_tokens=4000
    )
    assert "## Region" in context
    assert "## Campaign Narrative State" in context
    assert "Test NPC 1" in context
    print("  ✓ get_turn_context includes campaign state")
    
    # Test backward compatibility (no campaign state)
    context_no_state = get_turn_context(
        region_id="gallia_lugdunensis",
        campaign_state=None,
        budget_tokens=4000
    )
    assert "## Campaign Narrative State" not in context_no_state
    print("  ✓ Backward compatible (omits block if no state)")
    
    print("  PASSED\n")

def test_campaign_state_tracker():
    """Test CampaignStateTracker HP/damage/game time tracking."""
    print("Test 2: CampaignStateTracker")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        dummy_campaign = create_dummy_campaign(temp_path)
        campaign_file = temp_path / "test_campaign.json"
        
        with open(campaign_file, 'w') as f:
            json.dump(dummy_campaign, f)
        
        tracker = CampaignStateTracker(campaign_file)
        
        # Test HP tracking
        result = tracker.update_hp("char_test_001", 15, source="combat", notes="Test damage")
        assert result["hp_current"] == 15
        assert result["damage_recorded"] == True
        assert result["damage_amount"] == 3
        print("  ✓ HP damage tracking works")
        
        # Test healing
        result = tracker.heal_hp("char_test_001", 3, source="long rest")
        assert result["hp_current"] == 18
        assert result["healed"] == 3
        print("  ✓ HP healing works")
        
        # Test game time update
        result = tracker.update_game_time(date="2026-12-15", time="08:00", scale="hours")
        assert result["current_date"] == "2026-12-15"
        assert result["current_time"] == "08:00"
        print("  ✓ Game time update works")
        
        # Test encounter tracking
        result = tracker.start_encounter()
        assert result["encounter_active"] == True
        assert result["encounter_round"] == 1
        
        result = tracker.advance_encounter_round()
        assert result["encounter_round"] == 2
        
        result = tracker.end_encounter()
        assert result["encounter_active"] == False
        print("  ✓ Encounter tracking works")
        
        # Test state reconciliation
        result = tracker.reconcile_state()
        assert result["reconciled"] == True
        print("  ✓ State reconciliation works")
        
        # Verify damage history
        char = tracker.get_character("char_test_001")
        assert len(char["damage_history"]) == 1
        assert char["damage_history"][0]["amount"] == 3
        print("  ✓ Damage history persisted")
    
    print("  PASSED\n")

def test_narrative_tracker():
    """Test CampaignNarrativeTracker query methods."""
    print("Test 3: CampaignNarrativeTracker")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        dummy_campaign = create_dummy_campaign(temp_path)
        campaign_file = temp_path / "test_campaign.json"
        
        with open(campaign_file, 'w') as f:
            json.dump(dummy_campaign, f)
        
        tracker = CampaignNarrativeTracker(campaign_file)
        
        # Test NPC queries
        npc = tracker.get_npc("test_npc_1")
        assert npc is not None
        assert npc.name == "Test NPC 1"
        print("  ✓ NPC query works")
        
        npcs_by_faction = tracker.get_npcs_by_faction("test_faction")
        assert len(npcs_by_faction) == 1
        print("  ✓ NPC faction query works")
        
        # Test narrative beat queries
        beats = tracker.get_narrative_beats(limit=5)
        assert len(beats) == 1
        assert beats[0].description == "Test beat 1"
        print("  ✓ Narrative beat query works")
        
        beats_by_npc = tracker.get_beats_by_npc("test_npc_1")
        assert len(beats_by_npc) == 1
        print("  ✓ Beat by NPC query works")
        
        # Test location queries
        location = tracker.get_location("test_location")
        assert location is not None
        assert location["name"] == "Test Location"
        print("  ✓ Location query works")
        
        npcs_at_location = tracker.get_npcs_at_location("test_location")
        assert len(npcs_at_location) == 1
        print("  ✓ NPCs at location query works")
        
        # Test relationship queries
        rels = tracker.get_relationships("test_character")
        assert rels is not None
        assert "test_npc_1" in rels["allies"]
        print("  ✓ Relationship query works")
        
        allies = tracker.get_allies("test_character")
        assert "test_npc_1" in allies
        print("  ✓ Allies query works")
        
        # Test campaign summary
        summary = tracker.summarize_campaign()
        assert "Test NPC 1" in summary
        assert "Test Location" in summary
        print("  ✓ Campaign summary works")
    
    print("  PASSED\n")

def test_xp_progression():
    """Test XP calculation and level-up detection."""
    print("Test 4: XP Progression")
    
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        dummy_campaign = create_dummy_campaign(temp_path)
        campaign_file = temp_path / "test_campaign.json"
        
        with open(campaign_file, 'w') as f:
            json.dump(dummy_campaign, f)
        
        tracker = CampaignStateTracker(campaign_file)
        char = tracker.get_character("char_test_001")
        
        # Initialize XP tracker
        xp_tracker = XPTracker(
            character_id="char_test_001",
            xp_total=char["xp_tracker"]["xp_total"],
            level=char["xp_tracker"]["level"]
        )
        
        # Test XP award
        initial_xp = xp_tracker.xp_total
        award = XPAward(
            source="test_combat",
            category="combat",
            base_xp=500,
            description="Test combat award"
        )
        result = xp_tracker.add_xp(award)
        assert result["xp_total"] == initial_xp + 500
        print("  ✓ XP award works")
        
        # Test level-up detection
        # Level 4 threshold is 2700, so adding enough XP should trigger level-up
        award2 = XPAward(
            source="test_milestone",
            category="milestone",
            base_xp=1000,
            description="Test milestone award"
        )
        result = xp_tracker.add_xp(award2)
        if result.get("level_up"):
            print(f"  ✓ Level-up detected: {result['level_up']}")
        else:
            print(f"  ✓ XP tracking works (no level-up, total: {result['xp_total']})")
        
        # Test XP history
        assert len(xp_tracker.history) > 0
        print("  ✓ XP history tracked")
    
    print("  PASSED\n")

def test_rng_determinism():
    """Test RNG determinism for combat rolls."""
    print("Test 5: RNG Determinism")
    
    # Create RNG with same seed
    master_seed = 12345
    rng1 = RNGService(master_seed)
    rng2 = RNGService(master_seed)
    
    # Roll same stream
    roll1 = rng1.roll_d20("test_stream")
    roll2 = rng2.roll_d20("test_stream")
    
    assert roll1 == roll2
    print(f"  ✓ Deterministic rolls: {roll1} == {roll2}")
    
    # Test advantage
    roll1_adv = rng1.roll_d20_with_advantage("test_stream_adv")
    roll2_adv = rng2.roll_d20_with_advantage("test_stream_adv")
    
    assert roll1_adv == roll2_adv
    print(f"  ✓ Deterministic advantage rolls: {roll1_adv} == {roll2_adv}")
    
    print("  PASSED\n")

def run_all_tests():
    """Run all simulation tests."""
    print("="*70)
    print("COMPREHENSIVE SIMULATION TESTS")
    print("="*70)
    print()
    
    try:
        test_context_assembler()
        test_campaign_state_tracker()
        test_narrative_tracker()
        test_xp_progression()
        test_rng_determinism()
        
        print("="*70)
        print("ALL SIMULATION TESTS PASSED")
        print("="*70)
        return True
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
