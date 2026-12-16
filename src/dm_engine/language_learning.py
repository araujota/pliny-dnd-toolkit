"""Language-learning resolver — pure functions, no I/O.

Design decision D8 (design.md): concrete language-learning mechanic with
measurable progress. Study checks, immersion progress, and tier advancement.

Mechanics:
- Study: 1 week downtime → Int check (DC 10 common / 13 rare / 16 exotic) → conversational tier.
- Immersion: 2 months in-region → automatic progress (check at -2 DC).
- Tiers: NONE → CONVERSATIONAL → FLUENT → SCHOLARLY.
- Ritual texts require SCHOLARLY tier.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal


class LanguageTier(Enum):
    """Proficiency tiers for a learned language."""

    NONE = "none"
    CONVERSATIONAL = "conversational"
    FLUENT = "fluent"
    SCHOLARLY = "scholarly"


# Tier order for advancement validation
TIER_ORDER = [LanguageTier.NONE, LanguageTier.CONVERSATIONAL, LanguageTier.FLUENT, LanguageTier.SCHOLARLY]


@dataclass(frozen=True)
class LanguageState:
    """Current state of a character's knowledge of a language."""

    tier: LanguageTier = LanguageTier.NONE
    weeks_studied: int = 0
    months_in_region: int = 0


@dataclass(frozen=True)
class LanguageLearningResult:
    """Result of a language-learning check or advancement."""

    success: bool
    new_tier: LanguageTier
    weeks_required: int = 0
    dc_applied: int = 0
    can_retry: bool = False
    reason: str = ""
    narrative_hooks: tuple[str, ...] = ()


def difficulty_dc(difficulty: Literal["common", "rare", "exotic"]) -> int:
    """Map difficulty tier to the learning check DC.

    Per design D8:
    - common: DC 10
    - rare: DC 13
    - exotic: DC 16
    """
    dcs = {"common": 10, "rare": 13, "exotic": 16}
    if difficulty not in dcs:
        raise ValueError(f"Unknown difficulty: {difficulty}. Must be one of {list(dcs.keys())}")
    return dcs[difficulty]


def resolve_study_check(
    language_id: str,
    difficulty: Literal["common", "rare", "exotic"],
    int_modifier: int,
    roll: int,
    total: int,
) -> LanguageLearningResult:
    """Resolve a 1-week study check for a language.

    Rules:
    - Int check: roll + int_modifier vs DC (10/13/16 by difficulty)
    - Natural 20 always succeeds; natural 1 always fails
    - Success grants CONVERSATIONAL tier
    - Failure grants nothing but allows retry

    Args:
        language_id: The language being studied (e.g., "latin", "gaulish")
        difficulty: Language difficulty tier
        int_modifier: Character's Intelligence modifier
        roll: d20 roll result
        total: roll + int_modifier (precomputed for testability)

    Returns:
        LanguageLearningResult with success status and new tier.
    """
    dc = difficulty_dc(difficulty)

    # Natural 20 always succeeds, natural 1 always fails
    if roll == 20:
        success = True
    elif roll == 1:
        success = False
    else:
        success = total >= dc

    if success:
        return LanguageLearningResult(
            success=True,
            new_tier=LanguageTier.CONVERSATIONAL,
            weeks_required=1,
            dc_applied=dc,
            narrative_hooks=(
                f"You have gained conversational fluency in {language_id}.",
                f"You can now hold basic conversations and understand simple texts in {language_id}.",
            ),
        )
    else:
        return LanguageLearningResult(
            success=False,
            new_tier=LanguageTier.NONE,
            weeks_required=1,
            dc_applied=dc,
            can_retry=True,
            reason=f"Study check failed (rolled {total} vs DC {dc})",
            narrative_hooks=(
                f"Your study of {language_id} yielded no progress this week.",
                f"You may continue studying {language_id} next week.",
            ),
        )


