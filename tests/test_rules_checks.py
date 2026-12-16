"""Tests for rules engine: ability checks and saving throws."""

import pytest

from dm_engine.rules import (
    Outcome,
    ResolutionResult,
    apply_advantage,
    resolve_ability_check,
    resolve_saving_throw,
)


class TestApplyAdvantage:
    def test_advantage_takes_higher(self):
        """Advantage takes the higher of two rolls."""
        assert apply_advantage((15, 8), advantage=True) == 15
        assert apply_advantage((3, 19), advantage=True) == 19

    def test_disadvantage_takes_lower(self):
        """Disadvantage takes the lower of two rolls."""
        assert apply_advantage((15, 8), advantage=False) == 8
        assert apply_advantage((3, 19), advantage=False) == 3

    def test_single_roll_unchanged(self):
        """Single roll is returned as-is regardless of advantage flag."""
        assert apply_advantage((12,), advantage=True) == 12
        assert apply_advantage((12,), advantage=False) == 12


class TestResolveAbilityCheck:
    def test_success_when_total_meets_dc(self):
        """Check succeeds when total >= DC."""
        result = resolve_ability_check(
            rolls=(15,),
            modifier=3,
            dc=15,
            proficient=False,
        )

        assert result.outcome == Outcome.SUCCESS
        assert result.total == 18  # 15 + 3
        assert result.dc == 15

    def test_failure_when_total_below_dc(self):
        """Check fails when total < DC."""
        result = resolve_ability_check(
            rolls=(8,),
            modifier=2,
            dc=15,
            proficient=False,
        )

        assert result.outcome == Outcome.FAILURE
        assert result.total == 10  # 8 + 2
        assert result.dc == 15

    def test_proficiency_bonus_applied(self):
        """Proficiency bonus is added when proficient=True."""
        result = resolve_ability_check(
            rolls=(10,),
            modifier=2,
            dc=15,
            proficient=True,
            prof_bonus=3,
        )

        assert result.total == 15  # 10 + 2 + 3
        assert result.modifier == 5  # 2 + 3

    def test_advantage_uses_higher_roll(self):
        """Advantage rolls 2d20 and uses the higher."""
        result = resolve_ability_check(
            rolls=(8, 18),
            modifier=3,
            dc=15,
            proficient=False,
            advantage=True,
        )

        assert len(result.rolls) == 2
        assert result.total == 21  # 18 + 3
        assert result.outcome == Outcome.SUCCESS

    def test_disadvantage_uses_lower_roll(self):
        """Disadvantage rolls 2d20 and uses the lower."""
        result = resolve_ability_check(
            rolls=(8, 18),
            modifier=3,
            dc=15,
            proficient=False,
            advantage=False,
        )

        assert len(result.rolls) == 2
        assert result.total == 11  # 8 + 3
        assert result.outcome == Outcome.FAILURE

    def test_natural_20_hook(self):
        """Natural 20 is flagged in narrative hooks."""
        result = resolve_ability_check(
            rolls=(20,),
            modifier=0,
            dc=15,
        )

        assert "natural 20 rolled" in result.narrative_hooks

    def test_natural_1_hook(self):
        """Natural 1 is flagged in narrative hooks."""
        result = resolve_ability_check(
            rolls=(1,),
            modifier=5,
            dc=15,
        )

        assert "natural 1 rolled" in result.narrative_hooks


class TestResolveSavingThrow:
    def test_saving_throw_same_as_check(self):
        """Saving throw uses same mechanics as ability check."""
        result = resolve_saving_throw(
            rolls=(14,),
            modifier=2,
            dc=14,
            proficient=False,
        )

        assert result.outcome == Outcome.SUCCESS
        assert result.total == 16  # 14 + 2

    def test_saving_throw_with_proficiency(self):
        """Saving throw can include proficiency bonus."""
        result = resolve_saving_throw(
            rolls=(10,),
            modifier=1,
            dc=15,
            proficient=True,
            prof_bonus=2,
        )

        assert result.total == 13  # 10 + 1 + 2
        assert result.outcome == Outcome.FAILURE