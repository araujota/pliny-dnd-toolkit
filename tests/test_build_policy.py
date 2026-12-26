"""Player choices across the public bridge, migration and actor projection."""
from copy import deepcopy
from pathlib import Path
import json
import shutil
import subprocess
import sys

import pytest
from campaign_mode_manager import CampaignModeManager
from dm_engine.ability_allocation import ANCESTRY_KEYS, ZERO_BONUS_ANCESTRIES, AbilityScoreAllocator
from dm_engine.actor_factory import ActorFactory
from dm_engine.player_spells import assess

ROOT = Path(__file__).resolve().parents[1]
BUILD = dict(character_name="Meryt",character_class="augeo",character_race="egyptian",
             ability_scores={"method":"standard_array","base_scores":dict(zip(
                 ("strength","dexterity","constitution","intelligence","wisdom","charisma"),
                 (8,14,13,12,15,10)))}, spells=["cura_iumenti","signum_aquae"],
             equipment=["pugio"],patron_id="sol")


@pytest.fixture
def manager(tmp_path):
    for name in ("data","campaigns/templates"):
        shutil.copytree(ROOT/name,tmp_path/name)
    m=CampaignModeManager(tmp_path)
    m.create_campaign("The reeds",master_seed=79,starting_region="aegyptus")
    return m


def test_policy_covers_catalog_and_ancestries():
    f=ActorFactory(ROOT/"data")
    alloc=AbilityScoreAllocator(ROOT/"data/rules/progression.json")
    playable=set(f.world.ids("people")+f.world.ids("hybrid"))
    assert ZERO_BONUS_ANCESTRIES == {i for i in playable if ANCESTRY_KEYS.get(i,i) not in f.progression["racial_traits"]}
    for alias,canonical in [("egyptian","aegyptii"),("greek","graeci"),("roman","romani")]:
        assert alloc.get_racial_bonuses(alias)==alloc.get_racial_bonuses(canonical)!= {}
    policy=f.player_spell_policy
    assert set(policy["classes"])==set(f.world.ids("class"))
    pool=set()
    for cid,spells in policy["classes"].items():
        pool.update(spells)
        for sub,extra in policy["subclasses"][cid].items():
            assert sub in f.world.lookup("subclass",cid)
            pool.update(extra)
    assert pool==set(f.world.ids("spell"))


def test_external_preview_and_commit(manager):
    def send(cmd,body,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/"scripts/pliny_agent.py"),cmd,"--campaign",
            manager.active_campaign_id,"--root",str(manager.dm_engine_dir)],text=True,input=json.dumps(body),
            capture_output=True,timeout=30)
        r=json.loads(p.stdout)
        assert r["ok"] is ok,r
        return r.get("result",r)
    initial=manager._repository().path.read_bytes()
    def preview(build):
        return send("read",{"method":"preview_character","args":[build]})
    shown=preview(BUILD)
    assert shown==preview(dict(BUILD,character_race="aegyptii"))
    assert shown["allocation"]["racial_bonuses"]=={"wisdom":2,"constitution":1}
    assert shown["sheet"]["ability_scores"]["wisdom"]==19
    assert shown["sheet"]["wealth"]["coins"]=={}
    assert shown["sheet"]["inventory"]==[{"item_id":"pugio","quantity":1}]
    assert "signum_aquae" not in shown["spell_choices"]["executable"]
    assert manager._repository().path.read_bytes()==initial
    req=dict(turn_key="confirmed",expected_revision=0,operations=[{"method":"confirm_character","args":[BUILD,shown]}])
    changed=deepcopy(req)
    changed["operations"][0]["args"][0]["equipment"]=[]
    send("turn",changed,False)
    row=send("turn",req)["results"][0]
    assert send("turn",req)["already_applied"]
    assert all(row[k]==v for k,v in shown["sheet"].items())
    assert send("read",{"method":"actor","args":[row["character_id"]]})["ac"]==shown["ac"]
    send("turn",dict(req,turn_key="stale",expected_revision=1),False)
    assert manager.get_campaign_snapshot()["revision"]==1


