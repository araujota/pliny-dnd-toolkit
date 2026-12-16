#!/usr/bin/env python3
"""Playtest: full deterministic run of the Pliny retrofit (task 6.3).

Steps:
1. Create a campaign (Pliny rules version)
2. Generate a character with starting languages
3. Run 10 turns: each turn assembles region context, resolves an elemental
   affinity check and a planetary hour (both pure/deterministic resolvers)
4. Verify determinism: a second identical run produces identical output

Exit 0 on success, non-zero on failure.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from campaign_mode_manager import CampaignModeManager
from src.dm_engine.context_assembler import assemble_region_context
from src.dm_engine.elemental_affinity import (
    get_region_affinity,
    resolve_elemental_affinity,
)
from src.dm_engine.patron_hooks import resolve_planetary_hour

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def run_playtest(manager: CampaignModeManager) -> list[str]:
    """Run the full playtest sequence. Returns log lines."""
    log: list[str] = []

    # 1. Create campaign
    campaign = manager.create_campaign(
        "Playtest Campaign",
        "Deterministic playtest for pliny-5e-retrofit",
    )
    log.append(f"[1] Campaign created: {campaign['campaign_id']} "
               f"(rules_version={campaign['settings']['rules_version']})")

    # 2. Create character
    character = manager.create_character(
        "Marcus Valerius", "miles", "romani",
        strength=15, dexterity=13, constitution=14,
        intelligence=10, wisdom=12, charisma=8,
    )
    languages = character.get("languages", [])
    log.append(f"[2] Character created: {character['character_name']} "
               f"(class={character['character_class']}, "
               f"base={character.get('class_base_id')})")
    log.append(f"    Starting languages: "
               f"{[(l['language_id'], l['tier']) for l in languages]}")

    # 3. Run 10 turns
    region = "aegyptus"  # Playtest region (fire affinity per gameplay_integration.json)
    region_affinity = get_region_affinity(region)
    log.append(f"[3] Region {region}: elemental affinity = {region_affinity}")

    context_len = 0
    for turn in range(1, 11):
        # Assemble context for the turn
        context = assemble_region_context(region)
        context_len = len(context)

        # Resolve elemental affinity check (fire spell, level = turn)
        # Pure function: same inputs -> same output
        affinity_result = resolve_elemental_affinity(
            spell_element="fire",
            region_affinity=region_affinity,
            spell_level=turn,
            base_damage=5,
        )

        # Resolve planetary hour for the turn (pure function of day+hour).
        # Hour 1 of each day = the day-planet itself (classical rulership).
        day = DAYS[(turn - 1) % 7]
        hour = 1
        planet = resolve_planetary_hour(day, hour)

        log.append(
            f"[3.{turn}] Turn {turn}: region={region}, "
            f"context_chars={context_len}, "
            f"fire_lvl{turn}_damage={affinity_result.final_damage} "
            f"(bonus={affinity_result.damage_bonus:+d}, "
            f"penalty={affinity_result.damage_penalty:+d}), "
            f"hour={day}#{hour}, planet={planet}"
        )

    return log


def main() -> int:
    """Run the playtest twice and verify determinism."""
    errors: list[str] = []

    # Run 1: isolated campaign dir (manager built from PROJECT_ROOT so rosters
    # load from the real data/rules; campaign state isolated in temp dir)
    with tempfile.TemporaryDirectory() as tmpdir:
        manager1 = CampaignModeManager(dm_engine_dir=PROJECT_ROOT)
        manager1.campaigns_dir = Path(tmpdir) / "campaigns"
        manager1.campaigns_dir.mkdir(parents=True, exist_ok=True)
        manager1.config_file = Path(tmpdir) / "campaign_mode_config.json"
        manager1.config = {"campaign_state": {
            "current_campaign_id": None,
            "available_campaigns": [],
        }}
        log1 = run_playtest(manager1)
        context_len_1 = len(assemble_region_context("aegyptus"))

    # Run 2: identical second run
    with tempfile.TemporaryDirectory() as tmpdir:
        manager2 = CampaignModeManager(dm_engine_dir=PROJECT_ROOT)
        manager2.campaigns_dir = Path(tmpdir) / "campaigns"
        manager2.campaigns_dir.mkdir(parents=True, exist_ok=True)
        manager2.config_file = Path(tmpdir) / "campaign_mode_config.json"
        manager2.config = {"campaign_state": {
            "current_campaign_id": None,
            "available_campaigns": [],
        }}
        log2 = run_playtest(manager2)
        context_len_2 = len(assemble_region_context("aegyptus"))

    # Compare (excluding campaign IDs which contain timestamps)
    def normalize(lines: list[str]) -> list[str]:
        return [l.split("(rules_version")[0] for l in lines]

    norm1 = normalize(log1)
    norm2 = normalize(log2)

    print("=== PLAYTEST LOG (run 1) ===")
    for line in log1:
        print(line)

    print("\n=== DETERMINISM CHECK ===")
    if norm1 == norm2:
        print("PASS: two identical runs produced identical output")
    else:
        errors.append("Determinism violation: runs differ")
        for i, (a, b) in enumerate(zip(norm1, norm2)):
            if a != b:
                errors.append(f"  Line {i}: '{a}' != '{b}'")

    # Verify key properties
    print("\n=== PROPERTY CHECKS ===")

    # Character has Latin fluent (romani culture, lingua franca)
    char_lang_line = log1[2]
    if "latin" in char_lang_line.lower() and "fluent" in char_lang_line.lower():
        print("PASS: romani character starts with fluent Latin")
    else:
        errors.append(f"Character language assignment failed: {char_lang_line}")

    # Aegyptus is fire-affinity
    region_line = log1[3]
    if "fire" in region_line:
        print("PASS: aegyptus has fire elemental affinity (grounded in gameplay_integration.json)")
    else:
        errors.append(f"Region affinity wrong: {region_line}")

    # All 10 turns resolved
    turn_lines = [l for l in log1 if l.startswith("[3.")]
    if len(turn_lines) == 10:
        print("PASS: 10 turns resolved")
    else:
        errors.append(f"Expected 10 turns, got {len(turn_lines)}")

    # Turn 1: fire spell lvl 1 in fire region = +1 damage (5 + 1 = 6)
    turn1 = turn_lines[0]
    if "damage=6" in turn1 and "bonus=+1" in turn1:
        print("PASS: matching element gives +1 damage per level (fire lvl 1 -> 6)")
    else:
        errors.append(f"Turn 1 elemental effect wrong: {turn1}")

    # Turn 7: fire spell lvl 7 in fire region = +7 damage (5 + 7 = 12)
    turn7 = turn_lines[6]
    if "damage=12" in turn7 and "bonus=+7" in turn7:
        print("PASS: turn 7 fire lvl 7 -> 12 damage (+7)")
    else:
        errors.append(f"Turn 7 elemental effect wrong: {turn7}")

    # Planetary hours: hour 1 of each day = the day-planet itself
    # Sunday#1=Sun, Monday#1=Moon, Tuesday#1=Mars, Wednesday#1=Mercury
    expected_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    actual_planets = [l.split("planet=")[1] for l in turn_lines[:7]]
    if actual_planets == expected_planets:
        print("PASS: planetary hours resolve correctly (hour 1 = day-planet, all 7 days)")
    else:
        errors.append(f"Planetary hours wrong: {actual_planets} != {expected_planets}")

    # Context assembled with real content
    context_len = context_len_1
    if context_len > 100 and context_len_1 == context_len_2:
        print(f"PASS: context assembled ({context_len} chars, identical across runs)")
    else:
        errors.append(f"Context problem: run1={context_len_1}, run2={context_len_2}")

    if errors:
        print(f"\nPLAYTEST FAILED: {len(errors)} error(s)")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("\nPLAYTEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())