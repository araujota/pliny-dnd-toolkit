"""Tests for campaign state persistence."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.state import CampaignState, CharacterState, AbilityScores
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore


@pytest.fixture
def campaign_store():
    """Create a temporary CampaignStore for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_campaign.db"
        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        yield store
        store.close()
        event_store.close()


class TestCampaignCreation:
    def test_create_campaign(self, campaign_store):
        """Can create a new campaign."""
        campaign = campaign_store.create_campaign("camp_1", "Test Campaign", master_seed=42)

        assert campaign.id == "camp_1"
        assert campaign.name == "Test Campaign"
        assert campaign.master_seed == 42

    def test_load_campaign(self, campaign_store):
        """Can load a campaign by ID."""
        campaign_store.create_campaign("camp_1", "Test Campaign", master_seed=42)
        loaded = campaign_store.load_campaign("camp_1")

        assert loaded is not None
        assert loaded.id == "camp_1"
        assert loaded.name == "Test Campaign"
        assert loaded.master_seed == 42

    def test_load_nonexistent_campaign(self, campaign_store):
        """Loading a nonexistent campaign returns None."""
        loaded = campaign_store.load_campaign("nonexistent")
        assert loaded is None


class TestCharacterPersistence:
    def test_save_and_load_character(self, campaign_store):
        """Can save and load a character."""
        campaign_store.create_campaign("camp_1", "Test Campaign")

        char = CharacterState(
            id="char_1",
            campaign_id="camp_1",
            character_type="pc",
            name="Thorin",
            ability_scores=AbilityScores(strength=16, dexterity=14),
            hp_current=28,
            hp_max=32,
            ac=18,
        )

        # Manually add to campaign and save
        campaign = campaign_store.load_campaign("camp_1")
        assert campaign is not None
        campaign.characters[char.id] = char
        campaign_store.save_campaign(campaign)

        # Load it back
        loaded = campaign_store.get_character("camp_1", "char_1")

        assert loaded is not None
        assert loaded.id == "char_1"
        assert loaded.name == "Thorin"
        assert loaded.ability_scores.strength == 16
        assert loaded.ability_scores.dexterity == 14
        assert loaded.hp_current == 28
        assert loaded.hp_max == 32
        assert loaded.ac == 18

    def test_get_nonexistent_character(self, campaign_store):
        """Getting a nonexistent character returns None."""
        campaign_store.create_campaign("camp_1", "Test Campaign")
        char = campaign_store.get_character("camp_1", "nonexistent")
        assert char is None