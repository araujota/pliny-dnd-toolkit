"""Procedural dungeon contract: authored types, bounded topology, frozen state,
all party sizes, delayed rewards, and transactional public entry points."""
from collections import Counter, deque
from copy import deepcopy
import json
import random
from pathlib import Path
import shutil

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.dungeon import SIZE_BANDS, RARITIES, build_graph, distances, load_types
from dm_engine.encounter_director import EncounterDirector
from dm_engine.loot import LootGenerator
from dm_engine.rng import RNGService
from dm_engine.world_catalog import WorldCatalog
from test_regional_combat import new_campaign, ALLOC

DATA=Path(__file__).resolve().parents[1]/"data"
WORLD=WorldCatalog(DATA)
REGIONS=WORLD.ids("region")
TYPES=load_types(DATA)

def campaign(region,level,party_size,seed):
    c=new_campaign(region,level,seed)
    hero=c["characters"]["roster"][0]
    for i in range(1,party_size):
        c["characters"]["roster"].append({**deepcopy(hero),"character_id":f"hero-{i}","character_name":f"Other {i}"})
    return c,[p["character_id"] for p in c["characters"]["roster"]]

def test_thousands_of_bounded_linked_cell_graphs():
    for size,(lo,hi) in SIZE_BANDS.items():
        for n in range(lo,hi+1):
            for seed in range(128):
                graph,far=build_graph(n,size,random.Random(seed))
                assert len(graph)==n and len(graph["1"])==len(graph[far])==1
                assert len(distances(graph,"1"))==n and max(distances(graph,"1").values())<=7
                assert all(1<=len(v)<=3 and len(v)==len(set(v)) and k not in v for k,v in graph.items())
                assert all(a in graph[b] for a,edges in graph.items() for b in edges)
                assert sum(map(len,graph.values())) in (2*(n-1), 2*n)
                assert 2 <= sum(len(v)==1 for v in graph.values()) <= 4
                assert far==max((k for k,v in graph.items() if len(v)==1 and k!="1"),key=lambda n:(distances(graph,"1")[n],int(n)))
                assert build_graph(n,size,random.Random(seed))==(graph,far)

@pytest.mark.parametrize("region",REGIONS)
@pytest.mark.parametrize("size,level,party_size",[("small",1,1),("medium",7,3),("large",20,6),("large",4,2)])
def test_each_region_thematic_content_budget_and_no_prerolled_chest(region,size,level,party_size):
    c,ids=campaign(region,level,party_size,79)
    d=EncounterDirector(c,DATA); service=d.dungeon()
    assert len(service.available_types())==23
    assert not d.dungeons and not d.actors
    typ=region+"_dungeon"
    row=service.generate("map",type_id=typ,size=size,player_ids=ids)
    assert service.generate("map",type_id=typ,size=size,player_ids=ids)==row
    assert row["region_id"]==region and row["type_id"]==typ and row["name"]
    assert row["party_ids"]==ids and row["party_levels"]=={p:level for p in ids}
    assert SIZE_BANDS[size][0]<=row["cell_count"]<=SIZE_BANDS[size][1]
    assert len(row["cells"])==row["cell_count"] and len(row["containers"])<=6
    assert any(cell["kind"]=="cache" for cell in row["cells"].values())
    assert not row["cells"]["1"]["enemy_ids"] and not row["cells"]["1"]["container_ids"]
    assert sum(bool(x["enemy_ids"]) for x in row["cells"].values())<=8
    if size=="large":
        assert row["boss_cell"] and row["cells"][row["boss_cell"]]["container_ids"]
    expected = int(row["boss_cell"] is not None)
    assert sum(c["kind"]=="boss" for c in row["cells"].values())==expected
    assert sum(a["boss"] for c in row["cells"].values() for a in c["planned_enemies"])==expected
    if expected:
        boss=row["cells"][row["boss_cell"]]
        assert boss["depth"]==max(c["depth"] for c in row["cells"].values())
        assert len(boss["links"])==1 and boss["kind"]=="boss"
        leader=boss["planned_enemies"][0]
        assert leader["boss"]
        if leader["kind"]!="named":
            assert boss["danger_tier"]==7 and len(boss["planned_enemies"])==1
            assert d.actor(leader["id"]).profile["combat_traits"]["part"]
    all_ids=[]
    for cid,cell in row["cells"].items():
        assert cell["label"]==TYPES[typ]["room_labels"][cell["kind"]]
        assert not cell["visited"] and cell["visits"]==0
        assert len(cell["enemy_ids"])<=6 and len(cell["container_ids"])<=1
        assert cell["estimated_xp"]==sum(s["xp"] for s in cell["planned_enemies"])
        assert cell["estimated_xp"]<=cell["budget"]
        assert cell["budget_warning"]==bool(cell["enemy_ids"] and cell["estimated_xp"]<.60*cell["budget"])
        all_ids.extend(cell["enemy_ids"])
        for enemy in cell["planned_enemies"]:
            actor=d.actor(enemy["id"])
            assert actor.region_id==region and actor.profile["dungeon_cell"]==cid
            assert actor.hp_max==enemy["hp"] and actor.ac==enemy["ac"]
            assert actor.hp_current==actor.hp_max
            if enemy["kind"]=="creature":
                assert enemy["creature_id"] in TYPES[typ]["creature_ids"]
                assert WORLD.creature_profile(enemy["creature_id"])["default_hostile_candidate"]
            else:
                assert actor.class_id in TYPES[typ]["npc_classes"]
                assert actor.race_id in d.factory.region_races(region)
        for bid in cell["container_ids"]:
            box=row["containers"][bid]
            assert box["cell_id"]==cid and box["receipt"] is None
            assert "loot" not in box and "item_id" not in box
            assert box["rarity"] in RARITIES
            max_index=(2,2,3,3,4,4,5)[cell["danger_tier"]-1]
            assert RARITIES.index(box["rarity"])<=max_index
            if box["rarity"]!="mundane":
                assert region in d.world._read("rules/workshops.json")
            loot=LootGenerator(RNGService(d.seed)).roll_container_loot(box["type"],region,"dungeon-v2:map",bid,strict_region=True,planned_rarity=box["rarity"])
            assert [i["rarity"] for i in loot.magic_items]==([] if box["rarity"]=="mundane" else [box["rarity"]])
            theme=d.loot._get_region_theme(region)
            assert all(i["item_id"] in set(theme["trade_goods"]) | {f"work_{region}_{suffix}" for suffix in ("guard","knife","ranged")} | {"arrow_bundle_unit","sling_stone_unit"} for i in loot.items)
            assert all(i["item_id"] in theme["magic_item_ids"] or i["item_id"].startswith(f"gift1__{region}__") for i in loot.magic_items)
    assert len(set(all_ids))==len(all_ids)==len(d.actors)
    assert EncounterDirector(json.loads(json.dumps(c)),DATA).dungeon().sheet("map")["cells"]==row["cells"]

