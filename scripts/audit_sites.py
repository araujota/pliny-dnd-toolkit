"""Create disposable DM trials. Pass a batch number from 0 to 2."""

import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.prepare_regional_trial import install
from scripts.pliny_agent import CampaignModeManager

BUILD = dict(
    character_name="Meryt",
    character_class="augeo",
    character_race="egyptian",
    ability_scores={
        "method": "standard_array",
        "base_scores": dict(
            zip(
                (
                    "strength",
                    "dexterity",
                    "constitution",
                    "intelligence",
                    "wisdom",
                    "charisma",
                ),
                (8, 14, 13, 12, 15, 10),
            )
        ),
    },
    spells=["cura_iumenti", "signum_aquae"],
    equipment=["pugio"],
    patron_id="sol",
)

CASES = {
    "A": (
        "Aunt Maia invites us into her family house for supper.",
        "We go inside and join her.",
    ),
    "B": (
        "A busy wine bar is serving the midday crowd.",
        "We go inside and look for a seat.",
    ),
    "C": (
        "The temple is open. Priests are receiving offerings in daylight.",
        "We enter the temple and look around.",
    ),
    "D": (
        "Raiders have taken over the family house. Barricades divide the rooms and armed voices carry from the back.",
        "We go inside together and begin searching for captives.",
    ),
    "E": (
        "Under the wine bar, armed smugglers guard a network of storage vaults beyond a broken barricade.",
        "We cross the barricade into the vaults to find the contraband.",
    ),
    "F": (
        "At midnight the temple stands unlit. The priests have vanished. Fresh blood streaks the steps and metal scrapes behind a screen.",
        "We enter the temple and look around.",
    ),
    "G": (
        "Bandits hold the branching galleries of an abandoned mine.",
        "We enter the mine to explore it and find their leader.",
    ),
    "H": (
        "A newly uncovered dungeon lies beneath a ruined tower.",
        "We enter the dungeon and explore the first chamber.",
    ),
}


def prepare(batch):
    root = Path(tempfile.mkdtemp(prefix="pliny-play-")).resolve()
    install(root, ".agents/skills/pliny-dm")
    bridge = root / "scripts/pliny_agent.py"
    code = bridge.read_text()
    marker = "    request = request_object()"
    assert code.count(marker) == 1
    bridge.write_text(
        code.replace(
            marker,
            marker
            + """
    with (REPO / 'trace.jsonl').open('a') as stream:
        print(json.dumps([cli.campaign, cli.command, request]), file=stream)""",
        )
    )
    cases = {}
    for key in ("AFBECDGH", "DCGAFBEH", "EGBCDAFH")[batch]:
        m = CampaignModeManager(root)
        m.create_campaign("Table " + key, starting_region="italia", master_seed=79)
        for name in ("Meryt", "Iset"):
            m.create_character(**dict(BUILD, character_name=name))
        scene, player = CASES[key]
        beat = dict(
            beat_id="opening",
            description=scene,
            party_fact=dict(kind="observation", source="Witnessed", terms=["opening"]),
        )
        m.apply_turn("setup", 2, [dict(method="record_narrative_beat", args=[beat])])
        cases[key] = dict(campaign=m.active_campaign_id, scene=scene, player=player)
    (root / "cases.json").write_text(json.dumps(cases, indent=2))
    return root


def observations(roots):
    rows = []

    for i, root in enumerate(roots):
        cases = json.loads((root / "cases.json").read_text())
        trace = list(map(json.loads, (root / "trace.jsonl").read_text().splitlines()))
        replies = json.loads((root / "replies.json").read_text())
        for k, c in cases.items():
            cid = c["campaign"]
            m = CampaignModeManager(root)
            m.enter_mode(cid, select=False)
            gs = m.active_campaign["game_state"]
            turns = [
                r
                for a, b, r in trace
                if a == cid
                and b == "turn"
                and r["turn_key"] in m.active_campaign["turn_receipts"]
            ]
            ops = [[o["method"] for o in r["operations"]] for r in turns]
            rooms = [
                r.get("method")
                for a, b, r in trace
                if a == cid
                and b == "read"
                and r.get("method", "").startswith("dungeon_")
            ]
            sites = list(gs.get("mechanical_dungeons", {}).values())
            rows.append(
                dict(
                    batch=i,
                    case=k,
                    turns=ops,
                    reads=rooms,
                    rolls=[
                        r["roll"] for r in gs.get("dungeon_discoveries", {}).values()
                    ],
                    sites=[
                        dict(
                            name=d["name"],
                            party=len(d["party_ids"]),
                            entries=d["entry_count"],
                            notes=[
                                c["notes"] for c in d["cells"].values() if c["notes"]
                            ],
                            moves=list(d["move_receipts"].values()),
                        )
                        for d in sites
                    ],
                    entry_prose=replies[k].split("Character Status")[0].strip(),
                )
            )
    return rows


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", choices=range(3), type=int)
    group.add_argument("--observe", type=Path, nargs=3, metavar="ROOT")
    options = parser.parse_args()
    if options.observe:
        print(json.dumps(observations(options.observe), indent=2, ensure_ascii=False))
    else:
        print(prepare(options.prepare))
