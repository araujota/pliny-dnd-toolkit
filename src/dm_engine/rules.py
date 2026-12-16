"""D&D 5e rules resolvers — pure functions, no I/O.

Design decision D3 (design.md): resolvers are pure functions over dataclass
inputs. The caller (state layer) injects rolls from the RNG service.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Outcome(str, Enum):
    """Possible outcomes of a mechanical resolution."""

    SUCCESS = "success"
    FAILURE = "failure"
    CRITICAL_SUCCESS = "critical_success"
    CRITICAL_FAILURE = "critical_failure"
    HIT = "hit"
    MISS = "miss"
    STABLE = "stable"
    DEAD = "dead"


@dataclass(frozen=True)
class DieRoll:
    """A single die roll result."""

    sides: int
    value: int

    @property
    def is_critical_success(self) -> bool:
        """Natural 20 on a d20."""
        return self.sides == 20 and self.value == 20

    @property
    def is_critical_failure(self) -> bool:
        """Natural 1 on a d20."""
        return self.sides == 20 and self.value == 1


@dataclass(frozen=True)
class ResolutionResult:
    """Result of resolving a mechanical action."""

    outcome: Outcome
    rolls: tuple[DieRoll, ...]
    modifier: int
    total: int
    dc: int | None
    narrative_hooks: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class StateDelta:
    """Changes to apply to game state."""

    hp_change: int = 0
    temp_hp_change: int = 0
    conditions_added: tuple[str, ...] = field(default_factory=tuple)
    conditions_removed: tuple[str, ...] = field(default_factory=tuple)
    spell_slots_expended: dict[int, int] = field(default_factory=dict)
    hit_dice_recovered: int = 0
    death_save_successes: int = 0
    death_save_failures: int = 0
    is_dead: bool = False
    is_stable: bool = False


def apply_advantage(rolls: tuple[int, ...], advantage: bool) -> int:
    """Apply advantage/disadvantage to a tuple of d20 rolls.

    advantage=True: take the higher roll.
    advantage=False: take the lower roll.
    Single roll: return it as-is.
    """
    if len(rolls) == 1:
        return rolls[0]
    return max(rolls) if advantage else min(rolls)


def resolve_ability_check(
    rolls: tuple[int, ...],
    modifier: int,
    dc: int,
    proficient: bool = False,
    prof_bonus: int = 0,
    advantage: bool = False,
) -> ResolutionResult:
    """Resolve a D&D 5e ability check.

    d20 + ability modifier + proficiency bonus (if applicable) vs DC.
    Advantage/disadvantage: roll 2d20, take higher/lower.
    """
    effective_roll = apply_advantage(rolls, advantage)
    total_mod = modifier + (prof_bonus if proficient else 0)
    total = effective_roll + total_mod

    outcome = Outcome.SUCCESS if total >= dc else Outcome.FAILURE

    hooks = []
    if rolls[0] == 20:
        hooks.append("natural 20 rolled")
    elif rolls[0] == 1:
        hooks.append("natural 1 rolled")

    return ResolutionResult(
        outcome=outcome,
        rolls=tuple(DieRoll(sides=20, value=r) for r in rolls),
        modifier=total_mod,
        total=total,
        dc=dc,
        narrative_hooks=tuple(hooks),
    )


def resolve_saving_throw(
    rolls: tuple[int, ...],
    modifier: int,
    dc: int,
    proficient: bool = False,
    prof_bonus: int = 0,
    advantage: bool = False,
) -> ResolutionResult:
    """Resolve a D&D 5e saving throw.

    Same mechanics as ability check.
    """
    return resolve_ability_check(rolls, modifier, dc, proficient, prof_bonus, advantage)


def resolve_attack(
    attack_roll: int,
    attack_modifier: int,
    target_ac: int,
) -> ResolutionResult:
    """Resolve a D&D 5e attack roll.

    d20 + attack modifier vs target AC.
    Natural 20: critical hit (always hits).
    Natural 1: automatic miss (configurable, but default per 5e RAW).
    """
    total = attack_roll + attack_modifier

    if attack_roll == 20:
        outcome = Outcome.CRITICAL_SUCCESS
        hooks = ("critical hit",)
    elif attack_roll == 1:
        outcome = Outcome.CRITICAL_FAILURE
        hooks = ("critical miss",)
    elif total >= target_ac:
        outcome = Outcome.HIT
        hooks = ()
    else:
        outcome = Outcome.MISS
        hooks = ()

    return ResolutionResult(
        outcome=outcome,
        rolls=(DieRoll(sides=20, value=attack_roll),),
        modifier=attack_modifier,
        total=total,
        dc=target_ac,
        narrative_hooks=hooks,
    )


def apply_damage(
    damage: int,
    damage_type: str,
    target_resistances: frozenset[str] = frozenset(),
    target_vulnerabilities: frozenset[str] = frozenset(),
    target_immunities: frozenset[str] = frozenset(),
    temp_hp: int = 0,
    current_hp: int = 1,
) -> tuple[int, int, bool]:
    """Apply damage to a target.

    Returns (final_damage, remaining_hp, is_dead).

    Resistance: halve damage (round down).
    Vulnerability: double damage.
    Immunity: zero damage.
    Temp HP absorbs first.
    Death at 0 HP.
    """
    if damage_type in target_immunities:
        return (0, current_hp, False)

    final_damage = damage

    if damage_type in target_vulnerabilities:
        final_damage *= 2
    elif damage_type in target_resistances:
        final_damage //= 2

    # Temp HP absorbs first
    if temp_hp > 0:
        absorbed = min(temp_hp, final_damage)
        remaining_temp = temp_hp - absorbed
        final_damage -= absorbed
        temp_hp = remaining_temp

    if final_damage <= 0:
        return (0, current_hp, current_hp <= 0)

    new_hp = current_hp - final_damage
    is_dead = new_hp <= 0

    return (final_damage, max(0, new_hp), is_dead)


def roll_death_save(death_save_roll: int) -> tuple[Outcome, int, int]:
    """Roll a death saving throw.

    Returns (outcome, successes, failures).

    Natural 20: regain 1 HP (critical success).
    10+: success.
    9 or lower: failure.
    Natural 1: two failures.
    """
    if death_save_roll == 20:
        return (Outcome.CRITICAL_SUCCESS, 0, 0)
    elif death_save_roll == 1:
        return (Outcome.CRITICAL_FAILURE, 0, 2)
    elif death_save_roll >= 10:
        return (Outcome.SUCCESS, 1, 0)
    else:
        return (Outcome.FAILURE, 0, 1)


def check_death_save_threshold(
    successes: int,
    failures: int,
) -> Outcome | None:
    """Check if death save thresholds are met.

    Returns STABLE if 3 successes, DEAD if 3 failures, None otherwise.
    """
    if successes >= 3:
        return Outcome.STABLE
    if failures >= 3:
        return Outcome.DEAD
    return None


def process_short_rest(
    current_hp: int,
    max_hp: int,
    current_hit_dice: int,
    max_hit_dice: int,
    hit_dice_spent: int,
    hit_dice_size: int,
    rolls: tuple[int, ...],
) -> tuple[int, int]:
    """Process a short rest.

    Spend hit dice to recover HP. Minimum 1 hit dice per rest.

    Returns (new_hp, hit_dice_spent).
    """
    if current_hp >= max_hp:
        return (current_hp, hit_dice_spent)

    # Spend at least 1 hit dice
    dice_to_spend = max(1, min(hit_dice_spent + 1, max_hit_dice))
    actual_spent = min(dice_to_spend, max_hit_dice - hit_dice_spent)

    if actual_spent <= 0:
        return (current_hp, hit_dice_spent)

    # Recover HP from spent dice
    recovered = sum(rolls[:actual_spent]) + actual_spent  # + con mod assumed 0 for purity

    new_hp = min(max_hp, current_hp + recovered)
    new_hit_dice_spent = hit_dice_spent + actual_spent

    return (new_hp, new_hit_dice_spent)


def process_long_rest(
    current_hp: int,
    max_hp: int,
    current_hit_dice: int,
    max_hit_dice: int,
    spell_slots: dict[int, int],
) -> tuple[int, dict[int, int]]:
    """Process a long rest.

    Recover all HP, all spell slots, and half maximum hit dice (rounded up).

    Returns (new_hp, new_spell_slots).
    """
    new_hp = max_hp
    recovered_hit_dice = (max_hit_dice + 1) // 2  # Round up
    new_hit_dice = min(max_hit_dice, current_hit_dice + recovered_hit_dice)

    # All spell slots restored
    new_spell_slots = {level: max_slots for level, max_slots in spell_slots.items()}

    return (new_hp, new_spell_slots)