@pytest.mark.parametrize("region",REGIONS)
def test_common_types_in_every_region(region):
    c,ids=campaign(region,3,2,1)
    d=EncounterDirector(c,DATA)
    for typ in ("bandit_hideout","abandoned_storehouse","natural_cavern","border_redoubt"):
        a=d.dungeon().generate(typ,type_id=typ,size="small",player_ids=ids)
        for cell in a["cells"].values():
            for enemy in cell["planned_enemies"]:
                assert d.actor(enemy["id"]).region_id==region
                if TYPES[typ]["population"]=="human": assert enemy["kind"]=="named"
    assert len(d.dungeons)==4

def test_legacy_miss_survives_direct_entry_and_replay():
    c,ids=campaign("italia",2,1,79)
    c["game_state"]["dungeon_discoveries"]={"temple":{"discovered":False,"roll":15}}
    d=EncounterDirector(c,DATA)
    assert not d.dungeons
    svc=d.dungeon()
    assert not hasattr(svc,"discover")
    site=svc.generate("temple",place_type="temple",player_ids=ids)
    restored=EncounterDirector(json.loads(json.dumps(c)),DATA).dungeon()
    assert restored.generate("temple",place_type="temple",player_ids=ids)==site
    assert restored.gs["dungeon_discoveries"]["temple"]["roll"]==15
    for kw in [dict(place_type="house"),dict(place_type="temple",type_id="temple"),dict(place_type="bogus")]:
        with pytest.raises(ValueError):
            svc.generate("temple" if kw.get("place_type")=="house" else "other",player_ids=ids,**kw)
    assert len(d.dungeons)==1

def test_seed_variation_and_party_independence():
    rows=[]
    for level,party in ((1,1),(5,1),(5,4),(20,4)):
        c,ids=campaign("italia",level,party,21);d=EncounterDirector(c,DATA)
        a=d.dungeon().generate("same",size="large",type_id="italia_dungeon",player_ids=ids)
        rows.append((sum(x["estimated_xp"] for x in a["cells"].values()),sum(len(x["enemy_ids"]) for x in a["cells"].values())))
    assert len(set(rows))==1
    c,ids=campaign("italia",5,3,24);d=EncounterDirector(c,DATA);svc=d.dungeon()
    a=svc.generate("same",player_ids=ids);b=svc.generate("other",player_ids=ids)
    assert a["name"]!=b["name"]
    assert not set(a["containers"])&set(b["containers"])
    assert not {i for cell in a["cells"].values() for i in cell["enemy_ids"]}&{i for cell in b["cells"].values() for i in cell["enemy_ids"]}
    with pytest.raises(ValueError):svc.generate("same",size="large",player_ids=ids)
    with pytest.raises(ValueError):svc.generate("foreign",type_id="aegyptus_dungeon")
    with pytest.raises(ValueError):svc.generate("foreign-location",location_id="meroe")

def path_to(row,source,target):
    q=deque([(source,[])])
    seen={source}
    while q:
        cell,steps=q.popleft()
        if cell==target:return steps
        for n in row["cells"][cell]["links"]:
            if n not in seen:
                seen.add(n);q.append((n,steps+[n]))
    raise AssertionError("unreachable")

