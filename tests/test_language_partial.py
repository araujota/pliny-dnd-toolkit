"""Tests for partial-knowledge and code-switching helpers (change: pliny-5e-retrofit, task 5.3).

Verifies that characters can glean clues from unknown languages and that
register enforcement applies penalties for conversational-tier speakers.
"""

import pytest

from dm_engine.language_partial import (
    PartialKnowledgeResult,
    LanguageRegister,
    resolve_partial_knowledge,
    get_register_penalty,
    select_conversation_language,
)


class TestPartialKnowledge:
    """resolve_partial_knowledge: Int + skill check → clues, not full comprehension."""

    def test_successful_partial_knowledge_grants_clues(self):
        """Success grants narrative clues (names, numbers, key concepts)."""
        result = resolve_partial_knowledge(
            language_id="egyptian",
            difficulty="exotic",
            int_modifier=2,
            skill_bonus=1,  # e.g., History or Nature
            roll=14,
            total=17,  # 14 + 2 + 1 = 17, DC 16, success
        )
        assert result.success is True
        assert len(result.clues) > 0
        assert result.full_comprehension is False  # Never full comprehension

    def test_failed_partial_knowledge_grants_nothing(self):
        """Failure grants no clues."""
        result = resolve_partial_knowledge(
            language_id="parthian",
            difficulty="exotic",
            int_modifier=0,
            skill_bonus=0,
            roll=5,
            total=5,  # DC 16, failure
        )
        assert result.success is False
        assert len(result.clues) == 0

    def test_clues_are_narrative_not_mechanical(self):
        """Clues are narrative hints, not mechanical game effects."""
        result = resolve_partial_knowledge(
            language_id="gaulish",
            difficulty="rare",
            int_modifier=3,
            skill_bonus=2,
            roll=12,
            total=17,  # DC 13, success
        )
        assert result.success is True
        # Clues should be strings describing what was gleaned
        for clue in result.clues:
            assert isinstance(clue, str)
            assert len(clue) > 0

    def test_natural_20_grants_extra_clues(self):
        """Natural 20 grants additional clues beyond normal success."""
        result = resolve_partial_knowledge(
            language_id="sanskritum",
            difficulty="exotic",
            int_modifier=0,
            skill_bonus=0,
            roll=20,
            total=20,
        )
        assert result.success is True
        assert len(result.clues) >= 2  # Extra clues on natural 20

    def test_common_language_easier_than_exotic(self):
        """Common languages (DC 10) are easier to partially understand than exotic (DC 16)."""
        # Same roll, different difficulty
        common_result = resolve_partial_knowledge(
            language_id="latin",
            difficulty="common",
            int_modifier=0,
            skill_bonus=0,
            roll=11,
            total=11,  # DC 10, success
        )
        exotic_result = resolve_partial_knowledge(
            language_id="sanskritum",
            difficulty="exotic",
            int_modifier=0,
            skill_bonus=0,
            roll=11,
            total=11,  # DC 16, failure
        )
        assert common_result.success is True
        assert exotic_result.success is False


class TestRegisterEnforcement:
    """get_register_penalty: conversational tier applies -2 on formal checks."""

    def test_conversational_tier_penalty(self):
        """Conversational tier applies -2 penalty on formal checks."""
        penalty = get_register_penalty(LanguageRegister.FORMAL, "conversational")
        assert penalty == -2

    def test_fluent_tier_no_penalty_formal(self):
        """Fluent tier has no penalty on formal checks."""
        penalty = get_register_penalty(LanguageRegister.FORMAL, "fluent")
        assert penalty == 0

    def test_scholarly_tier_no_penalty_any(self):
        """Scholarly tier has no penalty on any register."""
        for register in [LanguageRegister.FORMAL, LanguageRegister.CASUAL, LanguageRegister.RITUAL]:
            penalty = get_register_penalty(register, "scholarly")
            assert penalty == 0

    def test_casual_register_no_penalty_conversational(self):
        """Casual register has no penalty even at conversational tier."""
        penalty = get_register_penalty(LanguageRegister.CASUAL, "conversational")
        assert penalty == 0

    def test_ritual_register_requires_scholarly(self):
        """Ritual register applies -5 penalty unless scholarly tier."""
        penalty_conversational = get_register_penalty(LanguageRegister.RITUAL, "conversational")
        penalty_fluent = get_register_penalty(LanguageRegister.RITUAL, "fluent")
        penalty_scholarly = get_register_penalty(LanguageRegister.RITUAL, "scholarly")
        assert penalty_conversational == -5
        assert penalty_fluent == -3
        assert penalty_scholarly == 0


class TestConversationLanguageSelection:
    """select_conversation_language: character declares which language to speak."""

    def test_selects_highest_fluency_shared_language(self):
        """Automatically selects highest-fluency language shared with NPC."""
        character_languages = {
            "latin": "fluent",
            "greek": "conversational",
            "gaulish": "none",
        }
        npc_languages = ["greek", "egyptian"]

        selected = select_conversation_language(character_languages, npc_languages)
        assert selected == "greek"  # Only shared language with fluency > none

    def test_no_shared_language_returns_none(self):
        """If no shared language, returns None (character can't communicate)."""
        character_languages = {
            "latin": "fluent",
            "gaulish": "conversational",
        }
        npc_languages = ["egyptian", "parthian"]

        selected = select_conversation_language(character_languages, npc_languages)
        assert selected is None

    def test_none_fluency_not_selected(self):
        """Languages with 'none' fluency are not selected even if shared."""
        character_languages = {
            "latin": "fluent",
            "greek": "none",  # Shared but not learned
        }
        npc_languages = ["greek", "latin"]

        selected = select_conversation_language(character_languages, npc_languages)
        assert selected == "latin"  # Only latin has fluency > none

    def test_prefers_fluent_over_conversational(self):
        """Prefers fluent over conversational when both shared."""
        character_languages = {
            "latin": "conversational",
            "greek": "fluent",
        }
        npc_languages = ["latin", "greek"]

        selected = select_conversation_language(character_languages, npc_languages)
        assert selected == "greek"  # Fluent preferred over conversational