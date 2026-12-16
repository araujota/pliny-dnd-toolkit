"""Tests for Pliny class integration (change: pliny-5e-retrofit, task 1.4).

Verifies that create_character accepts Pliny class ids, stores the base_id
mapping, and that the class roster data loads and validates.
"""

import json
from pathlib import Path

import pytest

from campaign_mode_manager import CampaignModeManager

PROJECT_ROOT = Path(__file__).parent.parent
CLASSES_FILE = PROJECT_ROOT / "data" / "rules" / "classes.json"


@pytest.fixture
def manager(tmp_path):
    """Fresh manager with isolated campaigns/templates dirs."""
    m = CampaignModeManager()
    m.campaigns_dir = tmp_path / "campaigns"
    m.templates_dir = PROJECT_ROOT / "campaigns" / "templates"
    m.campaigns_dir.mkdir(parents=True, exist_ok=True)
    return m


@pytest.fixture
def campaign(manager):
    manager.create_campaign("Test Campaign", "Test")
    return manager.active_campaign


class TestClassRosterData:
    """The classes.json roster itself must be valid and complete."""

    def test_roster_loads_and_parses(self):
        data = json.loads(CLASSES_FILE.read_text(encoding="utf-8"))
        assert "classes" in data
        assert "new_classes" in data

    def test_all_renamed_classes_have_base_id(self):
        data = json.loads(CLASSES_FILE.read_text(encoding="utf-8"))
        for cid, c in data["classes"].items():
            assert "base_id" in c, f"{cid} missing base_id"
            assert "display_name" in c, f"{cid} missing display_name"
            assert "flavor" in c, f"{cid} missing flavor"

    def test_new_classes_have_scaffolding(self):
        data = json.loads(CLASSES_FILE.read_text(encoding="utf-8"))
        assert "alchemist" in data["new_classes"]
        assert "augur" in data["new_classes"]
        for cid in ("alchemist", "augur"):
            c = data["new_classes"][cid]
            assert "scaffolding" in c, f"{cid} missing scaffolding"
            assert "base_id" in c, f"{cid} missing base_id"

    def test_version_is_pliny(self):
        data = json.loads(CLASSES_FILE.read_text(encoding="utf-8"))
        assert data["metadata"]["version"] == "2.0.0-pliny"


class TestCreateCharacterWithPlinyClass:
    """create_character must accept Pliny class ids and record base mapping."""

    def test_create_character_with_miles_stores_base_id(self, manager, campaign):
        char = manager.create_character("Marcus", "miles", "Romani", ability_scores={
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
        assert "class_base_id" in char or "base_class_id" in char, (
            "character must store the 5e base class mapping"
        )

    def test_create_character_with_alchemist(self, manager, campaign):
        char = manager.create_character("Quinta", "alchemist", "Aegyptia", ability_scores={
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
        assert char["character_class"] == "alchemist"

    def test_create_character_with_augur(self, manager, campaign):
        char = manager.create_character("Publius", "augur", "Romani", ability_scores={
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
        assert char["character_class"] == "augur"

    def test_unknown_class_id_raises(self, manager, campaign):
        with pytest.raises(ValueError):
            manager.create_character("Nobody", "starlord", "Terrestrial", ability_scores={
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

    def test_existing_class_names_still_work(self, manager, campaign):
        """Backward compat: plain 5e class names still accepted."""
        char = manager.create_character("Gaius", "Fighter", "Romani", ability_scores={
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
        assert char["character_class"] == "Fighter"