@pytest.fixture
def mgr(tmp_path):
    shutil.copytree(DATA,tmp_path/"data")
    shutil.copytree(DATA.parent/"campaigns/templates",tmp_path/"campaigns/templates")
    m=CampaignModeManager(tmp_path);m.create_campaign("Dungeon",starting_region="aethiopia_kush",master_seed=79)
    ids=[]
    for i in range(3):
        row=m.create_character(f"PC {i}","miles","romani",ability_scores=ALLOC,character_level=8,
             equipment=["gladius","lorica_hamata","scutum"])
        ids.append(row["character_id"])
    return m,ids

def fight_manager(m,key,pass_enemies=True):
    # Real damage/turns through the public API, enemy turns may pass in this
    # deterministic integration test. Stress script uses both sides' actions.
    for n in range(600):
        e=m.get_mechanical_encounter(key);s=e["state"]
        if s["status"]=="completed":return e
        cur=s["combatants"][s["current_turn_index"]]["character_id"];actor=e["actors"][cur]
        if cur in e["party_ids"] or not pass_enemies:
            opponents=e["enemy_ids"] if cur in e["party_ids"] else e["party_ids"]
            target=next(i for i in opponents if e["actors"][i]["hp_current"]>0)
            actions=[k for k,v in actor["actions"].items() if v["resolution"]=="single_attack_roll" and v["range_ft"]>=5]
            for act in actions:
                try:
                    m.resolve_combat_action(key,f"a:{n}:{s['current_round']}:{cur}",cur,target,act,distance_ft=5)
                    break
                except ValueError:continue
        after=m.get_mechanical_encounter(key)["state"]
        if after["status"]=="active":
            m.advance_combat_turn(key,f"t:{n}:{after['current_round']}:{cur}",actor_id=cur,round_no=after["current_round"])
    raise AssertionError("combat did not complete")

def test_manager_navigation_retreat_resume_reload_loot_and_narration(mgr):
    m,ids=mgr;cid=m.active_campaign_id
    d=m.generate_dungeon("granary",type_id="aethiopia_kush_dungeon",size="small",player_ids=ids,location_id="meroe")
    assert d["anchor"]["relationship"].startswith("nearby fictional")
    assert not m.active_campaign["game_state"].get("active_dungeon")
    box=next(iter(d["containers"]))
    with pytest.raises(ValueError):m.claim_dungeon_loot("granary",box,accessible=True)
    m.enter_dungeon("granary")
    assert m.get_dungeon_room()["current_cell"]["id"]=="1"
    assert "Ground-truth links" in m.get_turn_context(budget_tokens=100)
    assert "Active dungeon" in m.get_turn_context()
    before=deepcopy(m.active_campaign)
    with pytest.raises(ValueError):m.set_current_region("italia")
    with pytest.raises(ValueError):m.get_turn_context(region_id="italia")
    with pytest.raises(ValueError):m.move_dungeon("teleport","999")
    with pytest.raises(ValueError):m.claim_container_loot("invented-chest","small_chest")
    with pytest.raises(ValueError):m.start_regional_encounter("invented")
    with pytest.raises(ValueError):m.generate_dungeon("invented")
    with pytest.raises(ValueError):m.claim_dungeon_loot("granary",box,accessible=True)
    assert m.active_campaign==before
    # Traverse to closest enemy through quiet cells.
    guard=min((c for c in d["cells"].values() if c["enemy_ids"]),key=lambda c:len(path_to(d,"1",c["id"])))
    steps=path_to(d,"1",guard["id"])
    for j,to in enumerate(steps):
        res=m.move_dungeon(f"walk{j}",to)
        assert res["destination"]==to
        assert m.move_dungeon(f"walk{j}",to)["already_applied"]
    cell=m.get_dungeon_room()["current_cell"]
    assert cell["id"]==guard["id"] and cell["enemy_ids"]==guard["enemy_ids"]
    assert all(a["id"] in m.get_turn_context() for a in cell["planned_enemies"])
    with pytest.raises(ValueError):m.leave_dungeon()
    with pytest.raises(ValueError):m.start_dungeon_encounter("granary",int(cell["id"]),count=len(cell["enemy_ids"])+1)
    encounter=m.start_dungeon_encounter("granary",int(cell["id"]));key=encounter["key"]
    assert encounter["enemy_ids"]==cell["enemy_ids"]
    with pytest.raises(ValueError):m.move_dungeon("during-combat",m.get_dungeon_room()["retreat_to"])
    # At least one actual action before retreat, preserving actor state.
    s=encounter["state"];cur=s["combatants"][s["current_turn_index"]]["character_id"]
    actor=m.get_mechanical_actor(cur)
    target=next(iter(encounter["enemy_ids"] if cur in ids else ids))
    aid=next(k for k,v in actor["actions"].items() if v["resolution"]=="single_attack_roll" and v["range_ft"]>=5)
    m.resolve_combat_action(key,"before-retreat",cur,target,aid,distance_ft=5)
    before_hp={i:m.get_mechanical_actor(i)["hp_current"] for i in ids+cell["enemy_ids"]}
    m.finish_mechanical_encounter(key)
    assert m.get_mechanical_encounter(key)["state"]["status"]=="suspended"
    retreat=m.get_dungeon_room()["retreat_to"]
    m.move_dungeon("retreat",retreat)
    m.exit_mode();m.enter_mode(cid)
    assert m.get_dungeon_room()["current_cell"]["id"]==retreat
    m.move_dungeon("reenter",cell["id"])
    assert m.get_dungeon_room()["current_cell"]["status"]=="retreated"
    assert m.start_dungeon_encounter("granary",int(cell["id"]))["state"]["status"]=="active"
    assert {i:m.get_mechanical_actor(i)["hp_current"] for i in before_hp}==before_hp
    assert m.resolve_combat_action(key,"before-retreat",cur,target,aid,distance_ft=5)["already_applied"]
    result=fight_manager(m,key)
    assert all(m.get_mechanical_actor(i)["hp_current"]==0 for i in cell["enemy_ids"])
    assert m.get_dungeon_room()["current_cell"]["status"]=="cleared"
    assert m.start_dungeon_encounter("granary",int(cell["id"]))["state"]["status"]=="completed"
    # Exact graph cannot be altered by combat/narrative.
    m.note_dungeon("local-event","The keeper's record was recovered.")
    assert m.note_dungeon("local-event","The keeper's record was recovered.")["cell_id"]==cell["id"]
    # Reach a registered cache, fighting through any blockers.
    target_cell=d["containers"][box]["cell_id"]
    for j,to in enumerate(path_to(d,cell["id"],target_cell)):
        m.move_dungeon(f"treasure-walk{j}",to)
        here=m.get_dungeon_room()["current_cell"]
        if here["status"]=="unresolved":
            e=m.start_dungeon_encounter("granary",int(to))
            fight_manager(m,e["key"])
    if m.get_dungeon_room()["current_cell"]["status"]=="unresolved":
        e=m.start_dungeon_encounter("granary",int(target_cell));fight_manager(m,e["key"])
    with pytest.raises(ValueError):m.claim_dungeon_loot("granary",box,accessible=False)
    loot=m.claim_dungeon_loot("granary",box,accessible=True,recipient_id=ids[0])
    assert loot["rarity"]==d["containers"][box]["rarity"]
    inv=deepcopy(m.get_mechanical_actor(ids[0])["inventory"])
    m.exit_mode();m.enter_mode(cid)
    assert m.claim_dungeon_loot("granary",box,accessible=True,recipient_id=ids[0])["already_claimed"]
    assert m.get_mechanical_actor(ids[0])["inventory"]==inv
    current=m.get_dungeon_map("granary")
    assert current["cells"][cell["id"]]["notes"]==["The keeper's record was recovered."]
    assert {k:v["links"] for k,v in current["cells"].items()}=={k:v["links"] for k,v in d["cells"].items()}
    # Exit must follow links, even after reload; no fresh enemies or chest.
    for j,to in enumerate(path_to(d,target_cell,"1")):
        m.move_dungeon(f"exit-walk{j}",to)
        here=m.get_dungeon_room()["current_cell"]
        if here["status"]=="unresolved":
            e=m.start_dungeon_encounter("granary",int(to));fight_manager(m,e["key"])
    assert m.leave_dungeon()["exited"]
    assert "Active dungeon:" not in m.get_turn_context()
    m.enter_dungeon("granary")
    assert m.get_dungeon_map("granary")["containers"][box]["receipt"] is not None
    assert m.get_dungeon_map("granary")["entry_count"]==2