@pytest.mark.parametrize("spells",[
    ["not_a_real_spell"],["custos_lotus"],["ictus_invisibilia"],["magic_missile"],
    ["salus_vulnerantis","cure_wounds"],["cura_iumenti","signum_tempestatis","salus_vulnerantis"],
    ["umbra_nereidis"]])
def test_invalid_spells_never_persist(manager,spells):
    before=manager.get_campaign_snapshot()
    for action in (lambda:manager.preview_character(dict(BUILD,spells=spells)),
                   lambda:manager.create_character(**dict(BUILD,spells=spells))):
        with pytest.raises(ValueError,match="Eligible"):
            action()
        assert manager.get_campaign_snapshot()==before


def test_separate_limits_and_protected_grants():
    f=ActorFactory(ROOT/"data")
    f.player_spell_policy["limits"]["full"]["cantrips"]=1
    with pytest.raises(ValueError,match="cantrips"):
        assess(f,"augeo",None,1,["signum_aquae","ignis_domesticus"],strict=True)
    f.player_spell_policy["grants"]={"augeo":{"circle_of_the_moon":["cura_iumenti"]}}
    assert assess(f,"augeo","circle_of_the_moon",2,[],strict=True)["known"]==["cura_iumenti"]
    assert "umbra_nereidis" in assess(f,"augeo","circle_of_the_sea",4,[])["eligible"]
    assert "umbra_nereidis" not in assess(f,"augeo","circle_of_the_moon",4,[])["eligible"]


def test_legacy_review_correction_and_reversal(manager):
    cid=manager.create_character(**BUILD)["character_id"]
    # Synthetic pre-policy state, including a spent slot and an erroneous action.
    row=manager.active_character
    row["spells"]+=["magic_missile","lost_rite"]
    row["spell_slots"]["1"][0]-=1
    allocation=manager.active_campaign["ability_score_allocation"][cid]
    for k,n in allocation["racial_bonuses"].items():
        row["ability_scores"][k]-=n
    allocation["final_scores"]=deepcopy(row["ability_scores"])
    allocation["racial_bonuses"]={}
    manager.save_campaign()
    before=manager.get_campaign_snapshot()
    review=manager.character_review(cid)
    assert len(review["spells"]["conflicts"])==2 and review["ancestry"]["needs_review"]
    assert "ictus_invisibilia" not in manager.get_mechanical_actor(cid)["actions"]
    assert manager.get_campaign_snapshot()==before
    with pytest.raises(ValueError):
        manager.correct_ancestry(cid,confirmed=False,reason="not approved")
    manager.correct_ancestry(cid,confirmed=True,reason="approved")
    assert not manager.character_review(cid)["ancestry"]["needs_review"]
    manager.correct_ancestry(cid,confirmed=True,reason="undo",undo=True)
    assert manager.get_character_sheet(cid)["ability_scores"]==row["ability_scores"]
    op={"method":"correct_spells","args":[cid,["cure_wounds"]],"kwargs":{"reason":"player choice","confirmed":True}}
    rev=manager.get_campaign_snapshot()["revision"]
    receipt=manager.apply_turn("correction",rev,[op])
    assert manager.apply_turn("correction",rev,[op])["already_applied"]
    assert receipt["results"][0]["before"]==row["spells"]
    actor=manager.get_mechanical_actor(cid)
    assert manager.get_character_sheet(cid)["spells"]==actor["known_spells"]==["salus_vulnerantis"]
    assert "cura_iumenti" not in actor["actions"]
    assert manager.get_character_sheet(cid)["spell_slots"]==row["spell_slots"]
    manager.award_xp("growth",300,"milestone")
    with pytest.raises(ValueError,match="Eligible"):
        manager.apply_level_up("advance",subclass_id="circle_of_the_moon",learn_spells=["ictus_invisibilia"])
    manager.apply_level_up("advance",subclass_id="circle_of_the_moon",learn_spells=["cura_iumenti"])
    assert manager.get_character_sheet(cid)["spell_slots"]["1"]==[2,3]


