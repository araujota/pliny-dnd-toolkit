"""Pliny elemental affinity resolvers — pure functions, no I/O.

Design decision D3 (design.md): resolvers are pure functions over dataclass
inputs. Regional elemental affinity from gameplay_integration.json modifies
spell damage and save DCs based on the spell's elemental descriptor.

Elemental affinity rules (task 2.3):
- Matching element in matching region: +1 damage per spell level
- Opposing element in fire region: -1 damage + disadvantage on save DC
- Neutral/balanced spells: no change
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

Element = Literal["fire", "air", "water", "earth", "balanced"]

# Opposing element pairs (for disadvantage calculation)
OPPOSING_ELEMENTS: dict[Element, Element] = {
    "fire": "water",
    "water": "fire",
    "air": "earth",
    "earth": "air",
}


@dataclass(frozen=True)
class ElementalAffinityResult:
    """Result of resolving elemental affinity for a spell."""

    damage_bonus: int = 0
    damage_penalty: int = 0
    final_damage: int = 0
    dc_modifier: int = 0
    has_disadvantage: bool = False
    narrative_hooks: tuple[str, ...] = field(default_factory=tuple)


@lru_cache(maxsize=1)
def _load_regional_affinities() -> dict[str, Element]:
    """Load regional elemental affinities from gameplay_integration.json.

    Cached to avoid repeated file reads. Returns a dict mapping region_id
    to its elemental affinity.
    """
    # Find the data file relative to this module's package location
    # Module is at src/dm_engine/elemental_affinity.py, data is at project_root/data/
    module_dir = Path(__file__).parent  # src/dm_engine/
    project_root = module_dir.parent.parent  # project_root/
    data_path = project_root / "data" / "world" / "gameplay_integration.json"

    if not data_path.exists():
        return {}

    with open(data_path, encoding="utf-8") as f:
        gi = json.load(f)

    elemental_magic = gi.get("gameplay_systems", {}).get("elemental_magic_system", {})
    regional_effects = elemental_magic.get("regional_elemental_effects", {})

    affinities: dict[str, Element] = {}

    # Map regions to their elemental affinity
    # Data structure: {"fire_regions": {"regions": [...], "effects": [...], "rituals": [...]}}
    for element in ("fire", "water", "air", "earth", "balanced"):
        region_data = regional_effects.get(f"{element}_regions", {})
        if isinstance(region_data, dict):
            regions = region_data.get("regions", [])
        elif isinstance(region_data, list):
            regions = region_data
        else:
            regions = []

        for region_id in regions:
            affinities.setdefault(region_id, element)  # type: ignore

    # The mechanical integration table takes priority. For regions it omits,
    # use the explicit dominant element authored in the geography catalog.
    region_path = data_path.with_name("regions.json")
    if region_path.exists():
        regions = json.loads(region_path.read_text(encoding="utf-8")).get("regions", {})
        for region_id, definition in regions.items():
            dominant = definition.get("elemental_affinity", {}).get("dominant")
            if dominant in ("fire", "water", "air", "earth", "balanced"):
                affinities.setdefault(region_id, dominant)

    return affinities


def get_region_affinity(region_id: str) -> Element:
    """Get the elemental affinity for a region.

    Args:
        region_id: The region identifier (e.g., "aegyptus", "britannia")

    Returns:
        The elemental affinity ("fire", "air", "water", "earth") or "balanced"
        if the region has no affinity or is unknown.
    """
    affinities = _load_regional_affinities()
    return affinities.get(region_id, "balanced")


def resolve_elemental_affinity(
    spell_element: Element,
    region_affinity: Element,
    spell_level: int,
    base_damage: int,
) -> ElementalAffinityResult:
    """Resolve elemental affinity modifiers for a spell.

    Rules (task 2.3):
    - Matching element in matching region: +1 damage per spell level
    - Opposing element in fire region: -1 damage + disadvantage on save DC (-2)
    - Neutral/balanced spells: no change
    - Cantrips (level 0): no bonus even in matching region

    Args:
        spell_element: The spell's elemental descriptor ("fire", "air", "water", "earth", "balanced")
        region_affinity: The region's elemental affinity
        spell_level: The spell's level (0-9)
        base_damage: The base damage dice total before modifiers

    Returns:
        ElementalAffinityResult with damage bonuses, penalties, and narrative hooks.
    """
    # Balanced spells ignore affinity
    if spell_element == "balanced":
        return ElementalAffinityResult(
            damage_bonus=0,
            damage_penalty=0,
            final_damage=base_damage,
            dc_modifier=0,
            has_disadvantage=False,
            narrative_hooks=("balanced magic ignores elemental affinity",),
        )

    # Cantrips get no bonus
    if spell_level == 0:
        return ElementalAffinityResult(
            damage_bonus=0,
            damage_penalty=0,
            final_damage=base_damage,
            dc_modifier=0,
            has_disadvantage=False,
            narrative_hooks=("cantrip unaffected by elemental affinity",),
        )

    # Matching element: +1 damage per level
    if spell_element == region_affinity:
        damage_bonus = spell_level
        return ElementalAffinityResult(
            damage_bonus=damage_bonus,
            damage_penalty=0,
            final_damage=base_damage + damage_bonus,
            dc_modifier=0,
            has_disadvantage=False,
            narrative_hooks=(
                f"elemental affinity: +{damage_bonus} damage (matching {spell_element} in {region_affinity} region)",
            ),
        )

    # Opposing element: -1 damage + disadvantage on save DC
    if OPPOSING_ELEMENTS.get(spell_element) == region_affinity:
        damage_penalty = 1
        dc_modifier = -2  # Disadvantage represented as -2 to save DC
        return ElementalAffinityResult(
            damage_bonus=0,
            damage_penalty=damage_penalty,
            final_damage=max(0, base_damage - damage_penalty),
            dc_modifier=dc_modifier,
            has_disadvantage=True,
            narrative_hooks=(
                f"elemental opposition: -{damage_penalty} damage, disadvantage on save DC ({spell_element} vs {region_affinity})",
            ),
        )

    # Neutral case: no affinity match or opposition
    return ElementalAffinityResult(
        damage_bonus=0,
        damage_penalty=0,
        final_damage=base_damage,
        dc_modifier=0,
        has_disadvantage=False,
        narrative_hooks=("no elemental affinity interaction",),
    )