def test_random_size_and_boss_rates_and_no_duplicate_names():
    c,ids=campaign("italia",3,1,123);d=EncounterDirector(c,DATA);svc=d.dungeon()
    sizes=Counter();bosses=Counter();local=0;names=set()
    for i in range(180):
        row=svc.generate(f"opportunity-{i}",player_ids=ids)
        sizes[row["size"]]+=1
        bosses[row["size"]]+=bool(row["boss_cell"])
        local+=row["type_id"]=="italia_dungeon"
        assert row["name"] not in names
        names.add(row["name"])
        assert row["size"]==("small" if row["size_roll"]<=11 else "medium" if row["size_roll"]<=17 else "large")
    assert .42<sizes["small"]/180<.68
    assert .15<sizes["medium"]/180<.44
    assert .07<sizes["large"]/180<.24
    assert bosses["large"] == sizes["large"]
    for size in ("small","medium"):
        assert 0 < bosses[size] < sizes[size]
    assert .52<local/180<.79

def test_rest_spends_dice_and_preserves_dungeon_state_and_partial_party():
    c,ids=campaign("italia",5,3,15);d=EncounterDirector(c,DATA);svc=d.dungeon()
    row=svc.generate("rest",type_id="bandit_hideout",size="small",player_ids=ids)
    svc.enter("rest")
    before_map=deepcopy(row["cells"])
    hero=d.actor(ids[0]);hero.hp_current=1;d._save_actor(hero)
    down=d.actor(ids[1]);down.hp_current=0;d._save_actor(down)
    c["game_state"]["game_time"]={"day_of_week":"Friday","hour":24,"season":"summer"}
    initial=deepcopy(d.actor(ids[0]).to_dict())
    with pytest.raises(ValueError):svc.rest("rest","bad",hit_dice={ids[0]:6})
    assert d.actor(ids[0]).to_dict()==initial
    receipt=svc.rest("rest","recovery",hit_dice={ids[0]:2})
    assert d.actor(ids[0]).hit_dice_current==3
    assert d.actor(ids[1]).hp_current==0
    assert svc.rest("rest","recovery",hit_dice={ids[0]:2})["already_applied"]
    assert c["game_state"]["game_time"]["hour"]==1 and c["game_state"]["game_time"]["day_of_week"]=="Saturday"
    with pytest.raises(ValueError):svc.rest("rest","recovery",hit_dice={ids[0]:1})
    with pytest.raises(ValueError):svc.rest("rest","camp",kind="long")
    cell=next(iter(row["cells"]["1"]["links"]))
    svc.move("out",cell)
    if row["cells"][cell]["enemy_ids"]:
        with pytest.raises(ValueError):svc.rest("rest","hostile")
        e=svc.fight("rest",int(cell))
        member=next(a for a in e["state"]["combatants"] if a["character_id"]==ids[1])
        assert member["is_defeated"]
        svc.retreat(d.encounters[e["key"]])
    svc.move("back","1");svc.exit()
    camp=svc.rest("rest","camp",kind="long")
    assert camp["hours"]==8 and d.actor(ids[0]).hp_current==d.actor(ids[0]).hp_max
    assert d.actor(ids[0]).hit_dice_current==5 and d.actor(ids[1]).hp_current==0
    assert svc.rest("rest","camp",kind="long")["already_applied"]
    with pytest.raises(ValueError):svc.rest("rest","camp2",kind="long")
    assert c["game_state"]["dungeon_rest_hours"]==9
    assert {k:v["enemy_ids"] for k,v in svc.sheet("rest")["cells"].items()}=={k:v["enemy_ids"] for k,v in before_map.items()}
    assert {k:v["links"] for k,v in svc.sheet("rest")["cells"].items()}=={k:v["links"] for k,v in before_map.items()}
    assert all(b["receipt"] is None for b in svc.sheet("rest")["containers"].values())
    assert "unarmed" in d.actor(ids[0]).actions

