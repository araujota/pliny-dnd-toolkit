"""Tests for CampaignModeManager game_time, world_flags, and get_turn_context wiring.

Change: pliny-5e-retrofit, tasks 7.1 and 7.4.

Verifies:
- game_time field in campaign state + template (task 7.1)
- set_game_time / set_world_flag persistence
- get_turn_context() delegates to the context assembler with campaign state
- Budget management: oversized narrative history drops oldest turns,
  fixed sections (region) never truncated (task 7.4)
"""

import json
import sys
from pathlib import Path

import pytest

# Ensure dm-engine root is on the path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from campaign_mode_manager import CampaignModeManager


@pytest.fixture
def manager(tmp_path):
    """Fresh manager with a temp campaign directory."""
    m = CampaignModeManager(dm_engine_dir=PROJECT_ROOT)
    # Redirect campaigns to tmp to avoid polluting real state
    m.campaigns_dir = tmp_path / "campaigns"
    m.campaigns_dir.mkdir()
    m.templates_dir = tmp_path / "templates"
    m.templates_dir.mkdir()
    # Copy templates
    import shutil
    real_templates = PROJECT_ROOT / "campaigns" / "templates"
    for f in real_templates.iterdir():
        shutil.copy2(f, m.templates_dir / f.name)
    # Config file
    m.config_file = tmp_path / "config.json"
    m.config = {"campaign_state": {"available_campaigns": [], "current_campaign_id": None}}
    m._save_config()
    return m


class TestGameTimeInCampaignState:
    """Task 7.1: game_time field in campaign state + template."""

    def test_campaign_template_has_game_time(self):
        """Campaign template includes game_time in game_state."""
        template = json.loads(
            (PROJECT_ROOT / "campaigns" / "templates" / "campaign_template.json").read_text()
        )
        gs = template["game_state"]
        assert "game_time" in gs
        gt = gs["game_time"]
        assert "day_of_week" in gt
        assert "hour" in gt
        assert "season" in gt

    def test_campaign_template_has_world_flags(self):
        """Campaign template includes world_flags in game_state."""
        template = json.loads(
            (PROJECT_ROOT / "campaigns" / "templates" / "campaign_template.json").read_text()
        )
        assert "world_flags" in template["game_state"]

    def test_create_campaign_has_game_time(self, manager):
        """Newly created campaign has game_time initialized."""
        campaign = manager.create_campaign("Test Campaign")
        gs = campaign["game_state"]
        assert "game_time" in gs
        assert gs["game_time"]["day_of_week"] is None
        assert gs["game_time"]["hour"] is None

    def test_set_game_time_persists(self, manager):
        """set_game_time updates and persists game_time."""
        manager.create_campaign("Test Campaign")
        gt = manager.set_game_time(day_of_week="Tuesday", hour=7, season="summer")
        assert gt["day_of_week"] == "Tuesday"
        assert gt["hour"] == 7
        assert gt["season"] == "summer"

        # Verify persistence: reload from disk
        campaign_id = manager.active_campaign_id
        manager.active_campaign = None
        loaded = manager._load_campaign(campaign_id)
        assert loaded["game_state"]["game_time"]["day_of_week"] == "Tuesday"

    def test_set_game_time_partial_update(self, manager):
        """set_game_time with None leaves existing values unchanged."""
        manager.create_campaign("Test Campaign")
        manager.set_game_time(day_of_week="Monday", hour=3)
        gt = manager.set_game_time(season="winter")
        assert gt["day_of_week"] == "Monday"  # unchanged
        assert gt["hour"] == 3  # unchanged
        assert gt["season"] == "winter"  # updated

    def test_set_world_flag(self, manager):
        """set_world_flag activates/deactivates flags."""
        manager.create_campaign("Test Campaign")
        flags = manager.set_world_flag("vesuvius_rumbling", True)
        assert flags["vesuvius_rumbling"] is True

        flags = manager.set_world_flag("vesuvius_rumbling", False)
        assert flags["vesuvius_rumbling"] is False

    def test_world_flags_persist(self, manager):
        """World flags persist across save/load."""
        manager.create_campaign("Test Campaign")
        manager.set_world_flag("nile_flood", True)
        campaign_id = manager.active_campaign_id
        manager.active_campaign = None
        loaded = manager._load_campaign(campaign_id)
        assert loaded["game_state"]["world_flags"]["nile_flood"] is True


