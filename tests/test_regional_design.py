"""Check proposed scope independently of the shipped game data."""
import json
from pathlib import Path
import re

from dm_engine.actor_factory import ActorFactory

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "openspec/changes/expand-regional-magic-and-beasts"


def test_every_region_has_five_distinct_sourced_briefs():
    data = ROOT / "data"
    factory = ActorFactory(data)
    claims = {c["id"]: c for c in json.loads((data / "world/regional_evidence.json").read_text())["claims"]}
    pages = (DESIGN / "regional-sheets.md").read_text().split("\n## ")[1:]
    assert sorted(p.splitlines()[0] for p in pages) == sorted(factory.world.ids("region"))
    matrix = (DESIGN / "class-matrix.md").read_text()
    classes = {code: (owner, int(count)) for code, owner, count in
               re.findall(r"^\| (\w) \| (\w+) \| (\d+) \|", matrix, re.M)}
    assert len(classes) == 8
    creatures, spells = set(), {}
    for page in pages:
        region = page.splitlines()[0]
        sources = dict(re.findall(r"^- ([A-E]) \[(.+?)\]\(https://", page, re.M))
        for label in sources.values():
            if " · " in label:
                cid = label.split(" · ")[0]
                assert claims[cid]["region_id"] == region and claims[cid]["url"] in page
        pair = re.findall(r"^- ([A-E]) (.+?) — ", page.split("### Spells")[0], re.M)
        triad = re.findall(r"^- ([A-E]) ([A-Z])(\d) (.+?) — ", page, re.M)
        assert len(pair) == 2 and len(triad) == 3
        for ref, name in pair:
            assert ref in sources and name not in creatures
            creatures.add(name)
        for ref, code, level, name in triad:
            assert ref in sources and name not in spells
            owner = classes[code][0]
            casting = factory.build_config(owner, None)["casting"]
            assert int(level) in (0, *factory.slot_table(20, casting))
            spells[name] = (code, int(level))
    assert len(creatures) == 64 and len(spells) == 96
    for code, (_, count) in classes.items():
        assert sum(c == code for c, _ in spells.values()) == count
    assert {c for c, lvl in spells.values() if lvl == 9} == set("RPUBG")
    assert {lvl for _, lvl in spells.values()} == set(range(10))
    sharing = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", matrix.split("| Spell |")[1], re.M)
    assert len(sharing) == 23
    for name, recipients in sharing:
        primary, level = spells[name]
        assert level <= 5
        for recipient in recipients.split(", "):
            assert recipient != primary
            if "/" in recipient:
                owner, subclass = recipient.split("/")
            else:
                owner, subclass = classes[recipient][0], None
            casting = factory.build_config(owner, subclass)["casting"]
            assert level in (0, *factory.slot_table(20, casting))