def test_catalog_types_and_protected_world_anchor():
    assert len(WORLD.ids("dungeon_type"))==54
    for region in REGIONS:
        rows=WORLD.regional_content(region,"dungeon_type")
        assert len(rows)==23 and any(row["id"]==region+"_dungeon" for row in rows)
    c,ids=campaign("serica_trade",6,3,79);d=EncounterDirector(c,DATA)
    row=d.dungeon().generate("han",type_id="serica_trade_dungeon",size="large",player_ids=ids,location_id="han_western_routes")
    assert row["anchor"]["id"]=="han_western_routes"
    assert "fictional" in row["evidence_note"].lower()
    assert not any(e["creature_id"] in {"phoenix","phoenix_ash_hatchling"} for cell in row["cells"].values() for e in cell["planned_enemies"])

def test_generation_split_save_chest_order_and_unrelated_rng():
    c,ids=campaign("italia",6,3,79);d=EncounterDirector(c,DATA);svc=d.dungeon()
    key="12"
    row=svc.generate(key,size="large",player_ids=ids)
    assert svc.generate(key,size="large",player_ids=ids)==row
    safe=[b for b in row["containers"].values() if all(not row["cells"][n]["enemy_ids"] for n in path_to(row,"1",b["cell_id"]))]
    assert len(safe)>=2
    boxes=safe[:2]
    assert all(b["receipt"] is None and "loot" not in b for b in boxes)
    initial=json.dumps(c)
    def play(order,extra):
        d=EncounterDirector(json.loads(initial),DATA)
        svc=d.dungeon(); svc.enter(key)
        results={};index=0
        for box in order:
            for n in path_to(row,svc.look()["current_cell"]["id"],box["cell_id"]):
                index+=1;svc.move(f"move-{index}",n)
            before=deepcopy(d._pc(ids[0]))
            receipt=svc.claim(key,box["id"],ids[0],accessible=True)
            results[box["id"]]=receipt["loot"]
            after=deepcopy(d._pc(ids[0]))
            assert after!=before
            d=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA);svc=d.dungeon()
            assert svc.claim(key,box["id"],ids[0],accessible=True)["already_claimed"]
            assert d._pc(ids[0])==after
            if extra:
                for n in path_to(row,svc.look()["current_cell"]["id"],"1"):
                    index+=1;svc.move(f"move-{index}",n)
                svc.exit()
                d.loot.roll_container_loot("small_chest","italia","other-opportunity","unrelated",strict_region=True)
                d=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA);svc=d.dungeon()
                svc.enter(key)
        assert {k:v["links"] for k,v in svc.sheet(key)["cells"].items()}=={k:v["links"] for k,v in row["cells"].items()}
        assert len(d.dungeons)==1
        pc=d._pc(ids[0])
        return results,pc["wealth"]["coins"],Counter({x["item_id"]:x["quantity"] for x in pc["inventory"]})
    assert play(boxes,False)==play(list(reversed(boxes)),True)

