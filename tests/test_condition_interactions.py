"""Tests for condition interaction rules — damage effects on conditions."""

import pytest

from dm_engine.condition_interactions import (
    apply_damage_condition_interaction,
    should_unconscious_end_on_damage,
    process_unconscious_on_damage,
)


class TestDamageBreaksConditions:
    """Test that damage removes invisible/hidden conditions."""

    def test_damage_removes_invisible(self):
        """Invisible condition is removed when damage is received."""
        conditions = {"invisible": {}, "blessed": {}}
        
        updated, removed = apply_damage_condition_interaction(conditions, damage_amount=5)
        
        assert "invisible" not in updated
        assert "invisible" in removed
        assert "blessed" in updated

    def test_damage_removes_hidden(self):
        """Hidden condition is removed when damage is received."""
        conditions = {"hidden": {}, "poisoned": {}}
        
        updated, removed = apply_damage_condition_interaction(conditions, damage_amount=3)
        
        assert "hidden" not in updated
        assert "hidden" in removed
        assert "poisoned" in updated

    def test_damage_removes_multiple_conditions(self):
        """Multiple damage-breaking conditions are all removed."""
        conditions = {"invisible": {}, "hidden": {}, "blessed": {}, "poisoned": {}}
        
        updated, removed = apply_damage_condition_interaction(conditions, damage_amount=10)
        
        assert "invisible" not in updated
        assert "hidden" not in updated
        assert "blessed" in updated
        assert "poisoned" in updated
        assert len(removed) == 2

    def test_no_damage_breaking_conditions(self):
        """Conditions not affected by damage remain."""
        conditions = {"blessed": {}, "poisoned": {}, "paralyzed": {}}
        
        updated, removed = apply_damage_condition_interaction(conditions, damage_amount=5)
        
        assert len(updated) == 3
        assert len(removed) == 0


class TestUnconsciousEnding:
    """Test unconscious condition ending when damage is received."""

    def test_unconscious_ends_on_damage(self):
        """Unconscious ends when damage is received and HP stays above 0."""
        conditions = {"unconscious": {}, "poisoned": {}}
        
        updated, was_ended = process_unconscious_on_damage(
            conditions, damage_amount=3, current_hp=10
        )
        
        assert "unconscious" not in updated
        assert was_ended is True
        assert "poisoned" in updated

    def test_unconscious_does_not_end_if_dying(self):
        """Unconscious does not end if damage brings HP to 0 or below."""
        conditions = {"unconscious": {}, "poisoned": {}}
        
        updated, was_ended = process_unconscious_on_damage(
            conditions, damage_amount=15, current_hp=10  # 10 - 15 = -5
        )
        
        assert "unconscious" in updated  # Still unconscious (dying)
        assert was_ended is False
        assert "poisoned" in updated

    def test_unconscious_does_not_end_if_hp_exactly_zero(self):
        """Unconscious does not end if damage brings HP to exactly 0."""
        conditions = {"unconscious": {}}
        
        updated, was_ended = process_unconscious_on_damage(
            conditions, damage_amount=10, current_hp=10  # 10 - 10 = 0
        )
        
        assert "unconscious" in updated  # Still unconscious (dying)
        assert was_ended is False

    def test_no_unconscious_condition(self):
        """No effect if character is not unconscious."""
        conditions = {"poisoned": {}, "blessed": {}}
        
        updated, was_ended = process_unconscious_on_damage(
            conditions, damage_amount=5, current_hp=15
        )
        
        assert was_ended is False
        assert len(updated) == 2

    def test_should_unconscious_end_helper(self):
        """Helper function correctly determines if unconscious should end."""
        # Damage that leaves HP > 0: unconscious ends
        assert should_unconscious_end_on_damage(10, 5) is True
        assert should_unconscious_end_on_damage(10, 1) is True
        
        # Damage that brings HP to 0 or below: unconscious doesn't end
        assert should_unconscious_end_on_damage(10, 10) is False
        assert should_unconscious_end_on_damage(10, 15) is False
        assert should_unconscious_end_on_damage(5, 5) is False