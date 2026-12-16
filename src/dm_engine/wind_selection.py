"""Wind selection — pure functions, data-driven.

Change: pliny-5e-retrofit, task 7.2.

The active wind is computed from region + season using:
- wind_effects_on_travel mapping from gameplay_integration.json
  (6 winds, each with a regions list)
- Season-element associations from cosmology.json humors
  (air=Spring, fire=Summer, earth=Autumn, water=Winter)
- Wind elemental qualities from cosmology.json winds_and_weather.major_winds
  (e.g., notus = "Fire + Air (hot + wet)")

Selection rule (deterministic):
1. Candidates = winds whose regions include the current region
   (data-file order = stable order).
2. If a season is given, prefer candidates whose element contains the
   season's element; among matches, keep data-file order.
3. No season or no element match: first candidate in data-file order wins.
4. Empty candidate list: wind_id=None with narrative guidance.

Same inputs always produce the same wind.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

_WORLD_DIR = Path(__file__).parent.parent.parent / "data" / "world"

# Season -> element mapping, grounded in cosmology.json humors_and_personality:
# blood_sanguis: Air / Spring; yellow_choler: Fire / Summer;
# black_bile: Earth / Autumn; phlegm: Water / Winter.
# Loaded dynamically in _load_season_elements() to stay data-driven.
SEASON_ELEMENTS: dict[str, str] = {}


@lru_cache(maxsize=1)
def _load_gameplay_integration() -> dict[str, Any]:
    """Load gameplay_integration.json (cached)."""
    path = _WORLD_DIR / "gameplay_integration.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_cosmology() -> dict[str, Any]:
    """Load cosmology.json (cached)."""
    path = _WORLD_DIR / "cosmology.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _load_season_elements() -> dict[str, str]:
    """Derive season -> element mapping from cosmology.json humors."""
    cosmo = _load_cosmology()
    humors = (
        cosmo.get("cosmological_structure", {})
        .get("humors_and_personality", {})
        .get("humors", {})
    )
    mapping: dict[str, str] = {}
    for hdef in humors.values():
        if not isinstance(hdef, dict):
            continue
        season = hdef.get("season")
        element = hdef.get("element")
        if season and element:
            # Element strings look like "Air (hot + wet)" — take the leading word
            mapping[season.lower()] = element.split("(")[0].strip().lower()
    return mapping


# Populate the module-level SEASON_ELEMENTS dict (tests import it directly)
SEASON_ELEMENTS.update(_load_season_elements())


@lru_cache(maxsize=1)
def load_winds() -> dict[str, dict[str, Any]]:
    """Load all winds from gameplay_integration.json wind_effects_on_travel.

    Returns:
        {wind_id: {"effects": [...], "regions": [...]}} in data-file order.
    """
    gi = _load_gameplay_integration()
    wind_travel = (
        gi.get("gameplay_systems", {})
        .get("wind_weather_system", {})
        .get("wind_effects_on_travel", {})
    )
    return dict(wind_travel)


@lru_cache(maxsize=1)
def _load_wind_elements() -> dict[str, str]:
    """Load wind elemental qualities from cosmology.json major_winds.

    Returns:
        {wind_id_prefix: element_string} e.g. {"notus": "Fire + Air (hot + wet)"}
    """
    cosmo = _load_cosmology()
    major_winds = (
        cosmo.get("cosmological_structure", {})
        .get("winds_and_weather", {})
        .get("major_winds", {})
    )
    mapping: dict[str, str] = {}
    for wind_id, wdef in major_winds.items():
        element = wdef.get("element", "")
        if element:
            mapping[wind_id] = element
    return mapping


@dataclass(frozen=True)
class WindSelection:
    """Result of wind selection for a region (+ optional season)."""

    region_id: str
    wind_id: str | None  # None when no wind maps to the region
    candidates: tuple[str, ...] = field(default_factory=tuple)  # all region candidates
    effects: tuple[str, ...] = field(default_factory=tuple)
    narrative: str = ""
    season: str | None = None


def _wind_element_matches(wind_id: str, element: str) -> bool:
    """Check if a wind's elemental qualities contain the given element.

    Grounding: cosmology major_winds elements look like "Fire + Air (hot + wet)".
    Wind IDs in gameplay_integration look like "notus_south"; the cosmology
    key is "notus". Match by prefix.
    """
    wind_elements = _load_wind_elements()
    # wind_id "notus_south" -> cosmology key "notus"
    prefix = wind_id.split("_")[0]
    element_str = wind_elements.get(prefix, "").lower()
    # Also check the effects text as fallback (e.g., "Fire spells deal +1 damage")
    winds = load_winds()
    effects_text = " ".join(winds.get(wind_id, {}).get("effects", [])).lower()
    return element.lower() in element_str or element.lower() in effects_text


def select_wind(
    region_id: str,
    season: str | None = None,
    all_candidates: bool = False,
) -> WindSelection:
    """Select the active wind for a region, optionally season-filtered.

    Args:
        region_id: The region to select wind for (must exist in regions.json).
        season: Optional season ("spring"/"summer"/"autumn"/"winter").
        all_candidates: If True, return all candidates without picking one
            (used for introspection/testing).

    Returns:
        WindSelection with wind_id, candidates, effects, narrative.

    Raises:
        ValueError: If region_id is not a known region.
    """
    regions_path = _WORLD_DIR / "regions.json"
    if not regions_path.exists():
        raise ValueError(f"regions.json not found at {regions_path}")

    regions = json.loads(regions_path.read_text(encoding="utf-8")).get("regions", {})
    if region_id not in regions:
        raise ValueError(f"Unknown region: {region_id}")

    winds = load_winds()

    # 1. Collect candidates in data-file order
    candidates = [
        wind_id for wind_id, wdef in winds.items()
        if region_id in wdef.get("regions", [])
    ]

    if not candidates:
        return WindSelection(
            region_id=region_id,
            wind_id=None,
            candidates=(),
            effects=(),
            narrative=(
                f"No catalogued wind affects {region_id}; weather is calm "
                f"and unremarkable (Pliny Book 2 wind catalog does not cover it)."
            ),
            season=season,
        )

    # 2. Season filter: prefer winds matching the season's element
    chosen = candidates[0]  # default: stable data-file order
    if season:
        season_lower = season.lower()
        element = SEASON_ELEMENTS.get(season_lower)
        if element:
            matching = [c for c in candidates if _wind_element_matches(c, element)]
            if matching:
                chosen = matching[0]

    if all_candidates:
        return WindSelection(
            region_id=region_id,
            wind_id=chosen,
            candidates=tuple(candidates),
            effects=tuple(winds[chosen].get("effects", [])),
            narrative="",
            season=season,
        )

    # 3. Build the selected wind's data
    wind_def = winds[chosen]
    wind_name = chosen.split("_")[0].capitalize()

    # Narrative: wind name + its cosmology effects text
    narrative_parts = [f"The {wind_name} wind blows over {region_id}."]
    effects = wind_def.get("effects", [])
    if effects:
        narrative_parts.append("Effects: " + "; ".join(effects) + ".")

    # Add cosmology flavor if available
    wind_elements = _load_wind_elements()
    prefix = chosen.split("_")[0]
    element_str = wind_elements.get(prefix)
    if element_str:
        narrative_parts.append(f"Elemental quality: {element_str}.")

    return WindSelection(
        region_id=region_id,
        wind_id=chosen,
        candidates=tuple(candidates),
        effects=tuple(effects),
        narrative=" ".join(narrative_parts),
        season=season,
    )


def wind_block(selection: WindSelection) -> str:
    """Render the wind injection block for the DM context.

    Args:
        selection: A WindSelection from select_wind().

    Returns:
        Formatted context block string.
    """
    if selection.wind_id is None:
        return f"## Weather\n{selection.narrative}"

    lines = [f"## Active Wind: {selection.wind_id.split('_')[0].capitalize()}"]
    if selection.season:
        lines.append(f"Season: {selection.season.capitalize()}")
    lines.append(selection.narrative)
    return "\n".join(lines)