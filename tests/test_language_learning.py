"""Tests for the language-learning resolver (change: pliny-5e-retrofit, task 5.2).

Verifies study checks, immersion progress, and tier advancement per design D8.
Pure functions over dataclass inputs; deterministic (no I/O in the resolver).
"""

import pytest

from dm_engine.language_learning import (
    LanguageLearningResult,
    LanguageState,
    LanguageTier,
    resolve_study_check,
    resolve_immersion_progress,
    apply_tier_advancement,
    can_use_ritual_language,
    difficulty_dc,
)
from dm_engine.rng import RNGService


@pytest.fixture
def rng():
    """Seeded RNG service for deterministic tests."""
    return RNGService(master_seed=42)


class TestDifficultyDC:
    """difficulty_dc must map difficulty tiers to DCs per design D8."""

    def test_common_dc_is_10(self):
        assert difficulty_dc("common") == 10

    def test_rare_dc_is_13(self):
        assert difficulty_dc("rare") == 13

    def test_exotic_dc_is_16(self):
        assert difficulty_dc("exotic") == 16

    def test_unknown_difficulty_raises(self):
        with pytest.raises(ValueError):
            difficulty_dc("legendary")


class TestStudyCheck:
    """resolve_study_check: 1 week study → Int check → success grants conversational."""

    def test_successful_study_grants_conversational(self):
        """Int check success grants conversational tier."""
        state = LanguageState(tier=LanguageTier.NONE, weeks_studied=0)
        result = resolve_study_check(
            language_id="latin",
            difficulty="common",
            int_modifier=2,  # Int modifier +2
            roll=12,  # d20 roll
            total=14,  # 12 + 2 = 14, DC 10, success
        )
        assert result.success is True
        assert result.new_tier == LanguageTier.CONVERSATIONAL
        assert result.weeks_required == 1

    def test_failed_study_grants_nothing(self):
        """Int check failure grants nothing, allows retry."""
        state = LanguageState(tier=LanguageTier.NONE, weeks_studied=0)
        result = resolve_study_check(
            language_id="latin",
            difficulty="common",
            int_modifier=2,
            roll=5,  # d20 roll
            total=7,  # 5 + 2 = 7, DC 10, failure
        )
        assert result.success is False
        assert result.new_tier == LanguageTier.NONE  # No progress
        assert result.can_retry is True

    def test_exotic_language_higher_dc(self):
        """Exotic languages (DC 16) are harder to learn."""
        result = resolve_study_check(
            language_id="sanskritum",
            difficulty="exotic",
            int_modifier=2,
            roll=13,
            total=15,  # 13 + 2 = 15, DC 16, failure
        )
        assert result.success is False

    def test_natural_20_always_succeeds(self):
        """Natural 20 on the study check always succeeds."""
        result = resolve_study_check(
            language_id="sanskritum",
            difficulty="exotic",
            int_modifier=0,
            roll=20,
            total=20,  # Natural 20, success regardless of DC
        )
        assert result.success is True
        assert result.new_tier == LanguageTier.CONVERSATIONAL

    def test_natural_1_always_fails(self):
        """Natural 1 on the study check always fails."""
        result = resolve_study_check(
            language_id="latin",
            difficulty="common",
            int_modifier=10,
            roll=1,
            total=11,  # Would pass DC 10, but natural 1 fails
        )
        assert result.success is False


class TestImmersionProgress:
    """resolve_immersion_progress: 2 months in-region → check at -2 DC."""

    def test_two_months_grants_progress(self):
        """After 2 months immersion, automatic progress with -2 DC."""
        result = resolve_immersion_progress(
            language_id="gaulish",
            difficulty="rare",
            months_in_region=2,
            int_modifier=2,
            roll=13,
            total=15,  # 13 + 2 = 15, DC 13-2=11, success
        )
        assert result.success is True
        assert result.dc_applied == 11  # 13 - 2 = 11

    def test_one_month_insufficient(self):
        """One month in region is not enough for immersion progress."""
        result = resolve_immersion_progress(
            language_id="gaulish",
            difficulty="rare",
            months_in_region=1,
            int_modifier=2,
            roll=15,
            total=17,
        )
        assert result.success is False
        assert result.reason == "insufficient_time"

    def test_immersion_bonus_applies(self):
        """Immersion grants -2 DC bonus when threshold met."""
        result = resolve_immersion_progress(
            language_id="latin",
            difficulty="common",
            months_in_region=3,
            int_modifier=0,
            roll=10,
            total=10,  # 10, DC 10-2=8, success
        )
        assert result.success is True
        assert result.dc_applied == 8


