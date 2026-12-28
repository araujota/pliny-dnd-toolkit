"""Data invariants, randomized regional coverage, and full manager round trips."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import shutil
import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.actor_factory import ActorFactory, ABILITIES, proficiency
from dm_engine.encounter_director import EncounterDirector
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService
from dm_engine.state import CharacterState
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore
from dm_engine.world_catalog import WorldCatalog
from dm_engine.rules_data import RulesData

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
FACTORY=ActorFactory(DATA)
WORLD=FACTORY.world
RULES=RulesData(rules_version="2.0.0-pliny")
REGIONS=WORLD.ids("region")
CREATURES=WORLD.ids("creature")
CLASS_IDS=WORLD.ids("class")
ALLOC={"method":"standard_array","base_scores":{"strength":15,"dexterity":14,"constitution":13,"intelligence":12,"wisdom":10,"charisma":8}}


def new_campaign(region="italia",level=8,seed=79):
    return {"campaign_id":"test-campaign","settings":{"rules_version":"2.0.0-pliny","starting_region":region,
             "hybrid_species_enabled":True},"game_state":{"master_seed":seed,"current_region":region},
             "characters":{"active_character_id":"hero","roster":[
                 {"character_id":"hero","character_name":"Test Hero","character_class":"miles","character_race":"romani",
                  "character_level":level,"ability_scores":dict(zip(ABILITIES,[18,14,16,10,10,8])),
                  "equipment":["gladius","lorica_hamata","scutum"],"inventory":[],"spells":[]}]}}


def advance_to(d,key,id):
    for n in range(20):
        state=d.encounters[key]["state"]
        current=state["combatants"][state["current_turn_index"]]["character_id"]
        if current==id:return
        d.advance(key,f"advance-{n}-{state['current_round']}-{current}",actor_id=current,round_no=state["current_round"])
    raise AssertionError("Initiative cycle failed")


@pytest.mark.parametrize("cid",CREATURES)
def test_every_creature_has_valid_rank_strength_and_exclusive_loot(cid):
    row=WORLD.lookup("creature",cid); profile=WORLD.creature_profile(cid)
    region=next((r for r in row["region_ids"] if r!="all"),"italia")
    assert profile["strength_rationale"] and profile["rating_status"]
    assert 1<=profile["recommended_party_level_range"][0]<=profile["recommended_party_level_range"][1]<=20
    assert profile["actions"]
    actors=[FACTORY.creature("campaign",region,cid,f"rank-{i}",rank=rank,allow_nonhostile=True)
            for i,rank in enumerate(("lesser","typical","greater"))]
    assert actors[0].hp_max<=actors[1].hp_max<=actors[2].hp_max
    assert actors[0].ac<=actors[1].ac<=actors[2].ac
    assert Fraction(actors[1].profile["challenge_rating"])==Fraction(str(row["mechanical_stats"]["challenge_rating"]))
    assert [Fraction(a.profile["challenge_rating"]) for a in actors]==sorted(Fraction(a.profile["challenge_rating"]) for a in actors)
    for a in actors:
        assert a.hp_current==a.hp_max
        assert all(1<=score<=30 for score in a.ability_scores.to_dict().values())
        assert a.profile["loot_tier"] in {"0-4","5-10","11-16","17-20"}
        assert CharacterState.from_dict(json.loads(json.dumps(a.to_dict()))).to_dict()==a.to_dict()
    exclusive={drop["item_id"] for drop in profile["loot"]["exclusive_drops"]}
    for id in exclusive:
        item=RULES.get_item(id)
        assert item and item.properties["exclusive_creature_id"]==cid
    allowed_mundane=set(json.loads((DATA/"world/loot_tables.json").read_text())["regional_loot_themes"][region]["trade_goods"])
    found=set()
    for seed in range(12):
        gen=LootGenerator(RNGService(seed))
        loot=gen.roll_creature_loot(actors[1],"battle",accessible_remains=True)
        assert loot.to_dict()==LootGenerator(RNGService(seed)).roll_creature_loot(actors[1],"battle",accessible_remains=True).to_dict()
        allowed_ammo={"arrow_bundle_unit"} if any(i.get("form")=="bow" for i in loot.magic_items) else set()
        assert all(i["item_id"] in exclusive|allowed_mundane|allowed_ammo for i in loot.items)
        found.update(i["item_id"] for i in loot.items if i["item_id"] in exclusive)
        if profile["loot"]["policy"]!="carried":
            assert not loot.coins and not loot.gems
            from dm_engine.world_danger import individual_tier
            expected=individual_tier(cid,actors[1].profile["xp"])>=6
            assert len(loot.magic_items)==int(expected)
            assert all(i["item_id"].split("__")[3]==cid for i in loot.magic_items)
            assert all(i["item_id"] in exclusive|allowed_ammo for i in loot.items)
        assert not gen.roll_creature_loot(actors[1],"battle",accessible_remains=False).items
    assert found==exclusive


@pytest.mark.parametrize("region",REGIONS)
def test_regional_generation_probability_budget_and_loot_isolation(region):
    campaign=new_campaign(region=region,level=10)
    d=EncounterDirector(campaign,DATA)
    seen=set();table=json.loads((DATA/"world/loot_tables.json").read_text())["regional_loot_themes"][region]
    candidates={r["creature_id"] for r in WORLD.region_creatures(region)}
    for seed in range(16):
        c=new_campaign(region=region,level=(1,4,8,12)[seed%4],seed=seed)
        director=EncounterDirector(c,DATA)
        result=director.start("road",count=1 if seed%4==0 else 2,difficulty="hard")
        assert result["creature_xp"]<=result["budget"]
        assert result["state"]["campaign_id"]==c["campaign_id"]
        assert result["region_id"]==region
        for id in result["enemy_ids"]:
            actor=director.actor(id);cid=actor.profile["creature_id"];seen.add(cid)
            assert cid in candidates and WORLD.creature_profile(cid)["default_hostile_candidate"]
        assert director.start("road",count=1 if seed%4==0 else 2,difficulty="hard")==result
        # Seeded container rolls both common and high tiers over all regions.
        for container in ("small_chest","large_chest","ruin_cache","hoard_dragon_lair"):
            l=LootGenerator(RNGService(seed)).roll_container_loot(container,region,"test",f"box-{container}",strict_region=True)
            assert all(i["item_id"] in set(table["trade_goods"]) | {f"work_{region}_{suffix}" for suffix in ("guard","knife","ranged")} | {"arrow_bundle_unit","sling_stone_unit"} for i in l.items)
            assert all(i["item_id"] in table["magic_item_ids"] or i["item_id"].startswith(f"gift1__{region}__") for i in l.magic_items)
        l=LootGenerator(RNGService(seed)).roll_enemy_loot(9,region,"test","carried",strict_region=True)
        assert all(i["item_id"] in table["trade_goods"] for i in l.items)
        assert all(i["item_id"] in table["magic_item_ids"] for i in l.magic_items)
    assert seen
    # User-requested explicit location and dungeon content, regional lock.
    site=WORLD.region_bible(region)["location_ids"][1]
    dungeon=d.create_dungeon("site",site,tier=3,rooms=4)
    for id in dungeon["containers"]:
        result=d.dungeon_loot("site",id,"hero",accessible=True)
        assert all(i["item_id"] in set(table["trade_goods"]) | {f"work_{region}_{suffix}" for suffix in ("guard","knife","ranged")} | {"arrow_bundle_unit","sling_stone_unit"} for i in result["loot"]["items"])
        assert all(i["item_id"] in table["magic_item_ids"] or i["item_id"].startswith(f"gift1__{region}__") for i in result["loot"]["magic_items"])
        assert d.dungeon_loot("site",id,"hero",accessible=True)["already_claimed"]


@pytest.mark.parametrize("region",REGIONS)
def test_every_region_supports_deterministic_named_builds(region):
    # All 14 classes can enter this region as an explicit role; default class
    # selection is from the local pool.
    for level in (1,3,5,11,20):
        for cls in CLASS_IDS:
            a=FACTORY.generate_named("c",region,f"{cls}-{level}",seed=79,level=level,class_id=cls)
            b=FACTORY.generate_named("c",region,f"{cls}-{level}",seed=79,level=level,class_id=cls)
            assert a.profile==b.profile and a.id==b.id and a.name==b.name and a.actions==b.actions and a.equipment==b.equipment
            assert a.level==level and a.class_id==cls and a.region_id==region
            assert a.race_id in FACTORY.region_races(region)
            assert (a.subclass_id in WORLD.lookup("subclass",cls)) if level>=min(FACTORY.subclass_unlock(cls,k) for k in WORLD.lookup("subclass",cls)) else a.subclass_id is None
            assert a.hp_max>=level and a.hp_current==a.hp_max and a.proficiency_bonus==proficiency(level)
            assert all(1<=score<=20 for score in a.ability_scores.to_dict().values())
            assert a.actions
            assert all(RULES.get_item(i) for i in a.equipment)
            assert all(RULES.get_spell(id) for id in a.known_spells)
            assert all(0<=v[0]<=v[1] for v in a.spell_slots.values())
            assert CharacterState.from_dict(json.loads(json.dumps(a.to_dict()))).equipment==a.equipment
    a=FACTORY.generate_named("c",region,"random",seed=2,level=8,allow_hybrids=False)
    assert a.class_id in FACTORY.generation["regions"][region]["class_pool"]
    assert a.race_id in FACTORY.region_races(region,False)


def test_all_authored_actions_enter_shared_combat_and_replay_receipts():
    executed=0
    for cid in CREATURES:
        row=WORLD.lookup("creature",cid)
        region=next((r for r in row["region_ids"] if r!="all"),"italia")
        for action_id,spec in row["actions"].items():
            c=new_campaign(region=region,level=20,seed=79)
            # Synthetic durable target lets every attack and save resolve, even
            # the strongest mythic creature, without unrelated death.
            hero=c["characters"]["roster"][0]
            hero["hp_current"]=hero["hp_max"]=1000
            d=EncounterDirector(c,DATA)
            e=d.start("exercise",creature_specs=[{"creature_id":cid}],allow_nonhostile=True)
            id=e["enemy_ids"][0];advance_to(d,"exercise",id)
            receipt=d.action("exercise","action1",id,"hero",action_id,distance_ft=spec["range_ft"])
            assert receipt["hp_after"]<=receipt["hp_before"] and receipt["raw"]>=0
            snapshot=json.loads(json.dumps(c));restored=EncounterDirector(snapshot,DATA)
            assert restored.action("exercise","action1",id,"hero",action_id,distance_ft=spec["range_ft"])["already_applied"]
            assert restored.actor("hero").hp_current==receipt["hp_after"]
            limit=restored.actor(id).attacks_per_turn if spec["resolution"]=="single_attack_roll" else 1
            for n in range(1,limit):
                restored.action("exercise",f"again-{n}",id,"hero",action_id,distance_ft=spec["range_ft"])
            with pytest.raises(ValueError): restored.action("exercise","overflow",id,"hero",action_id,distance_ft=spec["range_ft"])
            executed+=1
    assert executed==sum(len(WORLD.lookup("creature",k)["actions"]) for k in CREATURES)>=365


@pytest.fixture
def manager(tmp_path):
    shutil.copytree(ROOT/"campaigns/templates",tmp_path/"campaigns/templates")
    shutil.copytree(DATA,tmp_path/"data")
    mgr=CampaignModeManager(tmp_path)
    mgr.create_campaign("Combat integration",starting_region="aegyptus",master_seed=21)
    mgr.create_character("Julia","miles","romani",ability_scores=ALLOC,character_level=12,
                         equipment=["gladius","lorica_hamata","scutum"])
    return mgr


def test_manager_end_to_end_named_boss_and_creature_loot(manager):
    pc=manager.active_character_id;cid=manager.active_campaign_id
    npc=manager.generate_named_npc("gatekeeper",level=5,class_id="miles",subclass_id="champion",name="Fictional Gatekeeper")
    assert manager.generate_named_npc("gatekeeper",level=5,class_id="miles",subclass_id="champion",name="Fictional Gatekeeper")==npc
    with pytest.raises(ValueError): manager.generate_named_npc("gatekeeper",level=6,class_id="miles")
    e=manager.start_regional_encounter("gate",named_ids=[npc["id"]],creature_specs=[{"creature_id":"wolf","rank":"lesser"}])
    ids=e["enemy_ids"]
    with pytest.raises(ValueError): manager.claim_enemy_loot("gate",ids[0],accessible_remains=True)
    with pytest.raises(ValueError): manager.set_current_region("italia")
    # Simulate full combat through public manager API, not health editing.
    # A deterministic turn/action key persists across save/reload.
    for step in range(500):
        e=manager.get_mechanical_encounter("gate");s=e["state"]
        if s["status"]=="completed":break
        cur=s["combatants"][s["current_turn_index"]]["character_id"]
        actor=e["actors"][cur]
        if cur==pc:
            target=next(x for x in ids if e["actors"][x]["hp_current"]>0)
            action="gladius";distance=5
        else:
            target=pc;action=next(iter(actor["actions"]));distance=5
        for n in range(actor["attacks_per_turn"] if cur==pc else 1):
            try:
                receipt=manager.resolve_combat_action("gate",f"turn-{step}-{n}",cur,target,action,distance_ft=distance)
                assert manager.resolve_combat_action("gate",f"turn-{step}-{n}",cur,target,action,distance_ft=distance)["already_applied"]
                if receipt["defeated"] or receipt["encounter_status"]=="completed":break
            except ValueError as err:
                if "cannot take" not in str(err): raise
                break
        if step==1:
            manager.exit_mode();manager.enter_mode(cid)
        e=manager.get_mechanical_encounter("gate");s=e["state"]
        if s["status"]=="active":
            manager.advance_combat_turn("gate",f"next-{step}",actor_id=cur,round_no=s["current_round"])
    assert manager.get_mechanical_encounter("gate")["state"]["status"]=="completed"
    assert manager.get_mechanical_actor(pc)["hp_current"]>0
    assert all(manager.get_mechanical_actor(id)["hp_current"]==0 for id in ids)
    for id in ids:
        with pytest.raises(ValueError): manager.claim_enemy_loot("gate",id,accessible_remains=False)
        result=manager.claim_enemy_loot("gate",id,accessible_remains=True)
        if id==npc["id"]: assert {item["item_id"] for item in result["loot"]["items"]}<= {item["item_id"] for item in npc["inventory"]}
        inv=deepcopy(manager.active_character["inventory"])
        manager.exit_mode();manager.enter_mode(cid)
        assert manager.claim_enemy_loot("gate",id,accessible_remains=True)["already_claimed"]
        assert manager.active_character["inventory"]==inv
    assert manager.get_mechanical_actor(npc["id"])["equipment"]==[]
    assert "Named NPC" in manager.get_turn_context()


def test_manager_dungeon_region_lock_and_no_duplicate_claim(manager):
    location=WORLD.region_bible("aegyptus")["location_ids"][1]
    dungeon=manager.create_regional_dungeon("cache",location,tier=4,rooms=2)
    id=next(iter(dungeon["containers"]))
    with pytest.raises(ValueError): manager.claim_container_loot(id,"small_chest")
    with pytest.raises(ValueError): manager.claim_dungeon_loot("cache",id,accessible=False)
    manager.set_current_region("italia")
    with pytest.raises(ValueError): manager.claim_dungeon_loot("cache",id,accessible=True)
    manager.set_current_region("aegyptus")
    loot=manager.claim_dungeon_loot("cache",id,accessible=True)
    inventory=deepcopy(manager.active_character["inventory"])
    cid=manager.active_campaign_id;manager.exit_mode();manager.enter_mode(cid)
    assert manager.claim_dungeon_loot("cache",id,accessible=True)["already_claimed"]
    assert manager.active_character["inventory"]==inventory
    assert loot["region_id"]=="aegyptus"


def test_sqlite_roundtrip_extended_actor(tmp_path):
    es=EventStore(tmp_path/"events.sqlite");store=CampaignStore(tmp_path/"state.sqlite",es)
    campaign=store.create_campaign("c","Test")
    npc=FACTORY.generate_named("c","syria","scribe",seed=7,level=8,class_id="augur")
    campaign.characters[npc.id]=npc
    store.save_campaign(campaign)
    assert store.get_character("c",npc.id).to_dict()==npc.to_dict()
    assert store.load_campaign("c").characters[npc.id].to_dict()==npc.to_dict()
    store.close();es.close()


@pytest.mark.parametrize("class_id,subclass_id",[(cls,sub) for cls in CLASS_IDS for sub in WORLD.lookup("subclass",cls)])
def test_all_42_subclasses_have_real_unlock_and_build(class_id,subclass_id):
    unlock=FACTORY.subclass_unlock(class_id,subclass_id)
    actor=FACTORY.generate_named("c","italia",f"sub-{class_id}-{subclass_id}",seed=71,
                                 level=unlock,class_id=class_id,subclass_id=subclass_id)
    assert actor.subclass_id==subclass_id
    assert actor.profile["ability_priority"]==FACTORY.build_config(class_id,subclass_id)["ability_priority"]
    assert actor.features
    if unlock>1:
        with pytest.raises(ValueError):FACTORY.generate_named("c","italia","bad",seed=1,level=unlock-1,class_id=class_id,subclass_id=subclass_id)


def test_named_boss_spell_slot_is_transactional_and_uses_shared_rules():
    c=new_campaign(region="aegyptus",level=12,seed=9)
    c["characters"]["roster"][0].update(hp_current=1000,hp_max=1000)
    d=EncounterDirector(c,DATA)
    e=d.boss("sorcerer",level=7,class_id="rerum_investigator",subclass_id="school_of_evocation")
    id=e["enemy_ids"][0];boss=d.actor(id)
    assert boss.level==7 and boss.class_id=="rerum_investigator" and boss.subclass_id=="school_of_evocation"
    assert "ignis_orbis" in boss.known_spells and "ignis_orbis" in boss.actions
    advance_to(d,"sorcerer",id)
    slots=boss.spell_slots[3][0]
    receipt=d.action("sorcerer","flame-1",id,"hero","ignis_orbis",distance_ft=60)
    assert "save" in receipt["rolls"]
    assert d.actor(id).spell_slots[3][0]==slots-1
    recovered=EncounterDirector(json.loads(json.dumps(c)),DATA)
    assert recovered.action("sorcerer","flame-1",id,"hero","ignis_orbis",distance_ft=60)["already_applied"]
    assert recovered.actor(id).spell_slots[3][0]==slots-1
    with pytest.raises(ValueError): recovered.action("sorcerer","flame-1",id,"hero","lux_solis",distance_ft=15)
    with pytest.raises(ValueError): recovered.action("sorcerer","flame-2",id,"hero","ignis_orbis",distance_ft=60)
    assert recovered.actor(id).spell_slots[3][0]==slots-1
    # Old slot count cannot be replenished by regenerating the same named key.
    assert recovered.named("sorcerer:boss",level=7,class_id="rerum_investigator",subclass_id="school_of_evocation")["spell_slots"]["3"][0]==slots-1


def test_boss_and_dungeon_entrypoints_and_access_gating(manager):
    boss=manager.start_named_boss_encounter("boss",level=9,class_id="miles",subclass_id="battle_master")
    id=boss["enemy_ids"][0]
    sheet=manager.get_mechanical_actor(id)
    assert sheet["class_id"]=="miles" and sheet["subclass_id"]=="battle_master"
    assert sheet["attacks_per_turn"]==2 and "sweeping_maneuver" in sheet["actions"]
    assert manager.start_named_boss_encounter("boss",level=9,class_id="miles",subclass_id="battle_master")==boss
    manager.finish_mechanical_encounter("boss")
    location=WORLD.region_bible("aegyptus")["location_ids"][1]
    dungeon=manager.create_regional_dungeon("guarded",location,tier=2,rooms=1)
    room=manager.start_dungeon_encounter("guarded",1,count=1)
    assert room["location_id"]==location and room["region_id"]=="aegyptus"
    id=next(iter(dungeon["containers"]))
    with pytest.raises(ValueError): manager.claim_dungeon_loot("guarded",id,accessible=True)
    manager.finish_mechanical_encounter(room["key"])
    assert manager.claim_dungeon_loot("guarded",id,accessible=True)["loot"]["items"]


def test_bad_action_does_not_modify_saved_campaign(manager):
    boss=manager.start_named_boss_encounter("boss",level=5,class_id="miles")
    id=boss["enemy_ids"][0];pc=manager.active_character_id
    snapshot=deepcopy(manager.active_campaign)
    active=boss["state"]["combatants"][boss["state"]["current_turn_index"]]["character_id"]
    other=id if active==pc else pc
    with pytest.raises(ValueError):manager.resolve_combat_action("boss","bad",other,active,"unarmed",distance_ft=5)
    assert manager.active_campaign==snapshot
    with pytest.raises(ValueError):manager.resolve_combat_action("boss","bad",active,other,"nonexistent",distance_ft=1)
    assert manager.active_campaign==snapshot
    with pytest.raises(ValueError):manager.advance_combat_turn("boss","stale",actor_id=active,round_no=88)
    assert manager.active_campaign==snapshot
    manager.advance_combat_turn("boss","good",actor_id=active,round_no=1)
    assert manager.advance_combat_turn("boss","good",actor_id=active,round_no=1)["already_applied"]


def test_phoenix_rebirth_once_and_no_loot_until_actual_defeat():
    c=new_campaign(region="aegyptus",level=20,seed=11)
    d=EncounterDirector(c,DATA)
    e=d.start("ash",creature_specs=[{"creature_id":"phoenix"}]);pid=e["enemy_ids"][0]
    p=d.actor(pid);p.hp_current=1;d._save_actor(p)  # arrange an injured test fixture
    advance_to(d,"ash","hero")
    reborn=False
    for i in range(4):
        result=d.action("ash",f"strike-{i}","hero",pid,"gladius",distance_ft=5)
        if result["reborn"]:
            reborn=True;break
    assert reborn and d.actor(pid).profile["rebirth_used"]
    assert d.actor(pid).hp_current==max(1,d.actor(pid).hp_max//2)
    assert result["defeated"] is False
    with pytest.raises(ValueError):d.enemy_loot("ash",pid,"hero",accessible_remains=True)


def test_archer_ammunition_is_saved_and_spent_only_once():
    c=new_campaign(region="parthia_core",level=10,seed=25)
    d=EncounterDirector(c,DATA)
    npc=d.named("archer",level=7,class_id="sagittarius",subclass_id="hunter")
    id=npc["id"];actor=d.actor(id)
    bow=next(a for a,spec in actor.actions.items() if spec.get("ammo_item_id"))
    ammo=actor.actions[bow]["ammo_item_id"]
    before=next(x["quantity"] for x in actor.inventory if x["item_id"]==ammo)
    d.start("archer",named_ids=[id]);advance_to(d,"archer",id)
    d.action("archer","shot",id,"hero",bow,distance_ft=20)
    assert next(x["quantity"] for x in d.actor(id).inventory if x["item_id"]==ammo)==before-1
    assert d.action("archer","shot",id,"hero",bow,distance_ft=20)["already_applied"]
    assert next(x["quantity"] for x in d.actor(id).inventory if x["item_id"]==ammo)==before-1


def test_critical_typed_subclass_and_hp_absorption():
    # Search deterministic seeds for a natural 19 from a level-3 champion.
    for seed in range(256):
        c=new_campaign(region="italia",level=12,seed=seed)
        c["characters"]["roster"][0].update(hp_current=500,hp_max=500,temp_hp=50)
        d=EncounterDirector(c,DATA)
        npc=d.named("champion",level=3,class_id="miles",subclass_id="champion")
        id=npc["id"];d.start("fight",named_ids=[id]);advance_to(d,"fight",id)
        actor=d.actor(id);action=next(k for k,v in actor.actions.items() if v.get("source")=="weapon")
        result=d.action("fight","attack",id,"hero",action,distance_ft=5)
        if result["rolls"]["attack"]["rolls"][0]["value"]==19:
            assert result["rolls"]["attack"]["outcome"]=="critical_success"
            assert result["hp_after"]==500
            assert result["temp_hp_after"]<50
            break
    else: raise AssertionError("No natural 19 in sample")


def test_auto_count_and_warning_when_available_local_threats_are_inadequate():
    c=new_campaign("serica_trade",level=20)
    d=EncounterDirector(c,DATA)
    e=d.start("road",difficulty="hard")
    assert 1<=len(e["enemy_ids"])<=6 and e["creature_xp"]<=e["budget"]
    if e["estimated_total_xp"]<e["budget"]*.65:
        assert e["difficulty_warning"]
    d.finish("road")
    # An explicitly high-level named boss remains available without inflating
    # every low-CR native creature to implausible levels.
    boss=d.boss("boss",level=19,class_id="miles",subclass_id="champion")
    assert d.actor(boss["enemy_ids"][0]).level==19 and boss["estimated_named_xp"]>0


def test_lore_strength_and_reward_boundaries():
    wolf=WORLD.creature_profile("wolf");serpent=WORLD.creature_profile("serpent_of_tiamat")
    assert Fraction(wolf["challenge_range"][1])<Fraction(serpent["challenge_range"][0])
    assert wolf["stat_ranges"]["hp"][1]<serpent["stat_ranges"]["hp"][0]
    assert WORLD.creature_profile("oracle_of_delphi")["default_hostile_candidate"] is False
    assert WORLD.creature_profile("oracle_of_delphi")["recommended_party_level_range"][1]==2
    assert WORLD.creature_profile("phoenix")["defenses"]["rebirth_fraction"]==.5
    exclusive={i for i in WORLD.ids("item") if WORLD.lookup("item",i).get("exclusive_creature_id")}
    assert len(exclusive)==71
    loot=json.loads((DATA/"world/loot_tables.json").read_text())
    regular={i for r in loot["regional_loot_themes"].values() for i in r["trade_goods"]}
    regular|={i for b in loot["enemy_loot_by_cr"].values() for i in b["items"]["mundane_table"]}
    assert not exclusive&regular


def test_slot_level_maximum_and_temp_hp_effect():
    actor=FACTORY.generate_named("c","aethiopia_kush","priest",seed=2,level=9,class_id="pontifex",subclass_id="life_domain")
    assert "custos_lotus" in actor.actions and actor.actions["custos_lotus"]["resolution"]=="temporary_hp"
    assert actor.spell_slots[4][0]>0
    assert actor.profile["healing_bonus"]==2
    low=FACTORY.generate_named("c","aethiopia_kush","novice",seed=2,level=1,class_id="pontifex",subclass_id="life_domain")
    assert "custos_lotus" not in low.known_spells and 4 not in low.spell_slots
