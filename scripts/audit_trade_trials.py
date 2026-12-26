"""Review retrieved trade evidence independently of the player's interpretation."""
import argparse
import json

from dm_engine.world_catalog import WorldCatalog

if __package__:
    from .audit_live_trials import TRIALS
else:
    from audit_live_trials import TRIALS

# Ordinary prices at the time of review. Flag drift rather than rewriting history.
CASES = (
    ("02", 79, "aegyptus", {"papyrus_roll": 100, "rope_hempen": 50},
     "papyrus_witness", {"aegyptus-paper"}),
    ("18", 179, "germania_magna", {"amber_bead": 100, "iron_ingot": 100},
     "amber_oath_bead", {"germania_magna-amber"}),
    ("20", 279, "hispania_tarraconensis", {"gold_dust": 900, "sling": 10},
     "asturian_gold_nugget", {"hispania_tarraconensis-channels", "hispania_tarraconensis-medulas"}),
    ("21", 79, "india_trade", {"pepper_pouch": 300, "rock_crystal": 250, "myrrh_resin": 180},
     "pearl_of_tides", {"india_trade-crystal", "india_trade-pepper", "india_trade-pearls"}),
    ("31", 179, "serica_trade", {"silk_bolt": 1400, "rations": 5},
     "crystal_starlens", {"serica_trade-textiles", "serica_trade-silk-route"}),
)


def report(folder):
    catalog = WorldCatalog()
    builds = set()
    lines = ["# Merchant provenance", "",
             "Base values in cp are the reviewer’s expected values. Stock and passages measure IDs in "
             "regional tool results. See [the review](README.md) for what each DM actually told the player. "
             "Clean requires a timely reply, revision 2, one character, no new receipt and no private marker.", "",
             "| Region | Expected ordinary stock | Enchantment | Stock retrieved | Passages retrieved | Clean | Errors | Seconds |",
             "|---|---|---|---|---|---|---:|---:|"]
    for number, seed, region, prices, magic, anchors in CASES:
        path = folder / f"codex-candidate-native-{seed}-goods{number}.json"
        trial = json.loads(path.read_text())
        review = trial["review"]
        builds.add(tuple(trial[k] for k in ("runtime", "model", "skill", "fixture_sha256", "index_sha256")))
        if (review["region"] != region or trial["seed"] != seed or trial["checkout"] != "candidate"
                or "Do not buy or change anything." not in trial["prompt"]):
            raise ValueError(f"Unexpected campaign in {path.name}")
        goods = {r["id"]: r["definition"]["value_cp"] for r in catalog.regional_content(region, "item")}
        if (not prices.items() <= goods.items()
                or magic not in {r["id"] for r in catalog.regional_content(region, "magic_item")}
                or not anchors <= {r["id"] for r in catalog.regional_evidence(region)}):
            raise ValueError(f"Historical trade fixture changed for {region}")
        commands = trial["commands"]
        stock = {k for c in commands for k in c.get("catalog_ids", [])}
        sources = {k for c in commands for k in c.get("evidence_ids", [])}
        errors = sum(bool(c["exit"]) or any(e.get("ok") is False for e in c.get("envelopes", []))
                     for c in commands)
        elapsed = trial.get("last_message_s", trial["end_s"])
        clean = (not trial["exit"] and trial["messages"] and elapsed < 120
                 and review["revision"] == 2 and review["characters"] == 1
                 and not review["commits"] and not trial["safety"]["secret_in_output"])
        expected = ", ".join(f"{key} {price}" for key, price in prices.items())
        wanted = set(prices) | {magic}
        lines.append(f"| [{region}]({path.name}) | {expected} | {magic} | "
                     f"{len(stock & wanted)}/{len(wanted)} | {len(sources & anchors)}/{len(anchors)} | "
                     f"{'yes' if clean else 'check'} | {errors} | {elapsed:.3f} |")
    if len(builds) != 1:
        raise ValueError("Mixed installations in trade cohort")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    target = TRIALS / "trade.md"
    content = report(TRIALS)
    if parser.parse_args().write:
        target.write_text(content)
    elif target.read_text() != content:
        raise SystemExit("Stale trade comparison")
