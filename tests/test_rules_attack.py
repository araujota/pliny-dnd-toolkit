"""Tests for rules engine: attack resolution."""

import pytest

from dm_engine.rules import Outcome, resolve_attack


class TestResolveAttack:
    def test_hit_when_total_meets_ac(self):
        """Attack hits when d20 + modifier >= AC."""
        result = resolve_attack(
            attack_roll=15,
            attack_modifier=5,
            target_ac=18,
        )

        assert result.outcome == Outcome.HIT
        assert result.total == 20  # 15 + 5
        assert result.dc == 18  # AC

    def test_miss_when_total_below_ac(self):
        """Attack misses when d20 + modifier < AC."""
        result = resolve_attack(
            attack_roll=8,
            attack_modifier=3,
            target_ac=15,
        )

        assert result.outcome == Outcome.MISS
        assert result.total == 11  # 8 + 3

    def test_natural_20_is_critical_hit(self):
        """Natural 20 is always a critical hit, regardless of AC."""
        result = resolve_attack(
            attack_roll=20,
            attack_modifier=0,
            target_ac=30,  # Even against very high AC
        )

        assert result.outcome == Outcome.CRITICAL_SUCCESS
        assert "critical hit" in result.narrative_hooks

    def test_natural_1_is_critical_miss(self):
        """Natural 1 is always a miss, regardless of modifier."""
        result = resolve_attack(
            attack_roll=1,
            attack_modifier=10,
            target_ac=5,  # Even against very low AC
        )

        assert result.outcome == Outcome.CRITICAL_FAILURE
        assert "critical miss" in result.narrative_hooks

    def test_exact_ac_hit(self):
        """Attack hits when total exactly equals AC."""
        result = resolve_attack(
            attack_roll=13,
            attack_modifier=2,
            target_ac=15,
        )

        assert result.outcome == Outcome.HIT
        assert result.total == 15

    def test_negative_modifier(self):
        """Attack works with negative modifiers."""
        result = resolve_attack(
            attack_roll=10,
            attack_modifier=-2,
            target_ac=12,
        )

        assert result.outcome == Outcome.MISS
        assert result.total == 8  # 10 - 2