def test_dungeon_difficulty_and_determinism_across_fresh_campaigns():
    def gen(difficulty):
        c,ids=campaign("italia",9,3,79)
        d=EncounterDirector(c,DATA);row=d.dungeon().generate("test",type_id="italia_dungeon",size="large",player_ids=ids,difficulty=difficulty)
        return row
    a=gen("standard");b=gen("standard");hard=gen("hard");easy=gen("easy")
    assert a==b
    assert {k:v["links"] for k,v in a["cells"].items()}=={k:v["links"] for k,v in hard["cells"].items()}
    assert sum(c["budget"] for c in easy["cells"].values())<sum(c["budget"] for c in a["cells"].values())<sum(c["budget"] for c in hard["cells"].values())

def test_transactional_generation_and_chest_claim_rollback(mgr,monkeypatch):
    import campaign_mode_manager as manager_module
    m,ids=mgr
    file=m.campaigns_dir / f"{m.active_campaign_id}.json"
    old_bytes=file.read_bytes();old=deepcopy(m.active_campaign)
    def fail_replace(*args): raise OSError("injected publication failure")
    with monkeypatch.context() as patch:
        patch.setattr(manager_module.os,"replace",fail_replace)
        with pytest.raises(OSError):m.generate_dungeon("atomic",size="medium",player_ids=ids)
    assert file.read_bytes()==old_bytes and m.active_campaign==old
    assert not list(m.campaigns_dir.glob(".campaign-*"))
    for n in range(20):
        key=f"atomic-{n}"
        row=m.create_regional_dungeon(key,location_id="meroe",size="medium",type_id="aethiopia_kush_dungeon",player_ids=ids)
        assert row["schema_version"]==2
        safe=[b for b in row["containers"].values() if all(not row["cells"][n]["enemy_ids"] for n in path_to(row,"1",b["cell_id"]))]
        if safe:break
    assert safe
    box=safe[0]
    m.enter_dungeon(key)
    for j,cell in enumerate(path_to(row,"1",box["cell_id"])):
        m.move_dungeon(f"walk{j}",cell)
    old_bytes=file.read_bytes();old=deepcopy(m.active_campaign)
    with monkeypatch.context() as patch:
        patch.setattr(manager_module.os,"replace",fail_replace)
        with pytest.raises(OSError):m.claim_dungeon_loot(key,box["id"],accessible=True,recipient_id=ids[0])
    assert file.read_bytes()==old_bytes and m.active_campaign==old
    assert m.get_dungeon_map(key)["containers"][box["id"]]["receipt"] is None
    r=m.claim_dungeon_loot(key,box["id"],accessible=True,recipient_id=ids[0])
    assert r["loot"] and not r["already_claimed"]
    assert m.claim_dungeon_loot(key,box["id"],accessible=True,recipient_id=ids[0])["already_claimed"]


def test_room_memory_across_visits_and_fresh_session(mgr, tmp_path):
    m, ids = mgr
    cid = m.active_campaign_id
    d = m.generate_dungeon("well", size="small", player_ids=ids)
    m.enter_dungeon("well")
    marks = ["indigo knot", "chalk fish", "wax bead", "split reed"]
    for i, mark in enumerate(marks):
        m.note_dungeon(f"mark{i}", mark)
    second = d["cells"]["1"]["links"][0]
    m.move_dungeon("outward", second)
    m.note_dungeon("warning", "ochre handprint")
    m.move_dungeon("back", "1")
    m.leave_dungeon()
    fresh = CampaignModeManager(tmp_path)
    fresh.enter_mode(cid, select=False)
    assert "Active dungeon:" not in fresh.get_turn_context()
    fresh.enter_dungeon("well")
    cell = fresh.get_dungeon_room()["current_cell"]
    assert cell["notes"] == marks and cell["visits"] == 3
    context = fresh.get_turn_context()
    assert all(mark in context for mark in marks[1:])
    assert "indigo knot" not in context and "ochre handprint" not in context
    saved = fresh.get_dungeon_map("well")
    assert saved["cells"][second]["notes"] == ["ochre handprint"]
    assert saved["move_receipts"]["back"]["from"] == second
    fresh.move_dungeon("again", second)
    assert "ochre handprint" in fresh.get_turn_context()


@pytest.mark.parametrize("region", REGIONS)
def test_every_architecture_in_each_region(region):
    plans = {t["place_type"]:t for t in TYPES.values() if "place_type" in t}
    assert len(plans) == 22
    local = TYPES[region + "_dungeon"]
    for place, plan in plans.items():
        c, ids = campaign(region, 3, 2, 79)
        svc = EncounterDirector(c, DATA).dungeon()
        site = svc.generate(place, place_type=place, size="small", player_ids=ids)
        assert site["type_id"] == plan["id"] and site["place_type"] == place
        assert site["region_id"] == region and site["party_ids"] == ids
        assert set(local["source_refs"]) <= set(site["source_refs"])
        assert svc.enter(place)["current_cell"]["detail"] in plan["thresholds"]
        assert site["cells"]["1"]["detail"] in svc.context()
        assert sum(cell["detail"] == local["local_detail"] for cell in site["cells"].values()) == 1
        labels = plan["room_labels"]
        if local["regional_plan"]["place_type"] == place:
            labels = {**labels, **local["regional_plan"]["labels"]}
        rooms = list(site["cells"].values())
        assert sum(r["kind"] == "boss" for r in rooms) == int(bool(site["boss_cell"]))
        if site["boss_cell"]:
            assert site["cells"][site["boss_cell"]]["depth"] == max(r["depth"] for r in rooms)
        assert sum(r["room_rarity"] == "legendary" for r in rooms) <= 1
        assert any(r["kind"] == "cache" for r in rooms)
        for r in rooms:
            assert r["label"] == labels[r["kind"]]
            assert r["estimated_xp"] <= r["budget"]
            assert r["variant"] == plan.get(r["room_rarity"] + "_room")
            if r["room_rarity"] == "legendary":
                assert r["enemy_ids"] and r["detail"] == plan["legendary_scene"]
                box = site["containers"][r["container_ids"][0]]
                assert box["receipt"] is None and box["richness"] == (3 if r["danger_tier"] <= 2 else 4)
                assert RARITIES.index(box["rarity"]) <= (2,2,3,3,4,4,5)[r["danger_tier"]-1]


