"""
Tests for the XP and Leveling System.

Tests:
- XP award calculations (combat, checks, narrative, milestones)
- Level-up detection and prompting
- Stat increase availability
- Subclass selection prompts
- Serialization/deserialization
- Integration with campaign persistence
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dm_engine.progression import (
    XPTracker,
    XPAward,
    CombatAward,
    CheckAward,
    NarrativeAward,
    MilestoneAward,
    award_combat_xp,
    award_check_xp,
    award_narrative_xp,
    award_milestone_xp,
    load_progression_data,
    load_classes_data,
)


class TestXPAwards:
    """Test XP award calculations."""
    
    def test_combat_award_trivial(self):
        """Test combat XP for trivial encounters."""
        award = CombatAward(enemy_count=1, enemy_cr=0.125, resolution="combat")
        result = award.calculate()
        assert result.source == "combat"
        assert result.category == "trivial"
        assert result.base_xp == 10
        assert result.total_xp == 10
    
    def test_combat_award_easy(self):
        """Test combat XP for easy encounters."""
        award = CombatAward(enemy_count=2, enemy_cr=0.5, resolution="combat")
        result = award.calculate()
        assert result.source == "combat"
        assert result.category == "easy"
        assert result.base_xp == 25
        assert result.total_xp == 25
    
    def test_combat_award_medium(self):
        """Test combat XP for medium encounters."""
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="combat")
        result = award.calculate()
        assert result.source == "combat"
        assert result.category == "medium"
        assert result.base_xp == 50
        assert result.total_xp == 50
    
    def test_combat_award_hard(self):
        """Test combat XP for hard encounters."""
        award = CombatAward(enemy_count=3, enemy_cr=1.0, resolution="combat")
        result = award.calculate()
        assert result.source == "combat"
        assert result.category == "hard"
        assert result.base_xp == 100
        assert result.total_xp == 100
    
    def test_combat_award_deadly(self):
        """Test combat XP for deadly encounters."""
        award = CombatAward(enemy_count=4, enemy_cr=2.0, resolution="combat")
        result = award.calculate()
        assert result.source == "combat"
        assert result.category == "deadly"
        assert result.base_xp == 200
        assert result.total_xp == 200
    
    def test_combat_award_non_lethal(self):
        """Test combat XP with non-lethal resolution."""
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="non_lethal")
        result = award.calculate()
        assert result.source == "combat"
        assert result.total_xp == 37  # 50 * 0.75
    
    def test_combat_award_diplomatic(self):
        """Test combat XP with diplomatic resolution."""
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="diplomatic")
        result = award.calculate()
        assert result.source == "combat"
        assert result.total_xp == 25  # 50 * 0.5
    
    def test_combat_award_stealth(self):
        """Test combat XP with stealth resolution."""
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="stealth")
        result = award.calculate()
        assert result.source == "combat"
        assert result.total_xp == 45  # 50 * 0.9
    
    def test_combat_award_group(self):
        """Test combat XP with group combat bonus."""
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="combat", party_size=2)
        result = award.calculate()
        assert result.source == "combat"
        assert result.total_xp == 60  # 50 * 1.2
    
    def test_check_award_routine(self):
        """Test check XP for routine checks."""
        award = CheckAward(dc=10, roll=12, modifier=1, story_impact="routine")
        result = award.calculate()
        assert result.source == "check"
        assert result.category == "routine"
        assert result.base_xp == 5
        assert result.total_xp == 5
    
    def test_check_award_challenging(self):
        """Test check XP for challenging checks."""
        award = CheckAward(dc=15, roll=16, modifier=1, story_impact="challenging")
        result = award.calculate()
        assert result.source == "check"
        assert result.category == "challenging"
        assert result.base_xp == 15
        assert result.total_xp == 15
    
    def test_check_award_important(self):
        """Test check XP for important checks."""
        award = CheckAward(dc=18, roll=19, modifier=1, story_impact="important")
        result = award.calculate()
        assert result.source == "check"
        assert result.category == "important"
        assert result.base_xp == 30
        assert result.total_xp == 30
    
    def test_check_award_critical(self):
        """Test check XP for critical checks."""
        award = CheckAward(dc=20, roll=22, modifier=1, story_impact="critical")
        result = award.calculate()
        assert result.source == "check"
        assert result.category == "critical"
        assert result.base_xp == 50
        assert result.total_xp == 50
    
    def test_check_award_nat_20(self):
        """Test check XP with natural 20 bonus."""
        award = CheckAward(dc=15, roll=20, modifier=1, nat_20=True, story_impact="important")
        result = award.calculate()
        assert result.source == "check"
        assert result.total_xp == 90  # 30 * 2.0 * 1.5 (nat_20 + success_by_5)
    
    def test_check_award_nat_1(self):
        """Test check XP with natural 1 penalty."""
        award = CheckAward(dc=15, roll=1, modifier=1, nat_1=True, story_impact="important")
        result = award.calculate()
        assert result.source == "check"
        assert result.total_xp == 0  # 30 * 0.0
    
    def test_check_award_success_by_5(self):
        """Test check XP with success by 5+ bonus."""
        award = CheckAward(dc=15, roll=21, modifier=1, story_impact="important")
        result = award.calculate()
        assert result.source == "check"
        assert result.total_xp == 45  # 30 * 1.5
    
    def test_check_award_group_leader(self):
        """Test check XP with group check leader bonus."""
        award = CheckAward(dc=15, roll=16, modifier=1, group_check=True, was_leader=True, story_impact="important")
        result = award.calculate()
        assert result.source == "check"
        assert result.total_xp == 37  # 30 * 1.25
    
    def test_narrative_award_minor_discovery(self):
        """Test narrative XP for minor discovery."""
        award = NarrativeAward(category="minor_discovery")
        result = award.calculate()
        assert result.source == "narrative"
        assert result.category == "minor_discovery"
        assert result.base_xp == 10
        assert result.total_xp == 10
    
    def test_narrative_award_major_discovery(self):
        """Test narrative XP for major discovery."""
        award = NarrativeAward(category="major_discovery", subcategory="information_gained")
        result = award.calculate()
        assert result.source == "narrative"
        assert result.category == "major_discovery"
        assert result.base_xp == 50
        assert result.total_xp == 50
    
    def test_narrative_award_plot_twist(self):
        """Test narrative XP for plot twist."""
        award = NarrativeAward(category="plot_twist")
        result = award.calculate()
        assert result.source == "narrative"
        assert result.category == "plot_twist"
        assert result.base_xp == 75
        assert result.total_xp == 75
    
    def test_narrative_award_arc_conclusion(self):
        """Test narrative XP for arc conclusion."""
        award = NarrativeAward(category="arc_conclusion")
        result = award.calculate()
        assert result.source == "narrative"
        assert result.category == "arc_conclusion"
        assert result.base_xp == 150
        assert result.total_xp == 150
    
    def test_milestone_award_session(self):
        """Test milestone XP for session completion."""
        award = MilestoneAward(type="session_completion")
        result = award.calculate()
        assert result.source == "milestone"
        assert result.category == "session_completion"
        assert result.base_xp == 100
        assert result.total_xp == 100
    
    def test_milestone_award_arc(self):
        """Test milestone XP for arc completion."""
        award = MilestoneAward(type="arc_completion")
        result = award.calculate()
        assert result.source == "milestone"
        assert result.category == "arc_completion"
        assert result.base_xp == 300
        assert result.total_xp == 300
    
    def test_milestone_award_chapter(self):
        """Test milestone XP for chapter completion."""
        award = MilestoneAward(type="chapter_completion")
        result = award.calculate()
        assert result.source == "milestone"
        assert result.category == "chapter_completion"
        assert result.base_xp == 500
        assert result.total_xp == 500
    
    def test_milestone_award_campaign(self):
        """Test milestone XP for campaign completion."""
        award = MilestoneAward(type="campaign_completion")
        result = award.calculate()
        assert result.source == "milestone"
        assert result.category == "campaign_completion"
        assert result.base_xp == 1000
        assert result.total_xp == 1000


class TestXPTracker:
    """Test XP tracker functionality."""
    
    def test_initial_state(self):
        """Test initial tracker state."""
        tracker = XPTracker(character_id="char_123")
        assert tracker.character_id == "char_123"
        assert tracker.xp_total == 0
        assert tracker.level == 1
        assert tracker.pending_level_up is False
        assert tracker.history == []
    
    def test_add_xp_combat(self):
        """Test adding combat XP."""
        tracker = XPTracker(character_id="char_123")
        award = CombatAward(enemy_count=2, enemy_cr=1.0, resolution="combat")
        xp_award = award.calculate()
        
        result = tracker.add_xp(xp_award)
        
        assert result["xp_gained"] == 50
        assert result["xp_total"] == 50
        assert result["level"] == 1
        assert result["level_up"] is None
        assert result["pending_level_up"] is False
    
    def test_add_xp_check(self):
        """Test adding check XP."""
        tracker = XPTracker(character_id="char_123")
        award = CheckAward(dc=15, roll=16, modifier=1, story_impact="important")
        xp_award = award.calculate()
        
        result = tracker.add_xp(xp_award)
        
        assert result["xp_gained"] == 30
        assert result["xp_total"] == 30
        assert result["level"] == 1
        assert result["level_up"] is None
        assert result["pending_level_up"] is False
    
    def test_add_xp_narrative(self):
        """Test adding narrative XP."""
        tracker = XPTracker(character_id="char_123")
        award = NarrativeAward(category="major_discovery")
        xp_award = award.calculate()
        
        result = tracker.add_xp(xp_award)
        
        assert result["xp_gained"] == 50
        assert result["xp_total"] == 50
        assert result["level"] == 1
        assert result["level_up"] is None
        assert result["pending_level_up"] is False
    
    def test_add_xp_milestone(self):
        """Test adding milestone XP."""
        tracker = XPTracker(character_id="char_123")
        award = MilestoneAward(type="session_completion")  # 100 XP, stays level 1
        xp_award = award.calculate()
        
        result = tracker.add_xp(xp_award)
        
        assert result["xp_gained"] == 100
        assert result["xp_total"] == 100
        assert result["level"] == 1
        assert result["level_up"] is None
        assert result["pending_level_up"] is False
    
    def test_level_up_at_300_xp(self):
        """Test level up at 300 XP."""
        tracker = XPTracker(character_id="char_123")
        
        # Add 250 XP (should not level up)
        award = XPAward(source="milestone", category="test", base_xp=250)
        tracker.add_xp(award)
        assert tracker.level == 1
        assert tracker.pending_level_up is False
        
        # Add 50 XP (should level up to 2)
        award = XPAward(source="milestone", category="test", base_xp=50)
        result = tracker.add_xp(award)
        
        assert result["xp_total"] == 300
        assert result["level"] == 2
        assert result["pending_level_up"] is True
        assert result["level_up"] is not None
        assert result["level_up"]["levels_gained"] == 1
        assert result["level_up"]["new_level"] == 2
        assert result["level_up"]["previous_level"] == 1
    
    def test_level_up_at_900_xp(self):
        """Test level up at 900 XP (level 3)."""
        tracker = XPTracker(character_id="char_123")
        
        # Add 900 XP (should level up to 3)
        award = XPAward(source="milestone", category="test", base_xp=900)
        result = tracker.add_xp(award)
        
        assert result["xp_total"] == 900
        assert result["level"] == 3
        assert result["pending_level_up"] is True
        assert result["level_up"]["levels_gained"] == 2
        assert result["level_up"]["new_level"] == 3
        assert result["level_up"]["previous_level"] == 1
    
    def test_level_up_at_2700_xp(self):
        """Test level up at 2700 XP (level 4)."""
        tracker = XPTracker(character_id="char_123")
        
        # Add 2700 XP (should level up to 4)
        award = XPAward(source="milestone", category="test", base_xp=2700)
        result = tracker.add_xp(award)
        
        assert result["xp_total"] == 2700
        assert result["level"] == 4
        assert result["pending_level_up"] is True
        assert result["level_up"]["levels_gained"] == 3
        assert result["level_up"]["new_level"] == 4
        assert result["level_up"]["previous_level"] == 1
    
    def test_stat_increases_at_level_4(self):
        """Test stat increases available at level 4."""
        tracker = XPTracker(character_id="char_123")
        
        # Level up to 4
        award = XPAward(source="milestone", category="test", base_xp=2700)
        result = tracker.add_xp(award)
        
        assert result["level"] == 4
        assert result["level_up"]["stat_increases_available"] == 1
    
    def test_stat_increases_at_level_8(self):
        """Test stat increases available at level 8."""
        tracker = XPTracker(character_id="char_123")
        
        # Level up to 8 (from level 1, so 7 levels gained)
        award = XPAward(source="milestone", category="test", base_xp=34000)
        result = tracker.add_xp(award)
        
        assert result["level"] == 8
        # Stat increases at levels 4 and 8, so 2 available
        assert result["level_up"]["stat_increases_available"] == 2
    
    def test_history_tracking(self):
        """Test XP history tracking."""
        tracker = XPTracker(character_id="char_123")
        
        # Add some XP
        award1 = XPAward(source="combat", category="medium", base_xp=50, description="Test combat")
        tracker.add_xp(award1)
        
        award2 = XPAward(source="check", category="important", base_xp=30, description="Test check")
        tracker.add_xp(award2)
        
        assert len(tracker.history) == 2
        assert tracker.history[0]["source"] == "combat"
        assert tracker.history[0]["xp_gained"] == 50
        assert tracker.history[1]["source"] == "check"
        assert tracker.history[1]["xp_gained"] == 30
    
    def test_serialization(self):
        """Test serialization to dict."""
        tracker = XPTracker(character_id="char_123")
        tracker.xp_total = 500
        tracker.level = 2
        tracker.pending_level_up = True
        
        data = tracker.to_dict()
        
        assert data["character_id"] == "char_123"
        assert data["xp_total"] == 500
        assert data["level"] == 2
        assert data["pending_level_up"] is True
    
    def test_deserialization(self):
        """Test deserialization from dict."""
        data = {
            "character_id": "char_123",
            "xp_total": 500,
            "level": 2,
            "pending_level_up": True,
            "pending_level_up_from": 1,
        }
        
        tracker = XPTracker.from_dict(data)
        
        assert tracker.character_id == "char_123"
        assert tracker.xp_total == 500
        assert tracker.level == 2
        assert tracker.pending_level_up is True


class TestConvenienceFunctions:
    """Test convenience functions."""
    
    def test_award_combat_xp(self):
        """Test award_combat_xp convenience function."""
        result = award_combat_xp("char_123", enemy_count=2, enemy_cr=1.0, resolution="combat")
        
        assert result["xp_gained"] == 50
        assert "Defeated 2 enemies" in result["description"]
    
    def test_award_check_xp(self):
        """Test award_check_xp convenience function."""
        result = award_check_xp("char_123", dc=15, roll=16, modifier=1, story_impact="important")
        
        assert result["xp_gained"] == 30
        assert "DC 15 check" in result["description"]
    
    def test_award_narrative_xp(self):
        """Test award_narrative_xp convenience function."""
        result = award_narrative_xp("char_123", category="major_discovery", subcategory="information_gained")
        
        assert result["xp_gained"] == 50
        assert "major discovery" in result["description"]
    
    def test_award_milestone_xp(self):
        """Test award_milestone_xp convenience function."""
        result = award_milestone_xp("char_123", milestone_type="arc_completion")
        
        assert result["xp_gained"] == 300
        assert "arc completion" in result["description"]


class TestDataLoading:
    """Test data loading."""
    
    def test_load_progression_data(self):
        """Test loading progression data."""
        data = load_progression_data()
        
        assert "xp_thresholds" in data
        assert "xp_awards" in data
        assert "leveling_rules" in data
        assert "subclass_definitions" in data
        assert "class_features" in data
        assert "racial_traits" in data
    
    def test_load_classes_data(self):
        """Test loading classes data."""
        data = load_classes_data()
        
        assert "classes" in data
        assert "new_classes" in data
        assert "monachus" in data["classes"]
        assert "miles" in data["classes"]


class TestIntegration:
    """Test integration with campaign persistence."""
    
    def test_xp_tracker_with_campaign(self):
        """Test XP tracker integration with campaign."""
        # This would be tested with actual campaign data
        # For now, just verify the tracker can be created
        tracker = XPTracker(character_id="char_example")
        assert tracker.character_id == "char_example"
    
    def test_level_up_prompt(self):
        """Test level-up prompt generation."""
        tracker = XPTracker(character_id="char_123")
        
        # Level up to 4 (stat increase available)
        award = XPAward(source="milestone", category="test", base_xp=2700)
        tracker.add_xp(award)
        
        prompt = tracker.get_level_up_prompt("monachus")
        
        assert prompt["type"] == "level_up"
        assert prompt["from_level"] == 1
        assert prompt["to_level"] == 4
        assert len(prompt["choices"]) > 0


def run_tests():
    """Run all tests."""
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))


if __name__ == "__main__":
    run_tests()