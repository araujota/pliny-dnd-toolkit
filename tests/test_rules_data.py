"""Tests for rules data loader."""

import json
import tempfile
from pathlib import Path

import pytest

from dm_engine.rules_data import RulesData, RulesDataError


@pytest.fixture
def valid_rules_dir():
    """Create a temporary directory with valid rules JSON files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        rules_dir = Path(tmpdir)

        # Write valid conditions.json
        conditions = {
            "poisoned": {
                "duration_hours": 1,
                "description": "Disadvantage on attack rolls and ability checks",
                "removal": "spell, restoration",
            },
            "blinded": {
                "duration_hours": None,
                "description": "Can't see",
                "removal": "spell",
            },
        }
        (rules_dir / "conditions.json").write_text(json.dumps(conditions))

        # Write valid spells.json
        spells = {
            "version": "1.0",
            "spells": {
                "cure_wounds": {
                    "level": 1,
                    "school": "evocation",
                    "casting_time": "1 action",
                    "range": "touch",
                    "components": ["V", "S"],
                    "duration": "instantaneous",
                    "healing_dice": "1d8",
                },
                "fireball": {
                    "level": 3,
                    "school": "evocation",
                    "casting_time": "1 action",
                    "range": "150 feet",
                    "components": ["V", "S", "M"],
                    "duration": "instantaneous",
                    "damage_dice": "8d6",
                    "damage_type": "fire",
                },
            },
        }
        (rules_dir / "spells.json").write_text(json.dumps(spells))

        # Write valid items.json
        items = {
            "version": "1.0",
            "items": {
                "longsword": {
                    "category": "martial_melee",
                    "value_cp": 1500,
                    "weight": 3.0,
                    "damage_dice": "1d8",
                    "damage_type": "slashing",
                },
                "potion_of_healing": {
                    "category": "potion",
                    "value_cp": 500,
                    "weight": 0.1,
                    "healing_dice": "2d4 + 2",
                },
            },
        }
        (rules_dir / "items.json").write_text(json.dumps(items))

        yield rules_dir


class TestRulesDataLoading:
    """Test loading valid rules data."""

    def test_load_valid_rules(self, valid_rules_dir):
        """Valid JSON files load without error."""
        rules = RulesData(valid_rules_dir)

        assert rules.version == "1.0"
        assert len(rules.all_conditions()) == 2
        assert len(rules.all_spells()) == 2
        assert len(rules.all_items()) == 2

    def test_get_condition(self, valid_rules_dir):
        """Can retrieve condition by name."""
        rules = RulesData(valid_rules_dir)

        poisoned = rules.get_condition("poisoned")
        assert poisoned is not None
        assert poisoned.name == "poisoned"
        assert poisoned.duration_hours == 1
        assert "Disadvantage" in poisoned.description

    def test_get_spell(self, valid_rules_dir):
        """Can retrieve spell by name."""
        rules = RulesData(valid_rules_dir)

        fireball = rules.get_spell("fireball")
        assert fireball is not None
        assert fireball.level == 3
        assert fireball.school == "evocation"
        assert "damage_dice" in fireball.effects

    def test_get_item(self, valid_rules_dir):
        """Can retrieve item by name."""
        rules = RulesData(valid_rules_dir)

        longsword = rules.get_item("longsword")
        assert longsword is not None
        assert longsword.category == "martial_melee"
        assert longsword.value_cp == 1500

    def test_nonexistent_entity_returns_none(self, valid_rules_dir):
        """Requesting nonexistent entity returns None."""
        rules = RulesData(valid_rules_dir)

        assert rules.get_condition("nonexistent") is None
        assert rules.get_spell("nonexistent") is None
        assert rules.get_item("nonexistent") is None


class TestRulesDataValidation:
    """Test validation errors for invalid data."""

    def test_missing_condition_description_raises(self):
        """Condition without 'description' raises RulesDataError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            rules_dir = Path(tmpdir)

            # Write invalid conditions (missing description)
            conditions = {
                "poisoned": {
                    "duration_hours": 1,
                    "removal": "spell",
                },
            }
            (rules_dir / "conditions.json").write_text(json.dumps(conditions))

            # Write minimal spells/items to satisfy loader
            (rules_dir / "spells.json").write_text(
                json.dumps({"version": "1.0", "spells": {}})
            )
            (rules_dir / "items.json").write_text(
                json.dumps({"version": "1.0", "items": {}})
            )

            with pytest.raises(RulesDataError, match="missing required field 'description'"):
                RulesData(rules_dir)

    def test_invalid_spell_level_raises(self):
        """Spell with level > 9 raises RulesDataError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            rules_dir = Path(tmpdir)

            (rules_dir / "conditions.json").write_text(
                json.dumps({"poisoned": {"duration_hours": 1, "description": "test", "removal": "spell"}})
            )

            # Write invalid spells (level 10)
            spells = {
                "version": "1.0",
                "spells": {
                    "wish": {
                        "level": 10,
                        "school": "conjunction",
                        "casting_time": "1 action",
                        "range": "self",
                        "components": ["V"],
                        "duration": "instantaneous",
                    },
                },
            }
            (rules_dir / "spells.json").write_text(json.dumps(spells))

            (rules_dir / "items.json").write_text(
                json.dumps({"version": "1.0", "items": {}})
            )

            with pytest.raises(RulesDataError, match="invalid level 10"):
                RulesData(rules_dir)

    def test_negative_item_value_raises(self):
        """Item with negative value raises RulesDataError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            rules_dir = Path(tmpdir)

            (rules_dir / "conditions.json").write_text(
                json.dumps({"poisoned": {"duration_hours": 1, "description": "test", "removal": "spell"}})
            )
            (rules_dir / "spells.json").write_text(
                json.dumps({"version": "1.0", "spells": {}})
            )

            # Write invalid items (negative value)
            items = {
                "version": "1.0",
                "items": {
                    "cursed_item": {
                        "category": "cursed",
                        "value_cp": -100,
                        "weight": 1.0,
                    },
                },
            }
            (rules_dir / "items.json").write_text(json.dumps(items))

            with pytest.raises(RulesDataError, match="negative value"):
                RulesData(rules_dir)

    def test_version_mismatch_raises(self):
        """Mismatched versions between spells.json and items.json raises RulesDataError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            rules_dir = Path(tmpdir)

            (rules_dir / "conditions.json").write_text(
                json.dumps({"poisoned": {"duration_hours": 1, "description": "test", "removal": "spell"}})
            )

            # Version 1.0 spells
            (rules_dir / "spells.json").write_text(
                json.dumps({"version": "1.0", "spells": {}})
            )

            # Version 2.0 items (mismatch)
            (rules_dir / "items.json").write_text(
                json.dumps({"version": "2.0", "items": {}})
            )

            with pytest.raises(RulesDataError, match="version mismatch"):
                RulesData(rules_dir)


class TestCampaignVersionValidation:
    """Test campaign rules version compatibility checks."""

    def test_compatible_version(self, valid_rules_dir):
        """Matching version returns True."""
        rules = RulesData(valid_rules_dir)

        assert rules.validate_campaign_version("1.0") is True

    def test_incompatible_version(self, valid_rules_dir):
        """Non-matching version returns False."""
        rules = RulesData(valid_rules_dir)

        assert rules.validate_campaign_version("0.9") is False
        assert rules.validate_campaign_version("2.0") is False