"""Partial-knowledge and code-switching helpers — pure functions, no I/O.

Design decision D8 (design.md): partial knowledge (understood words, broken
speech) and code-switching between known languages.

Mechanics:
- Partial knowledge: Int + skill check (DC per difficulty) → narrative clues
  (names, numbers, key concepts) but NOT full comprehension.
- Register enforcement: conversational tier applies -2 on formal checks;
  ritual register requires scholarly tier.
- Code-switching: character declares which language they speak; engine
  selects highest-fluency shared language automatically.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Literal


class LanguageRegister(Enum):
    """Register types for language use."""

    FORMAL = "formal"  # Oratory, legal proceedings, official documents
    CASUAL = "casual"  # Everyday conversation, market bargaining
    RITUAL = "ritual"  # Religious/magical texts, liturgies, oracle inscriptions


@dataclass(frozen=True)
class PartialKnowledgeResult:
    """Result of a partial-knowledge check on an unknown language."""

    success: bool
    clues: tuple[str, ...] = ()
    full_comprehension: bool = False  # Always False — partial knowledge never grants full comprehension
    narrative_hooks: tuple[str, ...] = ()


def resolve_partial_knowledge(
    language_id: str,
    difficulty: Literal["common", "rare", "exotic"],
    int_modifier: int,
    skill_bonus: int,
    roll: int,
    total: int,
) -> PartialKnowledgeResult:
    """Resolve a partial-knowledge check on an unknown language.

    Rules:
    - Int + skill check vs DC (10 common / 13 rare / 16 exotic)
    - Natural 20 grants extra clues; natural 1 always fails
    - Success grants narrative clues (names, numbers, key concepts)
    - NEVER grants full comprehension — only partial understanding

    Args:
        language_id: The language being encountered
        difficulty: Language difficulty tier
        int_modifier: Character's Intelligence modifier
        skill_bonus: Bonus from relevant skill (e.g., History, Nature, Religion)
        roll: d20 roll result
        total: roll + int_modifier + skill_bonus (precomputed for testability)

    Returns:
        PartialKnowledgeResult with clues if successful.
    """
    dcs = {"common": 10, "rare": 13, "exotic": 16}
    if difficulty not in dcs:
        raise ValueError(f"Unknown difficulty: {difficulty}. Must be one of {list(dcs.keys())}")

    dc = dcs[difficulty]

    # Natural 20 always succeeds with extra clues, natural 1 always fails
    if roll == 20:
        success = True
        extra_clues = True
    elif roll == 1:
        success = False
        extra_clues = False
    else:
        success = total >= dc
        extra_clues = False

    if success:
        # Generate narrative clues based on language type
        clues = _generate_clues(language_id, extra_clues)
        return PartialKnowledgeResult(
            success=True,
            clues=clues,
            full_comprehension=False,
            narrative_hooks=(
                f"You glean fragments of {language_id} — enough to understand key concepts.",
                "The language remains mostly alien, but you catch meaningful words.",
            ),
        )
    else:
        return PartialKnowledgeResult(
            success=False,
            clues=(),
            full_comprehension=False,
            narrative_hooks=(
                f"The {language_id} language is completely alien to you. You understand nothing.",
            ),
        )


def _generate_clues(language_id: str, extra_clues: bool = False) -> tuple[str, ...]:
    """Generate narrative clues for partial knowledge of a language.

    Clues are strings describing what the character gleaned: names, numbers,
    key concepts. Never mechanical game effects.
    """
    base_clues = {
        "latin": ("You catch military terms — 'miles' (soldier), 'bellum' (war).",),
        "greek": ("You recognize philosophical terms — 'logos' (reason), 'philosophia' (love of wisdom).",),
        "gaulish": ("You catch Celtic terms — 'rix' (king), 'devos' (god).",),
        "germanic": ("You catch Germanic terms — 'kingaz' (king), 'hardja' (army).",),
        "britannic": ("You catch P-Celtic terms — 'rix' (king), 'brigantia' (high ones).",),
        "aegyptiaca": ("You catch Egyptian terms — 'pharaoh' (great house), 'nfr' (good/beautiful).",),
        "aramaica": ("You catch Aramaic terms — 'malka' (king), 'shalom' (peace).",),
        "parthica": ("You catch Parthian terms — 'xwarrah' (divine glory), 'shahr' (city).",),
        "sanskritum": ("You catch Sanskrit terms — 'dharma' (cosmic order), 'karma' (action).",),
        "osca": ("You catch Oscan terms — 'pende' (five), 'meddiss' (middle).",),
        "etrusca": ("You catch Etruscan terms — 'cei' (I am), 'χθρε' (ground/land).",),
        "punic": ("You catch Punic terms — 'mlk' (king), 'bdʿšmn' (Eshmunbaal).",),
    }

    extra_clues_map = {
        "latin": ("You also catch 'aquila' (eagle, standard) and 'castra' (camp).",),
        "greek": ("You also catch 'theos' (god) and 'polis' (city).",),
        "gaulish": ("You also catch 'artos' (bear) and 'uinos' (wine).",),
        "germanic": ("You also catch 'thurs' (giant) and 'wiljulis' (will).",),
        "britannic": ("You also catch 'morio' (sea) and 'artorio' (bear king).",),
        "aegyptiaca": ("You also catch 'Amun' (hidden one, god) and 'Isis' (throne, goddess).",),
        "aramaica": ("You also catch 'meryk' (king) and 'rab' (great).",),
        "parthica": ("You also catch 'asp' (horse) and 'vahrám' (the Bahram, war god).",),
        "sanskritum": ("You also catch 'yoga' (union) and 'moksha' (liberation).",),
        "osca": ("You also catch 'liber' (free) and 'pertika' (people).",),
        "etrusca": ("You also catch 'cthul' (holy) and 'mastarna' (mighty).",),
        "punic": ("You also catch 'reshet' (fisher, goddess) and 'tanit' (queen, goddess).",),
    }

    clues = base_clues.get(language_id, (f"You catch unfamiliar words in {language_id}.",))
    if extra_clues:
        extra = extra_clues_map.get(language_id, ())
        clues = clues + extra

    return clues


def get_register_penalty(register: LanguageRegister, tier: str) -> int:
    """Get the penalty for using a language at a certain tier in a certain register.

    Rules:
    - Formal register: conversational -2, fluent 0, scholarly 0
    - Casual register: no penalty at any tier
    - Ritual register: conversational -5, fluent -3, scholarly 0

    Args:
        register: The register being used (FORMAL, CASUAL, RITUAL)
        tier: The character's fluency tier ("none", "conversational", "fluent", "scholarly")

    Returns:
        Penalty to apply (negative number, or 0 for no penalty).
    """
    if register == LanguageRegister.CASUAL:
        return 0  # No penalty for casual conversation at any tier

    penalties = {
        LanguageRegister.FORMAL: {
            "none": -5,
            "conversational": -2,
            "fluent": 0,
            "scholarly": 0,
        },
        LanguageRegister.RITUAL: {
            "none": -8,
            "conversational": -5,
            "fluent": -3,
            "scholarly": 0,
        },
    }

    return penalties.get(register, {}).get(tier, 0)


def select_conversation_language(
    character_languages: dict[str, str],
    npc_languages: list[str],
) -> str | None:
    """Select the best language for conversation between character and NPC.

    Rules:
    - Selects highest-fluency language shared between character and NPC
    - Prefers fluent over conversational
    - Returns None if no shared language with fluency > none

    Args:
        character_languages: Dict mapping language_id to fluency tier
        npc_languages: List of language IDs the NPC knows

    Returns:
        The selected language ID, or None if no shared language.
    """
    # Find shared languages with fluency > none
    shared = {
        lang: tier
        for lang, tier in character_languages.items()
        if lang in npc_languages and tier != "none"
    }

    if not shared:
        return None

    # Prefer fluent over conversational
    tier_order = {"scholarly": 3, "fluent": 2, "conversational": 1}
    best_lang = max(shared.keys(), key=lambda lang: tier_order.get(shared[lang], 0))

    return best_lang