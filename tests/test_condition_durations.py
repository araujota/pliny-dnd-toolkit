"""Tests for condition duration and expiry."""

import tempfile
from pathlib import Path

import pytest

from dm_engine.rng import RNGService
from dm_engine.events import EventStore
from dm_engine.state import CampaignState, CharacterState
from dm_engine.persistence import CampaignStore
from dm_engine.condition_mutations import ConditionMutator


@pytest.fixture
def condition_env():
    """Create condition testing environment."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "condition_test.db"

        event_store = EventStore(db_path)
        store = CampaignStore(db_path, event_store)
        mutator = ConditionMutator(store, event_store)

        # Create campaign with a character
        store.create_campaign("camp_cond", "Condition Test Campaign", master_seed=54321)

        fighter = CharacterState(
            id="fighter_1",
            campaign_id="camp_cond",
            character_type="pc",
            name="Thorin Ironforge",
            hp_current=30,
            hp_max=30,
            ac=18,
            conditions={"poisoned": {"expiry_time_hours": 10}},
        )

        campaign = store.load_campaign("camp_cond")
        assert campaign is not None
        campaign.characters[fighter.id] = fighter
        store.save_campaign(campaign)

        yield {
            "event_store": event_store,
            "store": store,
            "mutator": mutator,
        }

        store.close()
        event_store.close()


class TestConditionDuration:
    """Test condition duration management."""

    def test_set_condition_duration(self, condition_env):
        """Setting duration updates condition metadata."""
        env = condition_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Set poisoned to expire at hour 10
        mutator.set_condition_duration("camp_cond", "fighter_1", "poisoned", 10)

        # Check duration set
        campaign = env["store"].load_campaign("camp_cond")
        assert campaign is not None
        fighter = campaign.characters["fighter_1"]
        assert fighter.conditions["poisoned"]["expiry_time_hours"] == 10

        # Check event emitted
        events = event_store.get_events("camp_cond")
        duration_events = [e for e in events if e.event_type == "condition_duration_set"]
        assert len(duration_events) == 1
        assert duration_events[0].payload["expiry_time_hours"] == 10

    def test_set_duration_nonexistent_condition_raises(self, condition_env):
        """Setting duration for nonexistent condition raises RuleViolationError."""
        from dm_engine.state import RuleViolationError

        env = condition_env
        mutator = env["mutator"]

        with pytest.raises(RuleViolationError, match="does not have condition"):
            mutator.set_condition_duration("camp_cond", "fighter_1", "blinded", 5)


class TestConditionCleanup:
    """Test condition expiry cleanup."""

    def test_cleanup_expired_conditions(self, condition_env):
        """Expired conditions are removed."""
        env = condition_env
        mutator = env["mutator"]
        event_store = env["event_store"]

        # Fighter starts with poisoned expiry at hour 10
        # Cleanup at hour 15 (should remove poisoned)
        expired = mutator.cleanup_expired_conditions("camp_cond", 15)

        assert "fighter_1" in expired
        assert "poisoned" in expired["fighter_1"]

        # Verify condition removed
        campaign = env["store"].load_campaign("camp_cond")
        assert campaign is not None
        fighter = campaign.characters["fighter_1"]
        assert "poisoned" not in fighter.conditions

        # Check event emitted
        events = event_store.get_events("camp_cond")
        expire_events = [e for e in events if e.event_type == "condition_expired"]
        assert len(expire_events) == 1
        assert expire_events[0].payload["expired_at_hours"] == 15

    def test_cleanup_at_exact_expiry_removes_condition(self, condition_env):
        """Condition expires at exact expiry time."""
        env = condition_env
        mutator = env["mutator"]

        # Fighter starts with poisoned expiry at hour 10
        # Cleanup at exact expiry hour
        expired = mutator.cleanup_expired_conditions("camp_cond", 10)

        assert "poisoned" in expired.get("fighter_1", [])

    def test_cleanup_before_expiry_keeps_condition(self, condition_env):
        """Conditions not yet expired are kept."""
        env = condition_env
        mutator = env["mutator"]

        # Fighter starts with poisoned expiry at hour 10
        # Cleanup at hour 5 (before expiry)
        expired = mutator.cleanup_expired_conditions("camp_cond", 5)

        assert "fighter_1" not in expired

        # Verify condition still present
        campaign = env["store"].load_campaign("camp_cond")
        assert campaign is not None
        fighter = campaign.characters["fighter_1"]
        assert "poisoned" in fighter.conditions

    def test_multiple_characters_cleanup(self, condition_env):
        """Cleanup works across multiple characters."""
        env = condition_env
        mutator = env["mutator"]
        store = env["store"]

        # Add a second character with different expiry times
        campaign = store.load_campaign("camp_cond")
        assert campaign is not None

        wizard = CharacterState(
            id="wizard_1",
            campaign_id="camp_cond",
            character_type="pc",
            name="Elara",
            hp_current=20,
            hp_max=20,
            ac=12,
            conditions={
                "blinded": {"expiry_time_hours": 5},
                "poisoned": {"expiry_time_hours": 15},
            },
        )
        campaign.characters[wizard.id] = wizard
        store.save_campaign(campaign)

        # Cleanup at hour 10
        expired = mutator.cleanup_expired_conditions("camp_cond", 10)

        # Fighter's poisoned (expiry 10) should be removed
        assert "poisoned" in expired.get("fighter_1", [])

        # Wizard's blinded (expiry 5) should be removed, but poisoned (expiry 15) should not
        assert "blinded" in expired.get("wizard_1", [])
        assert "poisoned" not in expired.get("wizard_1", [])

    def test_get_expired_conditions_check_only(self, condition_env):
        """get_expired_conditions checks without removing."""
        env = condition_env
        mutator = env["mutator"]

        # Fighter starts with poisoned expiry at hour 10
        # Check at hour 15 (should be expired)
        expired = mutator.get_expired_conditions("camp_cond", 15)
        assert "fighter_1" in expired
        assert "poisoned" in expired["fighter_1"]

        # Verify condition NOT removed
        campaign = env["store"].load_campaign("camp_cond")
        assert campaign is not None
        fighter = campaign.characters["fighter_1"]
        assert "poisoned" in fighter.conditions