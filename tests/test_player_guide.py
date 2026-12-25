"""Full coverage of the player-facing catalog and actual shell read path."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import sys

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.player_guide import PlayerGuide, CATEGORIES
from dm_engine.actor_factory import ActorFactory

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def guide():
    m=CampaignModeManager(ROOT)
    return PlayerGuide(m.get_world_catalog(),m.language_roster)


def test_every_option_has_readable_unique_text_and_names(guide):
    counts={"region":32,"ancestry":54,"class":14,"subclass":42,"ability":6,"allocation":2,
            "patron":43,"spell":49,"item":136,"magic_item":84,"language":25,
            "skill":18,"background":8,"alignment":9,"humor":4,"affinity":5}
    assert set(CATEGORIES)==set(counts)
    for category,n in counts.items():
        rows=guide.choices(category)["options"]
        assert len(rows)==n==len({row["id"] for row in rows})
        for row in rows:
            assert isinstance(row["available"],bool)
            for field in ("name","blurb","gameplay"):
                value=row[field]
                assert isinstance(value,str) and value.strip()
                assert not re.search(r"\b[a-zA-Z]+_[a-zA-Z]+\b",value),(category,row["id"],field,value)
                assert ".json" not in value or category=="spell"  # historical source notes aren't paths
            assert len(row["blurb"].split())>=4 and len(row["gameplay"].split())>=5
        assert len({r["blurb"] for r in rows})==n
    assert sum(counts.values())==531


def test_region_and_ancestry_lore_match_real_rosters(guide):
    world=guide.world
    assert set(r["id"] for r in guide.choices("ancestry")["options"])==set(world.ids("hybrid"))|set(world.ids("people"))
    for region in world.ids("region"):
        pack=world.region_bible(region)
        rows=guide.choices("ancestry",region_id=region)["options"]
        assert {r["id"] for r in rows if r["local"]}==set(pack["culture_ids"])|set(pack["hybrid_ids"])
        assert len(rows)==54  # a traveler is not barred from an ancestry
    no_hybrid=PlayerGuide(world,guide.language_roster,hybrids=False)
    assert {r["id"] for r in no_hybrid.choices("ancestry")["options"] if not r["available"]}==set(world.ids("hybrid"))
    for row in guide.choices("ancestry")["options"]:
        assert row["ability_bonuses"]==guide.allocator.get_racial_bonuses(row["id"])
        assert row["starting_languages"]==guide.language_roster.languages_for_culture(row["id"])
    assert "fictional" in guide.choices("ancestry",option_id="monopyres")["options"][0]["blurb"].lower()
    assert "Roman province" not in guide.choices("region",option_id="parthia_core")["options"][0]["blurb"]


def test_spell_and_subclass_availability_exactly_matches_factory(guide):
    factory=guide.factory
    spells=guide.world.ids("spell")
    typed=factory.spell_actions(spells,"wisdom")
    for cid in guide.world.ids("class"):
        for level in (1,2,3,5,9,20):
            cfg=factory.build_config(cid)
            slots=factory.slot_table(level,cfg["casting"])
            rows=guide.choices("spell",class_id=cid,level=level)["options"]
            for r in rows:
                assert r["available"]==bool(cfg["spellcasting_ability"] and (r["spell_level"]==0 or r["spell_level"] in slots))
                assert r["automatic_combat"]==(r["id"] in typed)
                if r["automatic_combat"]:
                    action=typed[r["id"]]
                    assert action["damage_dice"] in r["gameplay"]
                    assert str(action["range_ft"])+" feet" in r["gameplay"]
                else:assert "adjudicated by the DM" in r["gameplay"]
            for s in guide.choices("subclass",class_id=cid,level=level)["options"]:
                assert s["available"]==(level>=factory.subclass_unlock(cid,s["id"]))
    # Subclass overrides affect eligibility (not just the base class).
    eld=guide.choices("spell",class_id="miles",subclass_id="eldritch_knight",level=3)["options"]
    assert next(r for r in eld if r["id"]=="ictus_invisibilia")["available"]
    assert not next(r for r in eld if r["id"]=="ignis_orbis")["available"]
    with pytest.raises(ValueError,match="not yet available"):guide.choices("spell",class_id="miles",subclass_id="eldritch_knight",level=1)
    blast=guide.choices("spell",option_id="ignis_orbis")["options"][0]
    assert "one foe" in blast["gameplay"] # do not promise the authored area effect
    lotus=guide.choices("spell",class_id="pontifex",level=1,option_id="custos_lotus")["options"][0]
    assert not lotus["available"] and lotus["spell_level"]==4
    actual=factory.spell_actions(["custos_lotus"],"wisdom")["custos_lotus"]
    assert f"{actual['duration_rounds']} combat rounds" in lotus["gameplay"]
    for detail in ("rather than heal wounds","ends when the encounter ends","do not stack","only if it is larger"):
        assert detail in lotus["gameplay"]



def test_gear_and_patron_do_not_imply_unimplemented_or_free_powers(guide):
    rows=guide.choices("item",region_id="italia",class_id="miles")["options"]
    for row in rows:
        original=guide.world.lookup("item",row["id"])
        assert row["starter_candidate"]==(not bool(original.get("exclusive_creature_id")))
        assert row["available"]==row["starter_candidate"]
        if original.get("damage_dice"):assert original["damage_dice"] in row["gameplay"]
    assert any(r["suggested"] for r in rows)
    assert all(not r["available"] for r in guide.choices("magic_item")["options"])
    for row in guide.choices("patron")["options"]:
        assert "not automatically learned" in row["gameplay"]
        if row["id"] not in ("sol","mars","notus"):assert "no automatic combat bonus" in row["gameplay"]


def invoke(root,command,body,*,campaign=None,ok=True):
    args=[sys.executable,str(ROOT/"scripts/pliny_agent.py"),command,"--root",str(root)]
    if campaign:args+=["--campaign",campaign]
    p=subprocess.run(args,input=json.dumps(body),text=True,capture_output=True,timeout=30)
    assert p.returncode==(0 if ok else 1),p.stdout+p.stderr
    r=json.loads(p.stdout);assert r["ok"] is ok
    return r


def test_agent_real_precreation_and_read_only_campaign_options(tmp_path):
    shutil.copytree(ROOT/"data",tmp_path/"data")
    shutil.copytree(ROOT/"campaigns/templates",tmp_path/"campaigns/templates")
    r=invoke(tmp_path,"options",{"category":"region"})
    assert len(r["result"]["options"])==32 and invoke(tmp_path,"list",{})["campaigns"]==[]
    cid=invoke(tmp_path,"create",{"campaign_name":"Player choices","starting_region":"aegyptus"})["campaign_id"]
    before=invoke(tmp_path,"read",{"method":"snapshot"},campaign=cid)
    opt=invoke(tmp_path,"options",{"category":"ancestry","option_id":"aegyptii"},campaign=cid)
    equivalent=invoke(tmp_path,"read",{"method":"player_options","args":["ancestry"],"kwargs":{"option_id":"aegyptii"}},campaign=cid)
    assert opt==equivalent and opt["result"]["region"]=="Egypt"
    assert opt["result"]["options"][0]["name"]=="Egyptians"
    invoke(tmp_path,"options",{"category":"spell","class_id":"miles","level":True},campaign=cid,ok=False)
    invoke(tmp_path,"options",{"category":"foo"},campaign=cid,ok=False)
    invoke(tmp_path,"options",{"category":"class","option_id":"no_such"},campaign=cid,ok=False)
    after=invoke(tmp_path,"read",{"method":"snapshot"},campaign=cid)
    assert before==after
    skill=(ROOT/".agents/skills/pliny-dm/SKILL.md").read_text()
    for token in ("Speak as a dungeon master, never as the engine","player option guide","Every offered option","options --campaign","never paste the JSON"):
        assert token.lower() in skill.lower()
    assert all((ROOT/p).read_text()==skill for p in (".claude/skills/pliny-dm/SKILL.md","skills/pliny-dm/SKILL.md"))
