"""Reproducible synthetic stress test. No campaign files are read or written."""

from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from test_combat_magic import FULL, RITES, F, fight, advance_to  # noqa: E402
from dm_engine.player_spells import options  # noqa: E402


def probe(cls, level, seed):
    available = set(options(F, cls, None, level)["eligible"]) & RITES.keys()
    attacks = sorted(
        k for k in available if RITES[k]["combat"]["resolution"] == "saving_throw"
    )
    cantrips = [k for k in attacks if not RITES[k]["level"]]
    wards = [
        k
        for k in sorted(available)
        if not RITES[k]["level"] and RITES[k]["combat"]["resolution"] == "temporary_hp"
    ]
    rank = max(RITES[k]["level"] for k in attacks)
    high = [k for k in attacks if RITES[k]["level"] == rank]
    top, basic, ward = (pool[seed % len(pool)] for pool in (high, cantrips, wards))
    d, (enemy,) = fight(top, level, seed=100 * level + seed, cls=cls)
    row = d.campaign["characters"]["roster"][0]
    row["spells"] = [top, basic, ward]
    ability = F.build_config(cls)["spellcasting_ability"]
    row["ability_scores"][ability] = 16 + 2 * (level >= 4) + 2 * (level >= 8)
    # Keep the target alive. It retaliates once per round with the same attack.
    wolf = d.actor(enemy)
    bite = next(
        k for k, v in wolf.actions.items() if v["resolution"] == "single_attack_roll"
    )
    slots = d.actor("hero").spell_slots[rank][0]
    advance_to(d, "battle", "hero")
    hit = d.action("battle", "open", "hero", enemy, top, distance_ft=5)
    assert d.actor("hero").spell_slots[rank][0] == slots - 1
    applied = any(c.get("source") == top for c in d.actor(enemy).conditions.values())
    damage = hit["hp_before"] - hit["hp_after"]
    # Simulate end of adventuring day without inventing other effects.
    hero = d.actor("hero")
    hero.spell_slots = {k: (0, n) for k, (_, n) in hero.spell_slots.items()}
    d._save_actor(hero)
    blocked = 0
    for turn in range(3):
        advance_to(d, "battle", enemy)
        counter = d.action(
            "battle", f"counter{turn}", enemy, "hero", bite, distance_ft=5
        )
        blocked += counter["temp_hp_before"] - counter["temp_hp_after"]
        advance_to(d, "battle", "hero")
        if turn == 0:
            strike = d.action("battle", "empty", "hero", enemy, basic, distance_ft=5)
        if turn == 1:
            d.action("battle", "ward", "hero", "hero", ward, distance_ft=0)
    assert d.actor("hero").spell_slots == hero.spell_slots
    return (
        damage,
        strike["hp_before"] - strike["hp_after"],
        int(applied),
        blocked,
        100 - d.actor("hero").hp_current,
    )


if __name__ == "__main__":
    print(
        "| Class | Fights | Opening damage | Cantrip damage | Conditions landed | Ward absorbed | HP lost |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|")
    for cls in FULL:
        rows = [probe(cls, level, seed) for level in range(1, 21) for seed in range(8)]
        values = [
            f"{mean(col):.2f}" if i != 2 else str(sum(col))
            for i, col in enumerate(zip(*rows))
        ]
        print("|", cls, "|", len(rows), "|", " | ".join(values), "|", flush=True)
