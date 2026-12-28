"""Context assembler — region-scoped, deterministic world-lore projection.

Design decision D4 (design.md): the context assembler is a deterministic
projection, region-scoped, filtered. Same inputs always produce the same output.

ALL data is loaded from data/world/ and data/rules/ files at runtime — no
hardcoded region IDs. Sections injected per turn (per gameplay-context-injection
spec):
- Region description, climate, terrain, elemental affinity (from regions.json
  + gameplay_integration.json)
- Active winds and their effects (from gameplay_integration.json wind data)
- Languages present in the region (from languages.json)
- Humoral data (if character state provided)
- Planetary hours (if game time provided)

Budget management: sections carry priorities; truncation drops lowest priority first.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from dm_engine.planetary_hour import GameTime


# --- Data loading (cached, from actual data files) ---

_WORLD_DIR = Path(__file__).parent.parent.parent / "data" / "world"
_RULES_DIR = Path(__file__).parent.parent.parent / "data" / "rules"


@lru_cache(maxsize=1)
def _load_gameplay_integration() -> dict[str, Any]:
    """Load gameplay_integration.json (cached)."""
    path = _WORLD_DIR / "gameplay_integration.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_regions() -> dict[str, Any]:
    """Load regions.json (cached)."""
    path = _WORLD_DIR / "regions.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("regions", {})


@lru_cache(maxsize=1)
def _load_languages() -> dict[str, Any]:
    """Load languages.json (cached)."""
    path = _RULES_DIR / "languages.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("languages", {})


@lru_cache(maxsize=1)
def _build_elemental_affinities() -> dict[str, str]:
    """Use the same affinity table as the mechanical resolver."""
    from dm_engine.elemental_affinity import get_region_affinity
    return {region_id: get_region_affinity(region_id) for region_id in _load_regions()}


@lru_cache(maxsize=1)
def _build_region_winds() -> dict[str, list[dict[str, Any]]]:
    """Build region -> active winds mapping from gameplay_integration.json.

    Parses wind_effects_on_travel and returns region_id -> list of wind dicts.
    """
    gi = _load_gameplay_integration()
    winds_system = gi.get("gameplay_systems", {}).get("wind_weather_system", {})
    wind_travel = winds_system.get("wind_effects_on_travel", {})

    region_winds: dict[str, list[dict[str, Any]]] = {}

    for wind_id, wind_data in wind_travel.items():
        for region_id in wind_data.get("regions", []):
            if region_id not in region_winds:
                region_winds[region_id] = []
            region_winds[region_id].append({
                "wind_id": wind_id,
                "effects": wind_data.get("effects", []),
            })

    return region_winds


@lru_cache(maxsize=1)
def _build_region_languages() -> dict[str, list[str]]:
    """Build region -> language IDs mapping from languages.json."""
    languages = _load_languages()
    region_langs: dict[str, list[str]] = {}

    for lid, ldef in languages.items():
        for region in ldef.get("regions", []):
            if region not in region_langs:
                region_langs[region] = []
            region_langs[region].append(lid)

    return region_langs


# --- Public API ---


@lru_cache(maxsize=1)
def _load_conditions() -> dict[str, Any]:
    """Load conditions.json (cached). Top-level keys are condition ids."""
    path = _RULES_DIR / "conditions.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_natural_history() -> dict[str, Any]:
    """Load natural_history.json creatures (cached)."""
    path = _WORLD_DIR / "natural_history.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("creatures", {})


@lru_cache(maxsize=1)
def _load_hybrid_species() -> dict[str, Any]:
    """Load hybrid_species.json species (cached)."""
    path = _WORLD_DIR / "hybrid_species.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("hybrid_species", {})


@lru_cache(maxsize=1)
def _load_humor_effects() -> dict[str, Any]:
    """Load humor_effects_on_character from gameplay_integration.json (cached)."""
    gi = _load_gameplay_integration()
    return (
        gi.get("gameplay_systems", {})
        .get("humor_health_system", {})
        .get("humor_effects_on_character", {})
    )


# Humoral short-name -> data key mapping (grounded in data keys)
_HUMOR_KEY_MAP = {
    "sanguine": "sanguine_blood",
    "choleric": "choleric_yellow_bile",
    "melancholic": "melancholic_black_bile",
    "phlegmatic": "phlegmatic_phlegm",
}


# --- Public API: blocks ---


def creature_block(region_id: str) -> str:
    """Render the creature block: habitat-filtered creatures + hybrids.

    Sources:
    - natural_history.json creatures with region_ids matching the region
    - hybrid_species.json species whose habitat includes the region
      (primary or secondary)

    Args:
        region_id: The region to filter by.

    Returns:
        Formatted block string (empty-safe; never crashes on unknown regions).
    """
    lines = ["## Creatures & Hybrids of the Region"]
    found_any = False

    # Natural history creatures
    creatures = _load_natural_history()
    creature_names = []
    for cid, cdef in creatures.items():
        if cdef.get("default_candidate") is False:
            continue
        if region_id in cdef.get("region_ids", []) or (
            region_id in _load_regions() and "all" in cdef.get("region_ids", [])
        ):
            name = cdef.get("name_en", cdef.get("name", cid))
            cr = cdef.get("mechanical_stats", {}).get("challenge_rating", "?")
            creature_names.append(f"{name} (CR {cr}; ID: {cid})")

    if creature_names:
        found_any = True
        lines.append("Known creatures: " + "; ".join(creature_names))

    # Hybrid species (habitat-filtered)
    species = _load_hybrid_species()
    hybrid_names = []
    for sid, sdef in species.items():
        hab = sdef.get("habitat", {})
        primary = hab.get("primary_regions", [])
        secondary = hab.get("secondary_regions", [])
        if region_id in primary:
            name = sdef.get("name_en", sdef.get("name", sid))
            hybrid_names.append(f"{name} (primary habitat; ID: {sid})")
        elif region_id in secondary:
            name = sdef.get("name_en", sdef.get("name", sid))
            hybrid_names.append(f"{name} (secondary habitat; ID: {sid})")

    if hybrid_names:
        found_any = True
        lines.append("Hybrid species: " + "; ".join(hybrid_names))

    if not found_any:
        return f"## Creatures & Hybrids of the Region\nNo catalogued creatures or hybrid species in {region_id}."

    return "\n".join(lines)


@lru_cache(maxsize=1)
def _catalog():
    from dm_engine.world_catalog import WorldCatalog
    return WorldCatalog(_WORLD_DIR.parent)


def regional_lore_block(region_id: str, *, use_79_bible: bool = False) -> str:
    """Narrative grounding, not an assertion that prose effects execute."""
    if region_id not in _load_regions():
        return ""
    lore = _catalog().region_lore(region_id)
    region = lore["region"]
    lines = ["## Local Lore & Story Seeds (setting; not automatic mechanics)"]
    for key, label in (("major_cities", "Cities"), ("resources", "Setting leads only, no proven origin"),
                       ("peoples", "Local peoples"), ("campaign_hooks", "Story hooks")):
        if region.get(key) and not (use_79_bible and key == "peoples"):
            lines.append(f"{label}: " + "; ".join(region[key]))
    if not use_79_bible and region.get("historical_notes"):
        lines.append("Regional background: " + region["historical_notes"])
    if use_79_bible:
        for row in _catalog().regional_content(region_id, "people", evidence_year=79):
            person = row["definition"]
            label = person.get("evidence_status", "Setting lead only")
            lines.append(f"{label}: {person['name_en']} ({row['id']})")
    for people in ([] if use_79_bible else lore["peoples"]):
        lines.append(f"Culture {people['name_en']} ({people['id']}): "
                     + people.get("economy", ""))
    for resource in lore["resources"]:
        lines.append("Resource lead (origin unverified): " + resource["name"])
    for phenomenon in lore["phenomena"]:
        lines.append(f"Possible phenomenon: {phenomenon['name_en']} ({phenomenon['id']})")
    return "\n".join(lines)


def regional_bible_block(region_id: str) -> str:
    """Compact period dossier; full source-text references are catalog lookups."""
    if region_id not in _load_regions():
        return ""
    pack = _catalog().region_bible(region_id)
    if not pack:
        return ""
    lines = ["## Regional Bible (79 CE historical baseline; not campaign facts)",
             "Dossier leads only. Verify historical claims with regional_evidence before narration.",
             "Period: " + pack["historical_baseline"],
             "Daily life: " + pack["daily_life"],
             "Cult and myth (attestation varies): " + pack["religion_and_myth"],
             "Fictional adventure seeds: " + pack["adventure_seeds"],
             "Places: " + "; ".join(f"{entry['definition']['name']} ({entry['id']})" for entry in _catalog().regional_content(region_id, "location")),
             "Fictional local association: " + "; ".join(f"{entry['definition']['name']} ({entry['id']}): {entry['definition']['goal']}" for entry in _catalog().regional_content(region_id, "faction")),
             "Region-specific patron IDs: " + ", ".join(pack["patron_ids"]),
             "Associated spell IDs: " + ", ".join(pack["spell_ids"]),
             "Regional treasure IDs: " + ", ".join(pack["magic_item_ids"]),
             "Do not treat later or remote reports as eyewitness fact. All supernatural game effects are adaptations.",
             "Inspect full dossier via /catalog bible " + region_id]
    reviewed = _catalog().regional_evidence(region_id)
    if reviewed:
        lines.append("Read regional_evidence for dated claims and limits: " +
                     ", ".join(row["id"] for row in reviewed))
    return "\n".join(lines)


def character_sheet_block(character: dict[str, Any]) -> str:
    """Project the saved sheet; only include fields actually present."""
    if not character.get("character_name"):
        return ""
    lines = ["## Active Character (saved state)",
             f"{character['character_name']} — {character.get('character_class', '?')}, "
             f"level {character.get('character_level', '?')}"]
    for key, title in (("character_race", "Culture"), ("character_subclass", "Subclass"),
                       ("character_background", "Background")):
        if character.get(key):
            lines.append(f"{title}: {character[key]}")
    if "hp_current" in character and "hp_max" in character:
        lines.append(f"HP {character['hp_current']}/{character['hp_max']}; temporary HP {character.get('temp_hp',0)}")
    if "ac" in character:lines.append(f"Armor class {character['ac']}")
    if character.get("mechanical_status"):lines.append("Mechanical adapter requires attention: "+character["mechanical_status"])
    if character.get("wild_shape"):
        shape=character["wild_shape"]
        lines.append(f"Wild Shape: {shape['creature_id']}, {shape['remaining_rounds']} rounds left. Gear merged. Read actor for attacks.")
    if character.get("captured_by"):
        lines.append("Captured. Rescue required before acting.")
    if character.get("hp_current")==0:
        lines.append("Dead" if character.get("is_dead") else "Stable at zero HP" if character.get("is_stable") else
                     f"Downed. Death saves {character.get('death_save_successes',0)} successes, {character.get('death_save_failures',0)} failures.")
    if "spell_slots" in character:lines.append("Spell slots (current/max): "+json.dumps(character["spell_slots"],sort_keys=True))
    if "hit_dice_current" in character:lines.append(f"Hit dice {character['hit_dice_current']}/{character.get('hit_dice_max','?')}")
    if character.get("xp_tracker"):
        xp=character["xp_tracker"];lines.append(f"XP {xp.get('xp_total',0)}; earned level {xp.get('level','?')}; pending level-up {xp.get('pending_level_up',False)}")
    if character.get("portability"):
        origin = character["portability"]["origin"]
        source = character["portability"]["source"]
        lines.append(f"Imported adventurer: origin {origin['campaign_id']} / {origin['character_id']}; "
                     f"last source {source['campaign_id']} revision {source['revision']}. "
                     "Prior campaign history is historical, not current world state; inspect character_sheet if needed.")
    culture_id = character.get("character_race")
    if culture_id:
        for kind in ("hybrid", "people"):
            try:
                origin = _catalog().lookup(kind, culture_id)
            except KeyError:
                continue
            if kind == "hybrid":
                lines.append("Ancestry (fictional): " + origin.get("appearance", {}).get("description", ""))
                traits = origin.get("player_traits", {}).get("traits", [])
                if traits:
                    lines.append("Ancestry traits (narrative unless explicitly implemented): " + "; ".join(traits))
            else:
                lines.append("Cultural context (individuals vary): " + origin.get("economy", ""))
            break
    patron_id = character.get("patron_id")
    if patron_id:
        try:
            patron = _catalog().lookup("patron", patron_id)
        except KeyError:
            patron = {}
        if patron:
            lines.append("Patron: " + patron["display_name"])
            if patron.get("bargain"):
                lines.append("Fictional bargain: " + patron["bargain"])
    scores = character.get("ability_scores") or {}
    if scores:
        lines.append("Ability scores: " + ", ".join(f"{k} {v}" for k, v in scores.items()))
    for key, title in (("equipment", "Equipment"), ("inventory", "Inventory"),
                       ("spells", "Spells"), ("features_traits", "Features")):
        if character.get(key):
            # Retain stable IDs and quantities instead of fabricating item effects.
            lines.append(title + ": " + json.dumps(character[key], ensure_ascii=False, sort_keys=True))
    if character.get("wealth"):
        coins = character["wealth"].get("coins", {})
        lines.append("Coins: " + ", ".join(f"{amount} {kind}" for kind, amount in sorted(coins.items())))
    if character.get("languages"):
        lines.append("Known languages: " + json.dumps(character["languages"], ensure_ascii=False, sort_keys=True))
    return "\n".join(lines)


def historical_setting_block(era_id: str, starting_date: str | None = None) -> str:
    """Expose chronology without revealing later dated events as known facts."""
    try:
        era = _catalog().lookup("era", era_id)
    except KeyError:
        return ""
    lines = ["## Historical Setting", f"Era: {era['name_en']} ({era_id})"]
    if starting_date:
        lines.append(f"Campaign starting date: {starting_date}")
        import re
        match = re.fullmatch(r"(\d+)\s+(BCE|CE)", starting_date.strip(), re.IGNORECASE)
        if match:
            year = int(match[1]) * (-1 if match[2].upper() == "BCE" else 1)
            # Same-year events may still be in the future: exclude them without
            # a month/day or a confirmed narrative flag.
            prior = [entry for entry in era.get("key_events", [])
                     if entry.get("year", year) < year]
            if prior:
                lines.append("Earlier events in this era: " + "; ".join(
                    entry["event"] for entry in prior if entry.get("event")))
    # Era descriptions may summarize events after the start date. Leave those
    # in explicit catalog lookup, not implicit turn injection.
    return "\n".join(lines)


def humor_block(humor: str) -> str:
    """Render the humoral effects block for a character's dominant humor.

    Source: gameplay_integration.json humor_effects_on_character.

    Args:
        humor: Short humor name ("sanguine", "choleric", "melancholic",
            "phlegmatic") or a full data key.

    Returns:
        Formatted block string.
    """
    effects = _load_humor_effects()

    # Resolve the data key
    key = _HUMOR_KEY_MAP.get(humor.lower(), humor.lower())
    hdef = effects.get(key)

    if not hdef:
        return f"## Humoral State\nUnknown humor '{humor}'; no humoral effects injected."

    lines = [f"## Humoral State: {key.replace('_', ' ')}"]
    lines.append(f"Element: {hdef.get('element', '?')}")
    lines.append(f"Personality: {hdef.get('personality', '?')}")
    lines.append(f"Ability bonus: {hdef.get('ability_bonus', '?')}")
    lines.append(f"Skill effects: {hdef.get('skill_bonus', '?')}")
    disease = hdef.get("disease", "")
    if disease:
        lines.append(f"Disease risk: {disease}")
    treatment = hdef.get("treatment", "")
    if treatment:
        lines.append(f"Treatment: {treatment}")

    return "\n".join(lines)


def condition_block(conditions: list[str]) -> str:
    """Render the active-conditions block from conditions.json.

    Args:
        conditions: List of condition ids (e.g., ["poisoned", "exhaustion"]).

    Returns:
        Formatted block string; empty string for empty input.
    """
    if not conditions:
        return ""

    conditions_data = _load_conditions()
    lines = ["## Active Conditions"]

    for cid in conditions:
        cdef = conditions_data.get(cid)
        if cdef:
            desc = cdef.get("description", "No description.")
            duration = cdef.get("duration_hours")
            removal = cdef.get("removal", "")
            parts = [f"{cid}: {desc}"]
            if duration is not None:
                parts.append(f"duration {duration}h")
            if removal:
                parts.append(f"removal: {removal}")
            lines.append("- " + " | ".join(parts))
        else:
            lines.append(f"- {cid}: (not catalogued in conditions.json)")

    return "\n".join(lines)


def flag_block(world_flags: dict[str, bool]) -> str:
    """Render the world-flags block (narrative triggers).

    Only flags set to True are injected.

    Args:
        world_flags: Dict of flag_name -> bool.

    Returns:
        Formatted block string; empty string if no active flags.
    """
    active = {k: v for k, v in world_flags.items() if v}
    if not active:
        return ""

    lines = ["## World Flags (Active)"]
    for flag_name in active:
        # Humanize flag names for DM readability
        readable = flag_name.replace("_", " ")
        lines.append(f"- {readable}: ACTIVE — narrate omens, hazards, and "
                     f"consequences consistent with this flag.")

    return "\n".join(lines)


def languages_present_in_region(region_id: str) -> list[dict[str, Any]]:
    """Resolve which languages are spoken in a region.

    Args:
        region_id: The region to check (e.g., "aegyptus", "italia")

    Returns:
        List of language entries with language_id, display_name, script, difficulty.
    """
    region_langs = _build_region_languages()
    languages = _load_languages()

    lang_ids = region_langs.get(region_id, [])
    result = []

    for lid in lang_ids:
        ldef = languages.get(lid, {})
        result.append({
            "language_id": lid,
            "display_name": ldef.get("display_name", lid),
            "script": ldef.get("script", "unknown"),
            "difficulty": ldef.get("difficulty", "common"),
        })

    return result


def elemental_affinity_for_region(region_id: str) -> str | None:
    """Get the elemental affinity for a region.

    Returns:
        Element name ("fire", "water", "air", "earth", "balanced") or None.
    """
    affinities = _build_elemental_affinities()
    return affinities.get(region_id)


def winds_for_region(region_id: str) -> list[dict[str, Any]]:
    """Get the active winds for a region.

    Returns:
        List of dicts with wind_id and effects.
    """
    region_winds = _build_region_winds()
    return region_winds.get(region_id, [])


@dataclass(frozen=True)
class ContextSection:
    """A single section of assembled context."""

    section_id: str
    priority: int  # Higher number = higher priority (kept longer under budget pressure)
    content: str
    token_estimate: int = 0

    def __post_init__(self) -> None:
        # Auto-estimate token count if not provided
        if self.token_estimate == 0 and self.content:
            object.__setattr__(self, "token_estimate", estimate_token_count(self.content))


def estimate_token_count(text: str) -> int:
    """Rough token estimation (~4 chars per token for English/Latin text).

    This is a heuristic for budget management, not exact tokenization.
    """
    if not text:
        return 0
    return max(1, len(text) // 4)


def _wind_display_name(wind_id: str) -> str:
    """Convert wind ID (e.g., 'notus_south') to display name ('Notus')."""
    parts = wind_id.split("_")
    if parts:
        return parts[0].capitalize()
    return wind_id


def assemble_region_context(region_id: str, *, include_description: bool = True) -> str:
    """Assemble the full context snapshot for a region.

    Injects (from actual data files):
    - Region name, description, climate, terrain (from regions.json)
    - Elemental affinity (from gameplay_integration.json)
    - Active winds and their effects (from gameplay_integration.json)
    - Languages present (from languages.json)

    Args:
        region_id: The region to assemble context for
        include_description: Include undated catalog prose only for standalone browsing.

    Returns:
        Formatted context string for injection into the DM's context window.
    """
    sections: list[tuple[int, str]] = []

    regions = _load_regions()
    rdef = regions.get(region_id)

    # 1. Region description (priority 10 - always keep)
    if rdef:
        desc = rdef.get("name", region_id)
        if include_description:
            desc += f": {rdef.get('description', 'No description.')}"
        else:
            desc += f"\nRegion ID: {region_id}"
    else:
        desc = f"Unknown region: {region_id}"
    sections.append((10, f"## Region\n{desc}"))

    # 2. Climate and terrain (priority 8)
    if rdef:
        env_parts = []
        climate = rdef.get("climate", "")
        terrain = rdef.get("terrain", [])
        if climate:
            env_parts.append(f"Climate: {climate}")
        if terrain:
            if isinstance(terrain, str):
                terrain = [terrain]
            env_parts.append(f"Terrain: {', '.join(terrain)}")
        if env_parts:
            sections.append((8, "## Environment\n" + "\n".join(env_parts)))

    # 3. Elemental affinity (priority 7)
    affinity = elemental_affinity_for_region(region_id)
    if affinity:
        sections.append((7, f"## Elemental Affinity: {affinity.capitalize()}"))

    # 4. Active winds (priority 6)
    winds = winds_for_region(region_id)
    if winds:
        wind_lines = ["## Active Winds"]
        for wind in winds:
            wind_name = _wind_display_name(wind["wind_id"])
            wind_lines.append(f"- {wind_name}")
            for effect in wind.get("effects", []):
                wind_lines.append(f"  - {effect}")
        sections.append((6, "\n".join(wind_lines)))

    # 5. Languages present (priority 5)
    langs = languages_present_in_region(region_id)
    if langs:
        lang_lines = ["## Languages Present"]
        for lang in langs:
            lang_lines.append(f"- {lang['display_name']} ({lang['script']}, {lang['difficulty']})")
        sections.append((5, "\n".join(lang_lines)))

    # Combine all sections
    return "\n\n".join(content for _, content in sections)


def assemble_full_context(
    region_id: str,
    character_state: dict[str, Any] | None = None,
    game_time: dict[str, Any] | None = None,
    budget_tokens: int = 4000,
) -> str:
    """Assemble the full context snapshot with optional character and time data.

    Args:
        region_id: Current region
        character_state: Optional dict with humor, conditions, languages
        game_time: Optional dict with day_of_week, hour
        budget_tokens: Maximum tokens to include (priority-based truncation)

    Returns:
        Formatted context string.
    """
    # Start with region context
    sections = [assemble_region_context(region_id)]

    # Add character state if provided
    if character_state:
        sheet = character_sheet_block(character_state)
        if sheet:
            sections.append(sheet)
        humor = character_state.get("dominant_humor")
        if humor:
            sections.append(f"## Character Humor: {humor}")

        conditions = character_state.get("conditions", [])
        if conditions:
            sections.append("## Active Conditions: " + ", ".join(conditions))

    # Add game time if provided
    if game_time:
        day = game_time.get("day_of_week", "")
        hour = game_time.get("hour", 0)
        if day:
            sections.append(f"## Game Time: {day}, hour {hour}")

    # Combine and truncate if over budget
    full_context = "\n\n".join(sections)

    if estimate_token_count(full_context) > budget_tokens:
        # Simple truncation: keep first N chars that fit budget
        max_chars = budget_tokens * 4
        full_context = full_context[:max_chars] + "\n[... truncated for budget]"

    return full_context



def campaign_state_block(campaign_state: dict[str, Any] | None = None) -> str:
    """Render the campaign narrative state block (NPCs, locations, story beats, relationships).
    
    Args:
        campaign_state: Dict with npc_registry, narrative_beats, locations, relationship_map.
    
    Returns:
        Formatted block string; empty string if no campaign state provided.
    """
    if not campaign_state:
        return ""
    
    lines = ["## Campaign Narrative State"]
    
    # Manager-owned narrative keys and roster state, not separate tracker-only keys.
    story=campaign_state.get("story",{})
    for title,key in (("Active hooks","active_plot_hooks"),("Completed hooks","completed_plot_hooks"),("Quests","quests"),("NPC relationships","npc_relationships"),("Faction reputation","faction_reputation")):
        if story.get(key):
            lines.append(f"### {title}: "+json.dumps(story[key][-12:],ensure_ascii=False))
    if campaign_state.get("session_history"):
        lines.append("### Recent sessions: "+json.dumps(campaign_state["session_history"][-5:],ensure_ascii=False))
    if campaign_state.get("party"):
        lines.append("### Party ground truth:")
        for p in campaign_state["party"]:
            lines.append(f"- {p.get('character_name')} ({p.get('character_id')}), level {p.get('character_level')}, HP {p.get('hp_current','?')}/{p.get('hp_max','?')}, slots {p.get('spell_slots',{})}, XP {p.get('xp_tracker',{}).get('xp_total','?')}")
    # NPC summary
    npc_registry = campaign_state.get('npc_registry', {})
    if npc_registry:
        lines.append("\n### Active NPCs:")
        for npc_id, npc_data in npc_registry.items():
            status = npc_data.get('status', 'unknown')
            faction = npc_data.get('faction', 'unknown')
            name = npc_data.get('name', npc_id)
            lines.append(f"- {name}: {status} ({faction})")
    
    # Durable mechanical actor identity and current combat state. Full sheets
    # are available from the director; don't duplicate all actions in context.
    for npc_id, actor in campaign_state.get("mechanical_npcs", {}).items():
        lines.append(f"- Named NPC {actor['name']} ({npc_id}): level {actor['level']} "
                     f"{actor.get('race_id')} {actor.get('class_id')}/{actor.get('subclass_id')}; "
                     f"HP {actor['hp_current']}/{actor['hp_max']}; AC {actor['ac']}")
    for key, combat in campaign_state.get("mechanical_encounters",{}).items():
        state=combat["state"]
        current=state["combatants"][state["current_turn_index"]]["character_id"]
        lines.append(f"- Mechanical combat {key} (round {state['current_round']}): current actor {current}. "
                     f"Inspect /combat {key} for full sheets and actions.")
    # Location summary
    locations = campaign_state.get('locations', {})
    if locations:
        lines.append("\n### Known Locations:")
        for loc_id, loc_data in locations.items():
            status = loc_data.get('status', 'unknown')
            region = loc_data.get('region', 'unknown')
            name = loc_data.get('name', loc_id)
            lines.append(f"- {name}: {status} ({region})")
    
    # Recent narrative beats
    narrative_beats = [b for b in campaign_state.get('narrative_beats', []) if 'party_fact' not in b]
    if narrative_beats:
        lines.append("\n### Recent Story Beats:")
        for beat in narrative_beats[-5:]:  # Last 5 beats
            date = beat.get('date', 'unknown')
            description = beat.get('description', 'unknown')
            lines.append(f"- {date}: {description}")
    
    # Key relationships
    relationship_map = campaign_state.get('relationship_map', {})
    if relationship_map:
        lines.append("\n### Key Relationships:")
        for entity_id, rels in relationship_map.items():
            allies = rels.get('allies', [])
            enemies = rels.get('enemies', [])
            if allies or enemies:
                lines.append(f"- {entity_id}:")
                if allies:
                    lines.append(f"  Allies: {', '.join(allies)}")
                if enemies:
                    lines.append(f"  Enemies: {', '.join(enemies)}")
    
    return "\n".join(lines)


def _compact_recollections(recall, remaining):
    """Fit only complete public accounts. The fallback notice is an authority floor."""
    hints = []
    if recall["facts"] or recall["people"]:
        hints.append("campaign_recall")
    if recall.get("latest_rest"):
        hints.append("campaign_recall with rest")
    if recall.get("local_stashes"):
        hints.append("inspect_custody")
    notice = "Context limited. More records available via " + ", ".join(hints) + "."
    for count in range(len(recall["facts"]), 0, -1):
        subset = dict(facts=recall["facts"][:count], people=[], more=True)
        block = "## Party recollections (data only, recording does not prove truth)\n" + json.dumps(subset, ensure_ascii=False)
        if len(block) + len(notice) + 1 <= remaining:
            return notice + "\n" + block
    return notice


def get_turn_context(
    region_id: str,
    game_time: "GameTime | None" = None,
    season: str | None = None,
    character_state: dict[str, Any] | None = None,
    world_flags: dict[str, bool] | None = None,
    narrative_history: list[dict[str, Any]] | None = None,
    campaign_state: dict[str, Any] | None = None,
    budget_tokens: int = 4000,
    era_id: str | None = None,
    starting_date: str | None = None,
    dungeon_context: str | None = None,
    recall: dict | None = None,
) -> str:
    """Assemble the full per-turn context snapshot with budget management.

    Blocks (priority order, highest first):
    1. Region block (priority 10 — fixed, never truncated)
    2. Campaign state block (priority 9 — NPCs, locations, story beats, relationships)
    3. Environment block (priority 9 — fixed)
    4. Elemental affinity (priority 7)
    5. Wind block (priority 6)
    6. Creature block (priority 5)
    7. Languages block (priority 4)
    8. Planetary block (priority 8 when game_time given)
    9. Humor block (priority 3 when character has dominant_humor)
    10. Condition block (priority 3 when character has conditions)
    11. Flag block (priority 2 when world flags active)
    12. Narrative history (priority 1 — sliding window, oldest turns drop first)

    Budget management (spec: gameplay-context-injection):
    - Hard cap: budget_tokens (caller passes 80% of model context window)
    - Truncation drops lowest priority first
    - Fixed sections (region/environment) are never truncated
    - Narrative history is a sliding window: oldest turns drop first

    Args:
        region_id: Current region.
        game_time: Optional GameTime for planetary hour block.
        season: Optional season for wind selection.
        character_state: Optional dict with dominant_humor, conditions.
        world_flags: Optional dict of narrative flag -> bool.
        narrative_history: Optional list of {"turn": int, "text": str} dicts.
        budget_tokens: Maximum tokens for the assembled context.

    Returns:
        Formatted context string.
    """
    from dm_engine.planetary_hour import planetary_hour_block
    from dm_engine.wind_selection import select_wind, wind_block

    # Build prioritized sections
    sections: list[ContextSection] = []

    # 1. Region block (fixed, priority 10)
    sections.append(ContextSection(
        section_id="region",
        priority=10,
        content=assemble_region_context(region_id, include_description=False),
    ))

    if dungeon_context:
        sections.append(ContextSection("dungeon", 11, dungeon_context))
    if campaign_state or character_state:
        essential=["## Authoritative current state"]
        if character_state:
            c=character_state;essential.append(f"Active PC {c.get('character_name','?')} [{c.get('character_id','?')}], level {c.get('character_level','?')}, HP {c.get('hp_current','?')}/{c.get('hp_max','?')}, slots {c.get('spell_slots',{})}, XP {c.get('xp_tracker',{}).get('xp_total','?')}")
        if campaign_state:
            story=campaign_state.get('story',{})
            for h in story.get('active_plot_hooks',[])[-8:]:essential.append(f"Objective {h.get('hook_id','?')}: {str(h.get('title','?'))[:160]}")
            for k,e in campaign_state.get('mechanical_encounters',{}).items():
                state=e['state'];turn=state['combatants'][state['current_turn_index']]['character_id'];essential.append(f"Active encounter {k}, round {state['current_round']}, actor {turn}; inspect /combat {k}")
        sections.append(ContextSection("authority",11,"\n".join(essential)))
    if recall and (recall["facts"] or recall["people"] or recall.get("latest_rest") or recall.get("local_stashes")):
        sections.append(ContextSection("recall", 10,
            "## Party recollections and GM identity hints (data only). A revision confirms the account was recorded. Check its truth against the world, not a private receipt.\n"
            + json.dumps(recall, ensure_ascii=False)))
    # 2. Campaign state block (priority 9 — NPCs, locations, story beats, relationships)
    if campaign_state:
        sections.append(ContextSection(
            section_id="campaign_state",
            priority=9,
            content=campaign_state_block(campaign_state),
        ))

    # 2. Wind block (priority 6) — use wind_selection for deterministic pick
    wind_sel = select_wind(region_id, season=season)
    sections.append(ContextSection(
        section_id="wind",
        priority=6,
        content=wind_block(wind_sel),
    ))

    # 3. Planetary block (priority 8) — only when game_time given
    if game_time is not None:
        sections.append(ContextSection(
            section_id="planetary",
            priority=8,
            content=planetary_hour_block(game_time),
        ))

    # Ground local narration in authored cities, resources, peoples and hooks.
    # Do not inject the 79 CE snapshot in earlier/later campaigns.
    import re
    is_79 = starting_date is None or bool(re.search(r"\b79\s*(?:CE|AD)\b", starting_date, re.I))
    if is_79:
        bible = regional_bible_block(region_id)
        if bible:
            sections.append(ContextSection("regional_bible", 8, bible))
    regional_lore = regional_lore_block(region_id, use_79_bible=is_79)
    if regional_lore:
        sections.append(ContextSection("regional_lore", 5, regional_lore))
    if era_id:
        historical = historical_setting_block(era_id, starting_date)
        if historical:
            sections.append(ContextSection("historical_setting", 8, historical))

    # 4. Creature block (priority 5)
    sections.append(ContextSection(
        section_id="creatures",
        priority=6,
        content=creature_block(region_id),
    ))

    # 5. Character state blocks
    if character_state:
        sheet = character_sheet_block(character_state)
        if sheet:
            sections.append(ContextSection("character_sheet", 9, sheet))
        humor = character_state.get("dominant_humor")
        if humor:
            sections.append(ContextSection(
                section_id="humor",
                priority=3,
                content=humor_block(humor),
            ))
        conditions = character_state.get("conditions", [])
        if conditions:
            sections.append(ContextSection(
                section_id="conditions",
                priority=3,
                content=condition_block(conditions),
            ))

    # 6. World flags (priority 2)
    if world_flags:
        flags_content = flag_block(world_flags)
        if flags_content:
            sections.append(ContextSection(
                section_id="flags",
                priority=2,
                content=flags_content,
            ))

    # 7. Narrative history (priority 1 — sliding window)
    if narrative_history:
        history_lines = ["## Narrative History (recent turns)"]
        for entry in narrative_history:
            turn = entry.get("turn", "?")
            text = entry.get("text", "")
            history_lines.append(f"Turn {turn}: {text}")
        sections.append(ContextSection(
            section_id="narrative",
            priority=1,
            content="\n".join(history_lines),
        ))

    # Budget management (spec: gameplay-context-injection):
    # 1. Fixed sections (region) are ALWAYS included first, never truncated.
    # 2. Remaining sections are added in priority order until budget is hit.
    # 3. Narrative history is a sliding window: oldest turns drop first.
    # 4. Low-priority sections (priority <= 3) may be summarized if they
    #    partially fit; everything else is dropped entirely.

    fixed_ids = ("region","dungeon","authority")
    fixed_sections = [s for s in sections if s.section_id in fixed_ids]
    variable_sections = [s for s in sections if s.section_id not in fixed_ids]
    variable_sections.sort(key=lambda s: s.priority, reverse=True)

    budget_chars = budget_tokens * 4
    kept: list[ContextSection] = []
    used = 0

    # 1. Fixed sections always fit (they define the budget floor)
    for section in fixed_sections:
        kept.append(section)
        used += len(section.content)

    # 2. Narrative history: sliding window — keep newest turns that fit
    narrative_section = None
    other_sections = []
    for section in variable_sections:
        if section.section_id == "narrative":
            narrative_section = section
        else:
            other_sections.append(section)

    # 3. Add other sections in priority order
    for section in other_sections:
        section_chars = len(section.content)
        if used + section_chars <= budget_chars:
            kept.append(section)
            used += section_chars
        else:
            # Over budget: try to fit a truncated version of low-priority sections
            remaining = budget_chars - used
            if section.section_id == "recall":
                compact = _compact_recollections(recall, remaining)
                kept.append(ContextSection("recall", section.priority, compact))
                used += len(compact)
            elif remaining > 200 and section.priority <= 3:
                # Summarize (truncate with marker) instead of dropping
                truncated = section.content[:remaining - 30] + "\n[... summarized]"
                kept.append(ContextSection(
                    section_id=section.section_id,
                    priority=section.priority,
                    content=truncated,
                ))
                used = budget_chars
            # else: drop the section entirely

    # 4. Narrative history: sliding window from the newest end
    if narrative_section:
        remaining = budget_chars - used
        if remaining > 50:
            # Parse the history lines and keep only what fits (newest first)
            lines = narrative_section.content.split("\n")
            header = lines[0]  # "## Narrative History (recent turns)"
            entry_lines = lines[1:]
            # Each entry is one line: "Turn N: text"
            # Keep newest entries (reverse order) until budget exhausted
            kept_entries = []
            entry_budget = remaining - len(header) - 1
            for line in reversed(entry_lines):
                line_len = len(line) + 1  # +1 for newline
                if entry_budget - line_len >= 0:
                    kept_entries.append(line)
                    entry_budget -= line_len
                else:
                    break
            if kept_entries:
                # Restore original order (oldest kept first)
                kept_entries.reverse()
                window_content = header + "\n" + "\n".join(kept_entries)
                kept.append(ContextSection(
                    section_id="narrative",
                    priority=1,
                    content=window_content,
                ))
            # If nothing fits, the narrative section is dropped entirely

    # Re-order kept sections: fixed sections first (region), then by priority
    kept.sort(key=lambda s: (0 if s.section_id in fixed_ids else 1, -s.priority))

    return "\n\n".join(s.content for s in kept if s.content)