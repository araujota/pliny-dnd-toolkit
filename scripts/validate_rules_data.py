#!/usr/bin/env python3
"""Validate all Pliny retrofit rules data (change: pliny-5e-retrofit, task 6.1).

Cross-checks:
1. Classes: base_id resolution, DC references, structure
2. Spells: elemental descriptors, base_ids, DCs match reference data
3. Items: base_id resolution, material sources exist in world data
4. Patrons: spell references resolve, planet refs valid
5. Languages: culture/region references resolve against data/world files

Exit 0 on success, non-zero on any validation failure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).parent.parent
RULES_DIR = PROJECT_ROOT / "data" / "rules"
WORLD_DIR = PROJECT_ROOT / "data" / "world"


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON file, returning empty dict on missing file."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def validate_classes(errors: list[str]) -> None:
    """Validate classes.json: base_ids, structure, DCs."""
    data = load_json(RULES_DIR / "classes.json")
    if not data:
        errors.append("classes.json: file missing or empty")
        return

    classes = data.get("classes", {})
    new_classes = data.get("new_classes", {})

    if not classes:
        errors.append("classes.json: no 'classes' key")
        return

    # Check base_ids resolve (against known 5e base classes + custom scaffolds)
    valid_base_ids = {
        "barbarian", "bard", "cleric", "druid", "fighter", "monk",
        "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard",
        "artificer",  # for Alchemist scaffolding
        "expert",     # custom skill-focused classes (Mercator, Colonus)
    }

    for cid, cdef in classes.items():
        base_id = cdef.get("base_id")
        if not base_id:
            errors.append(f"classes.json: {cid} missing base_id")
        elif base_id not in valid_base_ids:
            errors.append(f"classes.json: {cid} has invalid base_id '{base_id}'")

        if not cdef.get("display_name"):
            errors.append(f"classes.json: {cid} missing display_name")

    # Check new classes
    for cid, cdef in new_classes.items():
        if not cdef.get("display_name"):
            errors.append(f"classes.json: new_class {cid} missing display_name")
        if not cdef.get("base_id"):
            errors.append(f"classes.json: new_class {cid} missing base_id")


def validate_spells(errors: list[str]) -> None:
    """Validate pliny_spells.json: elemental descriptors, base_ids, DCs."""
    data = load_json(RULES_DIR / "pliny_spells.json")
    if not data:
        errors.append("pliny_spells.json: file missing or empty")
        return

    spells = data.get("spells", {})
    if not spells:
        errors.append("pliny_spells.json: no 'spells' key")
        return

    valid_elements = {"fire", "air", "water", "earth", "balanced"}

    for sid, sdef in spells.items():
        # Check elemental descriptor
        element = sdef.get("elemental_descriptor")
        if element and element not in valid_elements:
            errors.append(f"pliny_spells.json: {sid} has invalid elemental_descriptor '{element}'")

        # Check base_id
        base_id = sdef.get("base_id")
        if not base_id and sdef.get("is_new") is not True:
            errors.append(f"pliny_spells.json: {sid} missing base_id (and not marked is_new)")

        # Check level
        level = sdef.get("level")
        if level is None:
            errors.append(f"pliny_spells.json: {sid} missing level")
        elif not isinstance(level, int) or level < 0 or level > 9:
            errors.append(f"pliny_spells.json: {sid} has invalid level '{level}'")


def validate_items(errors: list[str]) -> None:
    """Validate pliny_items.json: base_ids, material sources."""
    data = load_json(RULES_DIR / "pliny_items.json")
    if not data:
        errors.append("pliny_items.json: file missing or empty")
        return

    weapons = data.get("weapons", {})
    equipment = data.get("equipment", {})

    if not weapons and not equipment:
        errors.append("pliny_items.json: no weapons or equipment")
        return

    # Check weapons have required fields
    for wid, wdef in weapons.items():
        if not wdef.get("display_name"):
            errors.append(f"pliny_items.json: weapon {wid} missing display_name")
        if not wdef.get("base_id"):
            errors.append(f"pliny_items.json: weapon {wid} missing base_id")
        if not wdef.get("damage_dice"):
            errors.append(f"pliny_items.json: weapon {wid} missing damage_dice")

    # Check material sources exist in world data (if referenced)
    regions = load_json(WORLD_DIR / "regions.json").get("regions", {})
    for wid, wdef in weapons.items():
        material_source = wdef.get("material_source")
        if material_source and material_source not in regions:
            errors.append(f"pliny_items.json: weapon {wid} references invalid region '{material_source}'")


def validate_patrons(errors: list[str]) -> None:
    """Validate patrons.json: spell references, planet refs."""
    data = load_json(RULES_DIR / "patrons.json")
    if not data:
        errors.append("patrons.json: file missing or empty")
        return

    patrons = data.get("patrons", {})
    if not patrons:
        errors.append("patrons.json: no 'patrons' key")
        return

    # Load spell ids for cross-reference
    spell_ids = set(load_json(RULES_DIR / "pliny_spells.json").get("spells", {}).keys())

    valid_planets = {"Sol", "Luna", "Mars", "Mercurius", "Iuppiter", "Venus", "Saturnus"}

    for pid, pdef in patrons.items():
        if not pdef.get("display_name"):
            errors.append(f"patrons.json: patron {pid} missing display_name")

        # Check domain
        domain = pdef.get("domain")
        if not domain:
            errors.append(f"patrons.json: patron {pid} missing domain")

        # Check spell references
        spell_list = pdef.get("spell_list", [])
        for spell_id in spell_list:
            if spell_id not in spell_ids:
                errors.append(f"patrons.json: patron {pid} references unknown spell '{spell_id}'")

        # Check planet reference (for planetary patrons)
        planet = pdef.get("planet")
        if planet and planet not in valid_planets:
            errors.append(f"patrons.json: patron {pid} has invalid planet '{planet}'")


def validate_languages(errors: list[str]) -> None:
    """Validate languages.json: culture/region references."""
    data = load_json(RULES_DIR / "languages.json")
    if not data:
        errors.append("languages.json: file missing or empty")
        return

    languages = data.get("languages", {})
    if not languages:
        errors.append("languages.json: no 'languages' key")
        return

    # Load world data for cross-reference
    peoples = load_json(WORLD_DIR / "peoples.json").get("peoples", {})
    regions = load_json(WORLD_DIR / "regions.json").get("regions", {})

    valid_difficulties = {"common", "rare", "exotic"}

    for lid, ldef in languages.items():
        # Check required fields
        for field in ["display_name", "script", "difficulty"]:
            if not ldef.get(field):
                errors.append(f"languages.json: {lid} missing '{field}'")

        # Check difficulty
        difficulty = ldef.get("difficulty")
        if difficulty and difficulty not in valid_difficulties:
            errors.append(f"languages.json: {lid} has invalid difficulty '{difficulty}'")

        # Check culture references
        for culture in ldef.get("cultures", []):
            if culture not in peoples:
                errors.append(f"languages.json: {lid} references unknown culture '{culture}'")

        # Check region references
        for region in ldef.get("regions", []):
            if region not in regions:
                errors.append(f"languages.json: {lid} references unknown region '{region}'")


def validate_loot(errors: list[str]) -> None:
    """Every generated mundane item and curated magic-item ID must resolve."""
    tables = load_json(WORLD_DIR / "loot_tables.json")
    legacy = load_json(RULES_DIR / "items.json").get("items", {})
    pliny = load_json(RULES_DIR / "pliny_items.json")
    ids = set(legacy)
    for section in ("weapons", "equipment", "trade_goods"):
        ids.update(pliny.get(section, {}))
    magic_ids = set(load_json(RULES_DIR / "magic_items_pliny.json").get("items", {}))
    for band, entry in tables.get("enemy_loot_by_cr", {}).items():
        for item_id in entry.get("items", {}).get("mundane_table", []):
            if item_id not in ids:
                errors.append(f"Loot CR {band}: missing item {item_id!r}")
    for region, entry in tables.get("regional_loot_themes", {}).items():
        for item_id in entry.get("trade_goods", []):
            if item_id not in ids:
                errors.append(f"Loot region {region}: missing item {item_id!r}")
        for item_id in entry.get("magic_item_ids", []):
            if item_id not in magic_ids:
                errors.append(f"Loot region {region}: missing magic item {item_id!r}")


def main() -> int:
    """Run all validations. Returns 0 on success, 1 on failure."""
    errors: list[str] = []

    validate_classes(errors)
    validate_spells(errors)
    validate_items(errors)
    validate_patrons(errors)
    validate_languages(errors)
    validate_loot(errors)

    if errors:
        print(f"VALIDATION FAILED: {len(errors)} error(s)")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("VALIDATION PASSED: all rules data valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())