def test_preview_loadout_and_allocation_boundaries(manager):
    build=dict(BUILD,equipment=["leather_armor","pugio","arcus_simplex"])
    preview=manager.preview_character(build)
    kit={i["item_id"]:i["quantity"] for i in preview["sheet"]["inventory"]}
    assert {"leather_armor","pugio","arcus_simplex"} <= set(kit)
    assert 20 in kit.values()
    row=manager.confirm_character(build,preview)
    assert row["inventory"]==preview["sheet"]["inventory"]
    assert manager.get_mechanical_actor(row["character_id"])["ac"]==preview["ac"]
    scores=deepcopy(BUILD["ability_scores"])
    scores["base_scores"]["luck"]=scores["base_scores"].pop("strength")
    for changes in ({"ability_scores":scores},{"equipment":["not_catalogued"]},
                    {"inventory":[{"item_id":"pugio","quantity":-1}]},
                    {"wealth":{"coins":{"made_up":100}}}):
        with pytest.raises(ValueError):
            manager.preview_character(dict(BUILD,**changes))


def test_advancing_cannot_silently_adopt_a_disputed_selection(manager):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.active_character["spells"] += ["fructus_servare", "salus_vulnerantis"]
    manager.save_campaign()
    manager.award_xp("growth", 300, "milestone")
    before = manager.get_campaign_snapshot()
    assert manager.character_review(pc)["spells"]["conflicts"][0]["index"] == 3
    with pytest.raises(ValueError, match="correct_spells"):
        manager.apply_level_up("moon", subclass_id="circle_of_the_moon")
    assert manager.get_campaign_snapshot() == before
    for choice in manager.advancement(pc)["choices"]:
        assert choice["spells"]["requires_correction"] == ["salus_vulnerantis"]
    manager.correct_spells(pc, BUILD["spells"], confirmed=True, reason="Original player choices")
    manager.apply_level_up("moon", subclass_id="circle_of_the_moon")
    assert manager.get_mechanical_actor(pc)["known_spells"] == BUILD["spells"]


def test_unrelated_legacy_conflict_stays_withheld_during_advancement(manager):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.active_character["spells"].append("lost_rite")
    manager.save_campaign()
    manager.award_xp("growth", 300, "milestone")
    manager.apply_level_up("moon", subclass_id="circle_of_the_moon")
    assert manager.character_review(pc)["spells"]["conflicts"][0]["spell"] == "lost_rite"
    assert manager.get_mechanical_actor(pc)["known_spells"] == BUILD["spells"]


def test_overlevel_spell_remains_disputed_until_player_confirms(manager):
    pc = manager.create_character(**BUILD)["character_id"]
    manager.active_character["spells"].append("frigus_salamandrae")
    manager.save_campaign()
    manager.award_xp("milestones", 900, "milestone")
    manager.apply_level_up("second", subclass_id="circle_of_the_moon")
    option, = manager.advancement(pc)["choices"]
    assert option["spells"]["requires_correction"] == ["frigus_salamandrae"]
    before = manager.get_campaign_snapshot()
    with pytest.raises(ValueError, match="correct_spells"):
        manager.apply_level_up("third", learn_spells=[])
    assert manager.get_campaign_snapshot() == before
    manager.correct_spells(pc, BUILD["spells"], confirmed=True, reason="Remove early entry")
    manager.apply_level_up("third", learn_spells=["frigus_salamandrae"])
    assert "frigus_salamandrae" in manager.get_mechanical_actor(pc)["known_spells"]


def test_advancement_only_offers_spells_with_selection_capacity(manager):
    pc = manager.create_character(**dict(BUILD, character_class="alchemist",
                                        spells=["ignis_domesticus"]))["character_id"]
    manager.award_xp("growth", 300, "milestone")
    for choice in manager.advancement(pc)["choices"]:
        spells = choice["spells"]
        assert "signum_aquae" in spells["eligible"]
        assert "signum_aquae" not in spells["optional_new"]
        assert spells["remaining"]["cantrips"] == 0
        assert spells["remaining"]["leveled"] > 0 and spells["optional_new"]
