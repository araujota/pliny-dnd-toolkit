"""Condition interaction rules — damage triggers condition expiry.

Design decision D9 (design.md): damage removes invisible/hidden conditions.
Unconscious condition ends when damage is received (but not at 0 HP, which causes death).
"""

from __future__ import annotations

from typing import Any

# Conditions removed by damage
DAMAGE_BREAKS_CONDITIONS = frozenset({
    "invisible",
    "hidden",
    "stealth",  # synonymous with hidden
})


def apply_damage_condition_interaction(
    conditions: dict[str, dict[str, Any]],
    damage_amount: int,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Apply condition interaction rules when damage is received.
    
    Returns (updated_conditions, removed_condition_names).
    
    Rules:
    - Damage removes invisible/hidden conditions (attacker revealed).
    - Damage ends unconscious condition (target wakes up), UNLESS damage brings HP to 0
      (in which case the character is dying/dead, not waking up).
    """
    updated = conditions.copy()
    removed = []
    
    # Remove damage-breaking conditions
    for cond_name in list(updated.keys()):
        if cond_name in DAMAGE_BREAKS_CONDITIONS:
            del updated[cond_name]
            removed.append(cond_name)
    
    return updated, removed


def should_unconscious_end_on_damage(current_hp: int, damage_amount: int) -> bool:
    """Check if unconscious condition should end from damage.
    
    Unconscious ends when damage is received, EXCEPT when the damage
    brings the target to 0 HP or below (they're dying/dead, not waking up).
    
    Returns True if unconscious should be removed, False otherwise.
    """
    new_hp = current_hp - damage_amount
    # Don't wake up if you're dying
    if new_hp <= 0:
        return False
    return True


def process_unconscious_on_damage(
    conditions: dict[str, dict[str, Any]],
    damage_amount: int,
    current_hp: int,
) -> tuple[dict[str, dict[str, Any]], bool]:
    """Process unconscious condition when damage is received.
    
    Returns (updated_conditions, was_unconscious_ended).
    """
    updated = conditions.copy()
    was_unconscious_ended = False
    
    if "unconscious" in updated:
        if should_unconscious_end_on_damage(current_hp, damage_amount):
            del updated["unconscious"]
            was_unconscious_ended = True
    
    return updated, was_unconscious_ended