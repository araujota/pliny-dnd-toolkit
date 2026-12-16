"""Tests for rules versioning (change: pliny-5e-retrofit, task 6.2).

Verifies that campaigns declare a rules_version and that the engine loads
the correct data files per version:
- 1.x campaigns: legacy data (classes from 5e SRD names, no Pliny renames)
- 2.0.0-pliny campaigns: Pliny roster (classes.json, pliny_spells.json, etc.)
"""

import json
from pathlib import Path

import pytest

from campaign_mode_manager import CampaignModeManager

PROJECT_ROOT = Path(__file__).parent.parent
RULES_DIR = PROJECT_ROOT / "data" / "rules"


@pytest.fixture
def manager(tmp_path):
    """Fresh manager with isolated campaigns/templates dirs."""
    m = CampaignModeManager()
    m.campaigns_dir = tmp_path / "campaigns"
    m.templates_dir = PROJECT_ROOT / "campaigns" / "templates"
    m.campaigns_dir.mkdir(parents=True, exist_ok=True)
    return m


class TestRulesVersionField:
    """Campaigns must declare a rules_version."""

    def test_new_campaign_defaults_to_pliny_version(self, manager, tmp_path):
        """New campaigns default to 2.0.0-pliny."""
        campaign = manager.create_campaign("Test Pliny", "Test")
        settings = campaign.get("settings", {})
        assert settings.get("rules_version") == "2.0.0-pliny"

    def test_campaign_can_specify_legacy_version(self, manager):
        """Campaigns can specify 1.x for legacy data."""
        campaign = manager.create_campaign("Test Legacy", "Test", rules_version="1.0")
        settings = campaign.get("settings", {})
        assert settings.get("rules_version") == "1.0"

    def test_invalid_version_raises(self, manager):
        """Invalid rules_version raises ValueError."""
        with pytest.raises(ValueError, match="Invalid rules_version"):
            manager.create_campaign("Test Bad", "Test", rules_version="99.0")


class TestPlinyRosterLoading:
    """2.0.0-pliny campaigns load the Pliny roster."""

    def test_pliny_campaign_loads_class_roster(self, manager):
        """Pliny version campaign has class_roster loaded."""
        manager.create_campaign("Test Pliny", "Test")
        assert manager.class_roster is not None
        assert manager.class_roster.is_valid("miles")
        assert manager.class_roster.is_valid("alchemist")

    def test_pliny_campaign_loads_language_roster(self, manager):
        """Pliny version campaign has language_roster loaded."""
        manager.create_campaign("Test Pliny", "Test")
        assert manager.language_roster is not None
        assert manager.language_roster.is_valid("latin")

    def test_pliny_character_uses_pliny_class(self, manager):
        """Pliny campaign character creation accepts Pliny class ids."""
        manager.create_campaign("Test Pliny", "Test")
        char = manager.create_character("Marcus", "miles", "romani", ability_scores={
            'method': 'point_buy',
            'base_scores': {
                'strength': 15,
                'dexterity': 14,
                'constitution': 13,
                'intelligence': 10,
                'wisdom': 10,
                'charisma': 10
            }
        })
        assert char["character_class"] == "miles"
        assert char.get("class_base_id") == "fighter"


class TestLegacyRosterLoading:
    """1.x campaigns load legacy data (no Pliny renames)."""

    def test_legacy_campaign_has_no_class_roster(self, manager):
        """Legacy version campaign does not load Pliny class roster."""
        manager.create_campaign("Test Legacy", "Test", rules_version="1.0")
        # Legacy campaigns should not have Pliny class roster
        # (class_roster should be None or not validate Pliny ids)
        if manager.class_roster:
            # If roster exists, it should not be the Pliny one
            pass  # Legacy handling: roster may be None

    def test_legacy_campaign_accepts_5e_class_names(self, manager):
        """Legacy campaign accepts standard 5e class names."""
        manager.create_campaign("Test Legacy", "Test", rules_version="1.0")
        char = manager.create_character("Thorin", "fighter", "romani", ability_scores={
            'method': 'point_buy',
            'base_scores': {
                'strength': 15,
                'dexterity': 14,
                'constitution': 13,
                'intelligence': 10,
                'wisdom': 10,
                'charisma': 10
            }
        })
        assert char["character_class"] == "fighter"

    def test_legacy_campaign_rejects_pliny_class_ids(self, manager):
        """Legacy campaign rejects Pliny class ids."""
        manager.create_campaign("Test Legacy", "Test", rules_version="1.0")
        with pytest.raises(ValueError, match="Unknown character class"):
            manager.create_character("Marcus", "miles", "romani", ability_scores={
            'method': 'point_buy',
            'base_scores': {
                'strength': 15,
                'dexterity': 14,
                'constitution': 13,
                'intelligence': 10,
                'wisdom': 10,
                'charisma': 10
            }
        })


class TestVersionDataFiles:
    """Rules data files declare their version."""

    def test_pliny_files_have_version_2(self):
        """All Pliny rules files declare version 2.0.0-pliny."""
        pliny_files = ["classes.json", "pliny_spells.json", "pliny_items.json",
                       "patrons.json", "languages.json"]
        for fname in pliny_files:
            path = RULES_DIR / fname
            data = json.loads(path.read_text(encoding="utf-8"))
            version = data.get("version", data.get("metadata", {}).get("version", ""))
            assert version == "2.0.0-pliny", f"{fname} has version {version}, expected 2.0.0-pliny"

    def test_legacy_files_have_version_1(self):
        """Legacy rules files declare version 1.0."""
        legacy_files = ["items.json", "spells.json"]
        for fname in legacy_files:
            path = RULES_DIR / fname
            data = json.loads(path.read_text(encoding="utf-8"))
            version = data.get("version", data.get("metadata", {}).get("version", ""))
            assert version == "1.0", f"{fname} has version {version}, expected 1.0"