def test_room_distribution_and_uniqueness():
    from dm_engine.dungeon import room_tiers
    rng = random.Random(495)
    counts = Counter()
    for _ in range(20000):
        values = room_tiers(["1","2","3","4"], {"2","4"}, rng, "small")
        assert values["1"] == "common" and values["3"] != "legendary"
        assert list(values.values()).count("legendary") <= 1
        counts[values["2"]] += 1
    for tier, p in dict(common=.70, uncommon=.18, rare=.10, legendary=.02).items():
        assert abs(counts[tier]/20000-p) < .012


def test_legendary_combat_and_sealed_reward(mgr, tmp_path):
    m, ids = mgr
    cid = m.active_campaign_id
    site = m.generate_dungeon("37", danger_tier=1, place_type="temple", size="small", difficulty="easy", player_ids=ids)
    m.enter_dungeon("37")
    m.move_dungeon("inner","2")
    room = m.get_dungeon_room()["current_cell"]
    assert room["room_rarity"] == "legendary"
    assert room["variant"] == "Sanctuary of the Returning Voice"
    assert room["detail"] in m.get_turn_context()
    box = site["containers"][room["container_ids"][0]]
    assert box["richness"] == 3 and box["rarity"] == "uncommon"
    with pytest.raises(ValueError, match="enemies"):
        m.claim_dungeon_loot("37", box["id"], accessible=True, recipient_id=ids[0])
    encounter = m.start_dungeon_encounter("37", 2)
    fight_manager(m, encounter["key"])
    reward = m.claim_dungeon_loot("37", box["id"], accessible=True, recipient_id=ids[0])
    assert reward["loot"]["magic_items"][0]["rarity"] == box["rarity"]
    fresh = CampaignModeManager(tmp_path)
    fresh.enter_mode(cid, select=False)
    assert fresh.get_dungeon_room()["current_cell"]["status"] == "cleared"
    assert fresh.claim_dungeon_loot("37",box["id"],accessible=True,recipient_id=ids[0])["already_claimed"]


@pytest.mark.parametrize("profile", ["axis", "court", "gallery", "stairs"])
def test_architectural_profiles_stay_bounded(profile):
    for size, (lo, hi) in SIZE_BANDS.items():
        for count in range(lo, hi+1):
            for seed in range(96):
                graph, far = build_graph(count, size, random.Random(seed), profile)
                assert len(graph["1"]) == len(graph[far]) == 1
                assert len(distances(graph, "1")) == count
                assert max(distances(graph, "1").values()) <= 7
                assert all(1 <= len(links) <= 3 for links in graph.values())
                assert all(n in graph[m] for n in graph for m in graph[n])
                loops = sum(map(len, graph.values()))//2 - count + 1
                assert loops in (0,1)
                assert 1 <= sum(len(v)==3 for v in graph.values()) <= 4
                assert distances(graph,"1")[far] == max(distances(graph,"1").values())


def test_entry_families_are_distinct_and_replayable():
    names, scenes = set(), set()
    for place in ("house","temple","mine","cellar","tower"):
        plan = TYPES[place]
        assert names.isdisjoint(plan["name_fragments"])
        assert scenes.isdisjoint(plan["thresholds"])
        names.update(plan["name_fragments"])
        scenes.update(plan["thresholds"])
    assert TYPES["italia_dungeon"]["regional_plan"]["labels"]["entry"] == "Vestibule"
    assert TYPES["hispania_tarraconensis_dungeon"]["regional_plan"]["labels"]["entry"] == "Sluice Gate"


def test_old_site_without_room_flavor_can_resume():
    c, ids = campaign("italia", 6, 2, 79)
    svc = EncounterDirector(c, DATA).dungeon()
    svc.generate("old", type_id="italia_dungeon", player_ids=ids)
    site = svc.dungeons["old"]
    for field in ("place_type", "layout", "source_refs", "danger_tier"):
        del site[field]
    for room in site["cells"].values():
        for field in ("variant", "room_rarity", "detail", "danger_tier"):
            del room[field]
    restored = EncounterDirector(json.loads(json.dumps(c)), DATA).dungeon()
    assert restored.generate("old", type_id="italia_dungeon", player_ids=ids) == site
    restored.enter("old")
    assert "Active dungeon" in restored.context()
    assert restored.look()["current_cell"]["id"] == "1"


