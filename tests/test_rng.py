"""Tests for the RNG service."""

import pytest

from dm_engine.rng import RNGService, DieRoll


class TestRNGServiceSeeding:
    def test_same_seed_reproduces_same_sequence(self):
        """Two RNGService instances with the same master seed produce identical sequences."""
        rng1 = RNGService(master_seed=42)
        rng2 = RNGService(master_seed=42)

        rolls1 = [rng1.roll_d20("initiative") for _ in range(10)]
        rolls2 = [rng2.roll_d20("initiative") for _ in range(10)]

        assert rolls1 == rolls2

    def test_different_seeds_produce_different_sequences(self):
        """Different master seeds produce different sequences."""
        rng1 = RNGService(master_seed=42)
        rng2 = RNGService(master_seed=99)

        rolls1 = [rng1.roll_d20("initiative") for _ in range(10)]
        rolls2 = [rng2.roll_d20("initiative") for _ in range(10)]

        assert rolls1 != rolls2

    def test_different_streams_are_independent(self):
        """Drawing from different streams produces different sequences."""
        rng = RNGService(master_seed=42)

        initiative_rolls = [rng.roll_d20("initiative") for _ in range(10)]
        damage_rolls = [rng.roll_d20("damage") for _ in range(10)]

        assert initiative_rolls != damage_rolls

    def test_stream_isolation(self):
        """Drawing from one stream does not affect another stream's sequence."""
        rng = RNGService(master_seed=42)

        # Draw from damage stream first
        damage_before = [rng.roll_d20("damage") for _ in range(5)]

        # Now draw from initiative stream
        initiative_rolls = [rng.roll_d20("initiative") for _ in range(5)]

        # Draw from damage stream again
        damage_after = [rng.roll_d20("damage") for _ in range(5)]

        # The damage stream should have advanced, not reset
        assert damage_before != damage_after


class TestDieExpressionParsing:
    def test_simple_expression(self):
        """Parse and roll '2d6+3'."""
        rng = RNGService(master_seed=42)
        result = rng.roll("damage", "2d6+3")

        assert isinstance(result, DieRoll)
        assert len(result.individual_rolls) == 2
        assert all(1 <= r <= 6 for r in result.individual_rolls)
        assert result.modifier == 3
        assert result.total == sum(result.individual_rolls) + 3

    def test_expression_without_modifier(self):
        """Parse and roll '1d20' (no modifier)."""
        rng = RNGService(master_seed=42)
        result = rng.roll("attack", "1d20")

        assert len(result.individual_rolls) == 1
        assert 1 <= result.individual_rolls[0] <= 20
        assert result.modifier == 0
        assert result.total == result.individual_rolls[0]

    def test_expression_with_negative_modifier(self):
        """Parse and roll '2d6-1'."""
        rng = RNGService(master_seed=42)
        result = rng.roll("damage", "2d6-1")

        assert result.modifier == -1
        assert result.total == sum(result.individual_rolls) - 1

    def test_invalid_expression_raises(self):
        """Invalid dice expression raises ValueError."""
        rng = RNGService(master_seed=42)

        with pytest.raises(ValueError, match="Invalid dice expression"):
            rng.roll("test", "invalid")

        with pytest.raises(ValueError, match="Invalid dice expression"):
            rng.roll("test", "2d")

        with pytest.raises(ValueError, match="Invalid dice expression"):
            rng.roll("test", "d6")


class TestAdvantageRolls:
    def test_advantage_returns_two_rolls(self):
        """Advantage roll returns two d20 results."""
        rng = RNGService(master_seed=42)
        roll1, roll2 = rng.roll_d20_with_advantage("check")

        assert 1 <= roll1 <= 20
        assert 1 <= roll2 <= 20

    def test_advantage_is_deterministic(self):
        """Same seed produces same advantage rolls."""
        rng1 = RNGService(master_seed=42)
        rng2 = RNGService(master_seed=42)

        rolls1 = rng1.roll_d20_with_advantage("check")
        rolls2 = rng2.roll_d20_with_advantage("check")

        assert rolls1 == rolls2


class TestInitiativeRolls:
    def test_initiative_roll_count(self):
        """Initiative rolls match combatant count."""
        rng = RNGService(master_seed=42)
        rolls = rng.roll_initiative("initiative", 5)

        assert len(rolls) == 5
        assert all(1 <= r <= 20 for r in rolls)

    def test_initiative_is_deterministic(self):
        """Same seed produces same initiative order."""
        rng1 = RNGService(master_seed=42)
        rng2 = RNGService(master_seed=42)

        rolls1 = rng1.roll_initiative("initiative", 4)
        rolls2 = rng2.roll_initiative("initiative", 4)

        assert rolls1 == rolls2