class TestTierAdvancement:
    """apply_tier_advancement: conversational → fluent → scholarly."""

    def test_conversational_to_fluent(self):
        """Advancement from conversational to fluent requires study/immersion success."""
        state = LanguageState(tier=LanguageTier.CONVERSATIONAL, weeks_studied=4)
        result = apply_tier_advancement(
            current_state=state,
            target_tier=LanguageTier.FLUENT,
            success=True,
        )
        assert result.success is True
        assert result.new_tier == LanguageTier.FLUENT

    def test_fluent_to_scholarly(self):
        """Advancement from fluent to scholarly requires study/immersion success."""
        state = LanguageState(tier=LanguageTier.FLUENT, weeks_studied=8)
        result = apply_tier_advancement(
            current_state=state,
            target_tier=LanguageTier.SCHOLARLY,
            success=True,
        )
        assert result.success is True
        assert result.new_tier == LanguageTier.SCHOLARLY

    def test_no_advancement_without_success(self):
        """No advancement if study/immersion check failed."""
        state = LanguageState(tier=LanguageTier.CONVERSATIONAL, weeks_studied=4)
        result = apply_tier_advancement(
            current_state=state,
            target_tier=LanguageTier.FLUENT,
            success=False,
        )
        assert result.success is False
        assert result.new_tier == LanguageTier.CONVERSATIONAL  # Unchanged

    def test_cannot_skip_tiers(self):
        """Cannot jump from NONE directly to SCHOLARLY."""
        state = LanguageState(tier=LanguageTier.NONE, weeks_studied=0)
        result = apply_tier_advancement(
            current_state=state,
            target_tier=LanguageTier.SCHOLARLY,
            success=True,
        )
        assert result.success is False
        assert result.reason == "tier_jump_not_allowed"


class TestRitualLanguageGating:
    """can_use_ritual_language: scholarly tier required for ritual/magical texts."""

    def test_scholarly_can_use_ritual_language(self):
        """Scholarly tier can read/use ritual texts."""
        state = LanguageState(tier=LanguageTier.SCHOLARLY, weeks_studied=12)
        assert can_use_ritual_language(state) is True

    def test_fluent_cannot_use_ritual_language(self):
        """Fluent tier cannot read/use ritual texts (requires scholarly)."""
        state = LanguageState(tier=LanguageTier.FLUENT, weeks_studied=8)
        assert can_use_ritual_language(state) is False

    def test_conversational_cannot_use_ritual_language(self):
        """Conversational tier cannot read/use ritual texts."""
        state = LanguageState(tier=LanguageTier.CONVERSATIONAL, weeks_studied=4)
        assert can_use_ritual_language(state) is False


class TestResultDataclass:
    """LanguageLearningResult must be a proper dataclass with narrative hooks."""

    def test_result_has_narrative_hook(self):
        """Result includes narrative hook for the DM."""
        result = resolve_study_check(
            language_id="latin",
            difficulty="common",
            int_modifier=2,
            roll=12,
            total=14,
        )
        assert isinstance(result, LanguageLearningResult)
        assert len(result.narrative_hooks) > 0

    def test_result_tracks_weeks(self):
        """Result tracks weeks studied for progress tracking."""
        result = resolve_study_check(
            language_id="gaulish",
            difficulty="rare",
            int_modifier=0,
            roll=15,
            total=15,
        )
        assert result.weeks_required == 1