def test_level_bands_and_mixed_parties():
    from dm_engine.dungeon import rolled_size
    for levels, counts in [
        ([1], (11,6,3)), ([4,5], (11,6,3)), ([1,9], (9,7,4)),
        ([10,11], (9,7,4)), ([11], (7,7,6)), ([16,17], (7,7,6)),
        ([14,20], (5,7,8)), ([20], (5,7,8)),
    ]:
        outcomes = Counter(rolled_size(levels, roll) for roll in range(1,21))
        assert tuple(outcomes[s] for s in SIZE_BANDS) == counts
    for roll in range(1,21):
        sizes = [list(SIZE_BANDS).index(rolled_size([n],roll)) for n in range(1,21)]
        assert sizes == sorted(sizes)


@pytest.mark.parametrize("size,occupied,quiet", [
    ("small",(70,18,10,2),(70,24,6,0)),
    ("medium",(63,21,13,3),(63,28,9,0)),
    ("large",(56,24,16,4),(56,32,12,0)),
])
def test_exact_percentiles(size, occupied, quiet):
    from dm_engine.dungeon import room_tiers
    class Fixed:
        def randrange(self, stop):
            assert stop == 100
            return roll
    counts = [Counter(), Counter()]
    for roll in range(100):
        tiers = room_tiers(["1","2","3","4"], {"2","4"}, Fixed(), size)
        assert tiers["1"] == "common"
        if tiers["2"] == "legendary":
            assert tiers["4"] == "rare"
        counts[0][tiers["2"]] += 1
        counts[1][tiers["3"]] += 1
    for counter, expected in zip(counts,(occupied,quiet)):
        assert tuple(counter[t] for t in ("common","uncommon","rare","legendary")) == expected


def test_generated_size_uses_participants_and_override():
    from dm_engine.dungeon import rolled_size, room_tiers
    c,ids=campaign("italia",20,2,79)
    c["characters"]["roster"][1]["character_level"]=1
    svc=EncounterDirector(c,DATA).dungeon()
    key=next(str(i) for i in range(100) if svc.rng(str(i),"shape").randint(1,20)==13)
    row=svc.generate(key,place_type="mine",player_ids=ids[:1])
    assert row["size"]=="large" and row["size_roll"]==13
    assert rolled_size([20,1],13)=="medium"
    for size in SIZE_BANDS:
        site=svc.generate(size,place_type="house",size=size,player_ids=ids[:1])
        assert site["size"]==size
        cells=site["cells"]
        guards={k for k,v in cells.items() if v["enemy_ids"]}
        assert room_tiers(cells, guards,svc.rng(size,"room-rarity"),size)=={
            k:v["room_rarity"] for k,v in cells.items()}


def test_resume_preexisting_loop_without_boss():
    c, ids = campaign("italia", 3, 2, 79)
    svc = EncounterDirector(c, DATA).dungeon()
    svc.generate("legacy", size="medium", player_ids=ids)
    site = svc.dungeons["legacy"]
    # Simulate an older layout with a shortcut and an ordinary final guard.
    if site["boss_cell"]:
        guard = site["cells"][site["boss_cell"]]
        guard["kind"] = "guard"
        guard["planned_enemies"][0]["boss"] = False
    site["boss_cell"] = None
    for source, target in [("2", "5"), ("5", "2")]:
        site["cells"][source]["links"].append(target)
    restored = EncounterDirector(json.loads(json.dumps(c)), DATA).dungeon()
    assert restored.generate("legacy", size="medium", player_ids=ids) == site
    restored.enter("legacy")
    assert restored.look()["boss_defeated"] is None
    assert "5" in restored.sheet("legacy")["cells"]["2"]["links"]


def test_independent_boss_and_loop_percentiles():
    from dm_engine.dungeon import roll_boss

    class Percentile:
        def __init__(self, roll):
            self.roll = roll

        def randint(self, low, high):
            assert (low, high) == (1, 100)
            return self.roll

        def choice(self, rows):
            return rows[0]

    for size, expected in (("small",50),("medium",80),("large",100)):
        for roll in range(1,101):
            assert roll_boss(size,Percentile(roll)) == (roll <= expected)
            n=SIZE_BANDS[size][0]
            graph,_=build_graph(n,size,Percentile(roll))
            assert sum(map(len,graph.values()))//2 == n-1+(roll<=75)


def test_every_possible_shortcut_retains_deepest_terminal():
    from dm_engine.dungeon import _make_tree, _passages, _tree_plans
    for n in range(5,19):
        for depth, paths in _tree_plans(n):
            options = _passages(n, depth, paths)
            assert options
            for a,b,span in options:
                g = _make_tree(n,depth,paths)
                assert distances(g,a)[b] == span >= 2
                g[a].append(b)
                g[b].append(a)
                d = distances(g,"1")
                assert len(d)==n and max(d.values())<=7 and len(g["1"])==1
                assert max(map(len,g.values()))==3 and sum(map(len,g.values()))==2*n
                assert any(len(g[v])==1 and d[v]==max(d.values()) for v in g)
