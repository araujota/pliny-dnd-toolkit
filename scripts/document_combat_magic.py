"""Render a player-facing combat supplement from the same rules used by play."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "data/rules"
OUT = ROOT / "docs/COMBAT_SPELLBOOK.md"
CLASSES = {
    "rerum_investigator": "Rerum Investigator",
    "pontifex": "Pontifex",
    "augeo": "Augeo",
    "auctor_bardus": "Auctor Bardus",
    "augur": "Augur",
}


def render():
    spells = json.loads((RULES / "pliny_spells.json").read_text())["spells"]
    policy = json.loads((RULES / "player_spell_policy.json").read_text())
    paths = {
        "Sagittarius": policy["classes"]["sagittarius"],
        "Artifex": policy["classes"]["artifex"],
        "Alchemist": policy["classes"]["alchemist"],
        "Miles (Eldritch Knight)": policy["subclasses"]["miles"]["eldritch_knight"],
        "Custos (Arcane Trickster)": policy["subclasses"]["custos"]["arcane_trickster"],
    }
    out = [
        "# The combat supplement",
        "",
        "These 130 new rites are fictional. Each source identifies a motif or object. "
        "See [combat magic](COMBAT_MAGIC.md) for the rules and sample first-level choices.",
        "",
        " · ".join(
            f"[{name}](#{name.lower().replace(' ', '-')})" for name in CLASSES.values()
        ),
        "",
        "Every entry costs one action unless marked Reaction. A cantrip uses no slot. "
        "A numbered rank uses a slot of that rank. Distances are in feet.",
        "",
    ]
    seen = set()
    for cls, name in CLASSES.items():
        out += [f"## {name}", ""]
        ids = [
            k
            for k in policy["classes"][cls]
            if spells[k].get("combat") and spells[k].get("is_new")
        ]
        rank = None
        for sid in sorted(
            ids, key=lambda k: (spells[k]["level"], spells[k]["display_name"])
        ):
            assert sid not in seen
            seen.add(sid)
            r = spells[sid]
            if rank != r["level"]:
                rank = r["level"]
                out += [f"### Rank {rank}" if rank else "### Cantrips", ""]
            action = r["combat"]
            timing = (
                "Reaction"
                if action["resolution"] == "reaction"
                else f"{action['range_ft']} feet"
            )
            owners = [label for label, choices in paths.items() if sid in choices]
            ref, link = r["pliny_refs"][:2]
            ref = ref.split(" · ")[-1]
            out += [
                f"**{r['display_name']}** · {timing}",
                "",
                f"*{r['flavor']}* {r['effect']}",
                "",
                f"[{ref}]({link})"
                + (" · Also available to " + ", ".join(owners) if owners else ""),
                "",
            ]
    assert len(seen) == 130
    return "\n".join(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    if parser.parse_args().write:
        OUT.write_text(render(), encoding="utf-8")
    elif OUT.read_text(encoding="utf-8") != render():
        raise SystemExit("Combat spellbook is stale. Regenerate with --write.")