class TestGetTurnContextWiring:
    """Task 7.4: get_turn_context() wired to context assembler."""

    def test_get_turn_context_requires_campaign(self, manager):
        """get_turn_context raises ValueError with no active campaign."""
        with pytest.raises(ValueError, match="No active campaign"):
            manager.get_turn_context()

    def test_get_turn_context_uses_starting_region(self, manager):
        """Default region comes from campaign settings.starting_region."""
        manager.create_campaign("Test", starting_region="aegyptus")
        ctx = manager.get_turn_context()
        # Should contain Aegyptus region info
        assert "Aegyptus" in ctx or "aegyptus" in ctx.lower()

    def test_get_turn_context_includes_planetary_hour(self, manager):
        """When game_time is set, planetary hour block appears."""
        manager.create_campaign("Test", starting_region="aegyptus")
        manager.set_game_time(day_of_week="Sunday", hour=1)
        ctx = manager.get_turn_context()
        assert "Planetary" in ctx or "planetary" in ctx.lower()

    def test_get_turn_context_includes_world_flags(self, manager):
        """Active world flags appear in the context."""
        manager.create_campaign("Test", starting_region="italia")
        manager.set_world_flag("vesuvius_rumbling", True)
        ctx = manager.get_turn_context()
        assert "vesuvius" in ctx.lower()

    def test_get_turn_context_no_planetary_without_time(self, manager):
        """Without game_time, no planetary block is injected."""
        manager.create_campaign("Test", starting_region="italia")
        ctx = manager.get_turn_context()
        # No day_of_week set, so no planetary block
        assert "Planetary Hour" not in ctx

    def test_get_turn_context_deterministic(self, manager):
        """Same campaign state -> same context bytes."""
        manager.create_campaign("Test", starting_region="aegyptus")
        manager.set_game_time(day_of_week="Thursday", hour=5)
        manager.set_world_flag("nile_flood", True)
        ctx1 = manager.get_turn_context()
        ctx2 = manager.get_turn_context()
        assert ctx1 == ctx2

    def test_budget_oversized_narrative_drops_oldest(self, manager):
        """Oversized narrative history: oldest turns drop, region survives."""
        manager.create_campaign("Test", starting_region="aegyptus")
        history = [
            {"turn": i, "text": f"Turn {i} narrative " + "x" * 300}
            for i in range(100)
        ]
        ctx = manager.get_turn_context(
            narrative_history=history,
            budget_tokens=300,  # Very tight budget
        )
        # Region block must survive (fixed, highest priority)
        assert "## Region" in ctx
        # Oldest turns should be dropped
        assert "Turn 0 narrative" not in ctx

    def test_budget_fixed_section_never_truncated(self, manager):
        """Region block is never truncated even under extreme budget pressure."""
        manager.create_campaign("Test", starting_region="aegyptus")
        # Extremely small budget
        ctx = manager.get_turn_context(budget_tokens=50)
        # Region block header must be present
        assert "## Region" in ctx

    def test_get_turn_context_with_character(self, manager):
        """Active character's humor appears in context."""
        manager.create_campaign("Test", starting_region="italia")
        manager.create_character(
            character_name="TestChar",
            character_class="miles",
            character_race="romani",
            ability_scores={
                'method': 'point_buy',
                'base_scores': {
                    'strength': 15,      # 9 pts
                    'dexterity': 14,     # 7 pts
                    'constitution': 13,  # 5 pts
                    'intelligence': 10,  # 2 pts
                    'wisdom': 10,        # 2 pts
                    'charisma': 10       # 2 pts
                    # Total: 27 pts
                }
            }
        )
        ctx = manager.get_turn_context()
        # Character has sanguine humor by default (from template)
        # The humor block should appear
        assert "Humoral" in ctx or "sanguine" in ctx.lower() or "blood" in ctx.lower()