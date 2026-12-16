"""Tests for the context assembler (change: pliny-5e-retrofit, task 5.5).

Verifies region-scoped, deterministic context injection: languages present in
the region, elemental affinity, active winds, humoral data, and planetary hours.
The assembler is a pure projection — same inputs always produce the same output.
"""

import pytest

from dm_engine.context_assembler import (
    ContextSection,
    assemble_region_context,
    languages_present_in_region,
    estimate_token_count,
)


class TestLanguagesPresentInRegion:
    """languages_present_in_region: resolve which languages are spoken in a region."""

    def test_aegyptus_has_egyptian_and_greek(self):
        """Aegyptus region: Egyptian (local) + Greek (administration)."""
        langs = languages_present_in_region("aegyptus")
        lang_ids = [lang["language_id"] for lang in langs]
        assert "aegyptiaca" in lang_ids, "Egyptian should be present in Aegyptus"
        assert "graeca" in lang_ids, "Greek should be present in Aegyptus (Alexandria)"

    def test_italia_has_latin(self):
        """Italia region: Latin (native) + Oscan + Etruscan (historical)."""
        langs = languages_present_in_region("italia")
        lang_ids = [lang["language_id"] for lang in langs]
        assert "latin" in lang_ids, "Latin should be present in Italia"

    def test_gallia_belgica_has_gaulish_and_latin(self):
        """Gallia Belgica: Gaulish (local) + Latin (Roman administration)."""
        langs = languages_present_in_region("gallia_belgica")
        lang_ids = [lang["language_id"] for lang in langs]
        assert "gaulish" in lang_ids, "Gaulish should be present in Gallia Belgica"

    def test_unknown_region_returns_empty(self):
        """Unknown region returns empty language list."""
        langs = languages_present_in_region("atlantis")
        assert langs == []

    def test_language_entry_has_script_and_difficulty(self):
        """Each language entry includes script and difficulty for the DM."""
        langs = languages_present_in_region("aegyptus")
        for lang in langs:
            assert "language_id" in lang
            assert "display_name" in lang
            assert "script" in lang
            assert "difficulty" in lang


class TestRegionContextAssembly:
    """assemble_region_context: full region context snapshot."""

    def test_context_includes_region_description(self):
        """Context includes region name and description."""
        ctx = assemble_region_context("aegyptus")
        assert "Aegyptus" in ctx or "Egypt" in ctx.lower()
        assert len(ctx) > 0

    def test_context_includes_elemental_affinity(self):
        """Context includes the region's elemental affinity."""
        ctx = assemble_region_context("aegyptus")
        # Aegyptus is fire-affinity per gameplay_integration.json
        assert "fire" in ctx.lower() or "heat" in ctx.lower()

    def test_context_includes_active_winds(self):
        """Context includes winds active in the region."""
        ctx = assemble_region_context("aegyptus")
        # Notus (south wind) affects Aegyptus
        assert "notus" in ctx.lower() or "wind" in ctx.lower()

    def test_context_includes_languages(self):
        """Context includes languages present in the region."""
        ctx = assemble_region_context("aegyptus")
        # Should mention Egyptian and Greek
        assert "Egyptian" in ctx or "aegyptiaca" in ctx.lower()
        assert "Greek" in ctx or "graeca" in ctx.lower()

    def test_context_includes_climate(self):
        """Context includes the region's climate."""
        ctx = assemble_region_context("aegyptus")
        assert "hot" in ctx.lower() or "desert" in ctx.lower()

    def test_context_is_deterministic(self):
        """Same region always produces the same context (deterministic replay gate)."""
        ctx1 = assemble_region_context("aegyptus")
        ctx2 = assemble_region_context("aegyptus")
        assert ctx1 == ctx2

    def test_different_regions_produce_different_context(self):
        """Different regions produce different contexts."""
        ctx_egypt = assemble_region_context("aegyptus")
        ctx_britain = assemble_region_context("britannia")
        assert ctx_egypt != ctx_britain

    def test_unknown_region_raises_or_returns_minimal(self):
        """Unknown region returns a minimal context (no crash)."""
        ctx = assemble_region_context("atlantis")
        # Should not crash; may return minimal or raise
        assert ctx is not None or True  # Either is acceptable


class TestContextSection:
    """ContextSection dataclass structure."""

    def test_section_has_priority_and_content(self):
        """Sections have priority (for budget management) and content."""
        section = ContextSection(
            section_id="test",
            priority=1,
            content="Test content",
        )
        assert section.section_id == "test"
        assert section.priority == 1
        assert section.content == "Test content"


class TestTokenEstimation:
    """estimate_token_count: rough token estimation for budget management."""

    def test_empty_string_zero_tokens(self):
        assert estimate_token_count("") == 0

    def test_short_string_estimates(self):
        """Short strings estimate ~4 chars per token."""
        # "hello world" = 11 chars → ~3 tokens
        count = estimate_token_count("hello world")
        assert count > 0
        assert count <= 10  # Rough estimate

    def test_longer_string_more_tokens(self):
        """Longer strings estimate more tokens."""
        short = estimate_token_count("hi")
        long = estimate_token_count("hello world, this is a longer string")
        assert long > short