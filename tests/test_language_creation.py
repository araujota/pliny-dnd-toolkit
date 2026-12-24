"""Tests for culture-based starting languages in character creation (task 5.4).

Verifies that create_character assigns starting languages based on the
character's culture (character_race field), with appropriate fluency tiers.
"""

import json
from pathlib import Path

import pytest

from campaign_mode_manager import CampaignModeManager

PROJECT_ROOT = Path(__file__).parent.parent
LANGUAGES_FILE = PROJECT_ROOT / "data" / "rules" / "languages.json"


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


class TestCultureBasedStartingLanguages:
    """create_character must assign starting languages based on culture."""

    def test_romani_culture_gets_latin_fluent(self, manager, campaign):
        """Roman culture starts with Latin at fluent tier (lingua franca)."""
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
        languages = char.get("languages", [])
        assert len(languages) > 0
        # Find latin in languages list
        latin_entry = next((lang for lang in languages if lang.get("language_id") == "latin"), None)
        assert latin_entry is not None, "Romani character must have latin"
        assert latin_entry.get("tier") == "fluent", "Latin should start at fluent (lingua franca)"

    def test_graeci_culture_gets_greek_fluent(self, manager, campaign):
        """Greek culture starts with Greek at fluent tier."""
        char = manager.create_character("Alexandros", "rerum_investigator", "graeci", ability_scores={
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
        languages = char.get("languages", [])
        # Find graeca in languages list
        greek_entry = next((lang for lang in languages if lang.get("language_id") == "graeca"), None)
        assert greek_entry is not None, "Graeci character must have graeca"
        assert greek_entry.get("tier") == "fluent", "Greek should start at fluent"

    def test_aegyptii_culture_gets_egyptian(self, manager, campaign):
        """Egyptian culture starts with Egyptian language."""
        char = manager.create_character("Neferu", "pontifex", "aegyptii", ability_scores={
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
        languages = char.get("languages", [])
        # Find aegyptiaca in languages list
        egyptian_entry = next((lang for lang in languages if lang.get("language_id") == "aegyptiaca"), None)
        assert egyptian_entry is not None, "Aegyptii character must have aegyptiaca"

    def test_galli_culture_gets_gaulish(self, manager, campaign):
        """Gaulish culture starts with Gaulish language."""
        char = manager.create_character("Vercingetorix", "miles", "galli", ability_scores={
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
        languages = char.get("languages", [])
        # Find gaulish in languages list
        gaulish_entry = next((lang for lang in languages if lang.get("language_id") == "gaulish"), None)
        assert gaulish_entry is not None, "Galli character must have gaulish"

    def test_germani_culture_gets_germanic(self, manager, campaign):
        """Germanic culture starts with Germanic language."""
        char = manager.create_character("Arminius", "sagittarius", "germani", ability_scores={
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
        languages = char.get("languages", [])
        # Find germanic in languages list
        germanic_entry = next((lang for lang in languages if lang.get("language_id") == "germanic"), None)
        assert germanic_entry is not None, "Germani character must have germanic"

    def test_unknown_culture_gets_no_languages(self, manager, campaign):
        """Unknown culture gets no starting languages."""
        char = manager.create_character("Nobody", "miles", "unknown_culture", allow_custom_culture=True, ability_scores={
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
        languages = char.get("languages", [])
        assert len(languages) == 0, "Unknown culture should have no starting languages"

    def test_language_entry_has_required_fields(self, manager, campaign):
        """Each language entry must have language_id, tier, and weeks_studied."""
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
        languages = char.get("languages", [])
        for lang in languages:
            assert "language_id" in lang, "Language entry must have language_id"
            assert "tier" in lang, "Language entry must have tier"
            assert "weeks_studied" in lang, "Language entry must have weeks_studied"
            assert lang["weeks_studied"] == 0, "Starting languages have 0 weeks studied"


class TestLanguageRosterData:
    """The languages.json roster itself must be valid."""

    def test_roster_loads_and_parses(self):
        data = json.loads(LANGUAGES_FILE.read_text(encoding="utf-8"))
        assert "languages" in data
        assert len(data["languages"]) >= 12

    def test_all_languages_have_required_fields(self):
        data = json.loads(LANGUAGES_FILE.read_text(encoding="utf-8"))
        for lid, lang in data["languages"].items():
            for field in ["display_name", "script", "difficulty", "cultures", "regions"]:
                assert field in lang, f"{lid} missing {field}"

    def test_difficulty_values_valid(self):
        data = json.loads(LANGUAGES_FILE.read_text(encoding="utf-8"))
        valid_difficulties = {"common", "rare", "exotic"}
        for lid, lang in data["languages"].items():
            assert lang["difficulty"] in valid_difficulties, f"{lid} has invalid difficulty"