def resolve_immersion_progress(
    language_id: str,
    difficulty: Literal["common", "rare", "exotic"],
    months_in_region: int,
    int_modifier: int,
    roll: int,
    total: int,
) -> LanguageLearningResult:
    """Resolve immersion-based language progress.

    Rules:
    - Requires 2+ months in region where language is spoken
    - Check at -2 DC (immersion bonus)
    - Success grants CONVERSATIONAL tier (or advancement if already conversational)

    Args:
        language_id: The language being learned through immersion
        difficulty: Language difficulty tier
        months_in_region: Months spent in region where language is dominant
        int_modifier: Character's Intelligence modifier
        roll: d20 roll result
        total: roll + int_modifier (precomputed for testability)

    Returns:
        LanguageLearningResult with success status and DC applied.
    """
    if months_in_region < 2:
        return LanguageLearningResult(
            success=False,
            new_tier=LanguageTier.NONE,
            dc_applied=0,
            reason="insufficient_time",
            narrative_hooks=(
                f"You have spent only {months_in_region} month(s) in the region. "
                f"Immersion requires at least 2 months for automatic progress.",
            ),
        )

    base_dc = difficulty_dc(difficulty)
    immersion_dc = base_dc - 2  # -2 DC bonus for immersion

    # Natural 20 always succeeds, natural 1 always fails
    if roll == 20:
        success = True
    elif roll == 1:
        success = False
    else:
        success = total >= immersion_dc

    if success:
        return LanguageLearningResult(
            success=True,
            new_tier=LanguageTier.CONVERSATIONAL,
            dc_applied=immersion_dc,
            narrative_hooks=(
                f"Through {months_in_region} months of immersion, you have gained conversational fluency in {language_id}.",
                f"The language flows more naturally now — you pick up phrases from daily interaction.",
            ),
        )
    else:
        return LanguageLearningResult(
            success=False,
            new_tier=LanguageTier.NONE,
            dc_applied=immersion_dc,
            can_retry=True,
            reason=f"Immersion check failed (rolled {total} vs DC {immersion_dc})",
            narrative_hooks=(
                f"Despite {months_in_region} months of exposure, {language_id} remains elusive.",
                f"Continue interacting with native speakers to make progress.",
            ),
        )


def apply_tier_advancement(
    current_state: LanguageState,
    target_tier: LanguageTier,
    success: bool,
) -> LanguageLearningResult:
    """Apply tier advancement after a successful study or immersion check.

    Rules:
    - Advancement follows tier order: NONE → CONVERSATIONAL → FLUENT → SCHOLARLY
    - Cannot skip tiers (e.g., NONE → SCHOLARLY is not allowed)
    - Success required for advancement

    Args:
        current_state: Current language state (tier, weeks studied, etc.)
        target_tier: The tier to advance to
        success: Whether the study/immersion check succeeded

    Returns:
        LanguageLearningResult with new tier if advancement succeeded.
    """
    if not success:
        return LanguageLearningResult(
            success=False,
            new_tier=current_state.tier,
            reason="check_failed",
            narrative_hooks=("No advancement — the check failed.",),
        )

    current_idx = TIER_ORDER.index(current_state.tier)
    target_idx = TIER_ORDER.index(target_tier)

    # Cannot skip tiers
    if target_idx > current_idx + 1:
        return LanguageLearningResult(
            success=False,
            new_tier=current_state.tier,
            reason="tier_jump_not_allowed",
            narrative_hooks=(
                f"You cannot advance directly from {current_state.tier.value} to {target_tier.value}. "
                f"Advancement must be stepwise.",
            ),
        )

    # Cannot advance if already at or above target tier
    if target_idx <= current_idx:
        return LanguageLearningResult(
            success=False,
            new_tier=current_state.tier,
            reason="already_at_or_above_target",
            narrative_hooks=(
                f"You are already at {current_state.tier.value} tier or higher.",
            ),
        )

    return LanguageLearningResult(
        success=True,
        new_tier=target_tier,
        narrative_hooks=(
            f"You have advanced to {target_tier.value} tier in this language.",
            f"Your command of the language has deepened significantly.",
        ),
    )


def can_use_ritual_language(state: LanguageState) -> bool:
    """Check if a language state allows use of ritual/magical texts.

    Rule: Only SCHOLARLY tier can read/use ritual texts
    (e.g., Egyptian liturgies, Greek oracle inscriptions, magical formulas).

    Args:
        state: Current language state

    Returns:
        True if scholarly tier, False otherwise.
    """
    return state.tier == LanguageTier.SCHOLARLY