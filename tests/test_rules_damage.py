"""Tests for rules engine: damage application."""

import pytest

from dm_engine.rules import apply_damage


class TestApplyDamage:
    def test_basic_damage(self):
        """Basic damage reduces HP."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=10,
            damage_type="slashing",
            current_hp=20,
        )

        assert final_damage == 10
        assert new_hp == 10
        assert is_dead is False

    def test_damage_kills_at_zero_hp(self):
        """Damage that reduces HP to 0 or below causes death."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=25,
            damage_type="slashing",
            current_hp=20,
        )

        assert final_damage == 25
        assert new_hp == 0
        assert is_dead is True

    def test_resistance_halves_damage(self):
        """Resistance halves damage (round down)."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=15,
            damage_type="fire",
            target_resistances=frozenset({"fire"}),
            current_hp=30,
        )

        assert final_damage == 7  # 15 // 2
        assert new_hp == 23

    def test_vulnerability_doubles_damage(self):
        """Vulnerability doubles damage."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=10,
            damage_type="lightning",
            target_vulnerabilities=frozenset({"lightning"}),
            current_hp=25,
        )

        assert final_damage == 20  # 10 * 2
        assert new_hp == 5

    def test_immunity_zeroes_damage(self):
        """Immunity reduces damage to zero."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=50,
            damage_type="poison",
            target_immunities=frozenset({"poison"}),
            current_hp=30,
        )

        assert final_damage == 0
        assert new_hp == 30
        assert is_dead is False

    def test_temp_hp_absorbs_first(self):
        """Temp HP absorbs damage before real HP."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=8,
            damage_type="slashing",
            temp_hp=5,
            current_hp=20,
        )

        # 5 temp HP absorbed, 3 remaining damage
        assert final_damage == 3
        assert new_hp == 17  # 20 - 3
        assert is_dead is False

    def test_temp_hp_fully_absorbs(self):
        """Temp HP can fully absorb damage."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=5,
            damage_type="slashing",
            temp_hp=10,
            current_hp=20,
        )

        assert final_damage == 0
        assert new_hp == 20
        assert is_dead is False

    def test_resistance_and_temp_hp_combined(self):
        """Resistance applies before temp HP absorption."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=20,
            damage_type="cold",
            target_resistances=frozenset({"cold"}),
            temp_hp=5,
            current_hp=25,
        )

        # 20 cold damage -> 10 after resistance -> 5 absorbed by temp HP -> 5 to HP
        assert final_damage == 5
        assert new_hp == 20

    def test_vulnerability_and_temp_hp_combined(self):
        """Vulnerability applies before temp HP absorption."""
        final_damage, new_hp, is_dead = apply_damage(
            damage=8,
            damage_type="fire",
            target_vulnerabilities=frozenset({"fire"}),
            temp_hp=10,
            current_hp=20,
        )

        # 8 fire damage -> 16 after vulnerability -> 10 absorbed by temp HP -> 6 to HP
        assert final_damage == 6
        assert new_hp == 14