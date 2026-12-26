"""Bounded effects exercise the same persistent encounter contracts as attacks."""
import json
import subprocess
import sys

import pytest
from test_build_policy import BUILD, ROOT, manager
from test_procedural_dungeon import path_to, mgr


def test_priest_effects_through_bridge(manager):
    pc=manager.create_character(**BUILD)["character_id"]
    priest=manager.generate_named_npc("priest",level=5,class_id="pontifex",race_id="aegyptii")
    npc=priest["id"]
    manager.adjudicate_effect("slot",npc,"spend_slot",source="ritual",slot_level=1,reason="Consecration")
    manager.start_regional_encounter("court",named_ids=[npc])
    def bridge(command,request,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/"scripts/pliny_agent.py"),command,"--campaign",
            manager.active_campaign_id,"--root",str(manager.dm_engine_dir)],text=True,input=json.dumps(request),
            capture_output=True,timeout=30)
        reply=json.loads(p.stdout)
        assert reply["ok"] is ok,reply
        return reply
    def turn(key,*ops,ok=True):
        rev=manager.get_campaign_snapshot()["revision"]
        result=bridge("turn",dict(turn_key=key,expected_revision=rev,operations=ops),ok)
        if not ok:
            assert manager.get_campaign_snapshot()["revision"]==rev
            return
        return result["result"]["results"]
    def effect(key,kind,source="hazard",**kwargs):
        return dict(method="adjudicate_effect",args=[key,npc,kind],
                    kwargs=dict(source=source,reason="Temple roof collapse and aftermath",encounter_key="court",**kwargs))
    hit=effect("fall","damage",damage_type="bludgeoning",amount=9)
    receipt=turn("hit",hit)[0]
    assert receipt["after"]["hp"]==priest["hp_current"]-9
    assert turn("same-event",hit)[0]["already_applied"]
    e=bridge("read",{"method":"encounter","args":["court"]})["result"]
    assert e["actors"][npc]["hp_current"]==receipt["after"]["hp"]
    assert next(c for c in e["state"]["combatants"] if c["character_id"]==npc)["hp_at_start"]==priest["hp_current"]
    before=manager.get_campaign_snapshot()
    for invalid in [effect("fall","damage",amount=4,damage_type="fire"),
                    effect("bad","damage",amount=-1,damage_type="cold"),
                    effect("tier","restore_slot","recovery",slot_level=9),
                    dict(method="update_character_hp",args=[pc,1],kwargs={"reason":"overwrite"}),
                    dict(hit,args=["foreign","elsewhere","damage"])]:
        turn("rejected",effect("rollback","healing","recovery",amount=1),invalid,ok=False)
        assert manager.get_campaign_snapshot()==before
    turn("help",effect("heal","healing","recovery",amount=100),
         effect("restore","restore_slot","recovery",slot_level=1),
         effect("dust","condition",condition="blinded",rounds=1))
    turn("above-max",effect("more","restore_slot","recovery",slot_level=1),ok=False)
    a=manager.get_mechanical_actor(npc)
    assert a["hp_current"]==priest["hp_max"] and "blinded" in a["conditions"]
    for i in range(2):
        state=manager.get_mechanical_encounter("court")["state"]
        actor=state["combatants"][state["current_turn_index"]]["character_id"]
        manager.advance_combat_turn("court",str(i),actor_id=actor,round_no=state["current_round"])
    assert "blinded" not in manager.get_mechanical_actor(npc)["conditions"]
    manager.finish_mechanical_encounter("court")
    assert "xp_award" not in manager.get_mechanical_encounter("court")


def test_effects_dungeon_clearance_and_single_award(mgr):
    m,ids=mgr
    d=m.generate_dungeon("vault",type_id="aethiopia_kush_dungeon",size="small",player_ids=ids)
    m.enter_dungeon("vault")
    guard=min((c for c in d["cells"].values() if c["enemy_ids"]), key=lambda c:len(path_to(d,"1",c["id"])))
    for j,to in enumerate(path_to(d,"1",guard["id"])):
        m.move_dungeon(str(j),to)
    e=m.start_dungeon_encounter("vault",int(guard["id"]))
    for enemy in e["enemy_ids"]:
        for attempt in range(2):
            key=f"collapse-{enemy}-{attempt}"
            opts=dict(source="hazard",reason="Vault collapsed",amount=400,
                      damage_type="force",encounter_key=e["key"])
            result=m.adjudicate_effect(key,enemy,"damage",**opts)
            if not result["after"]["hp"]:
                break
    assert result["encounter_status"]=="completed"
    assert result["xp_award"]["total_xp"]==e["estimated_total_xp"]
    assert m.get_dungeon_room()["current_cell"]["status"]=="cleared"
    before=m.get_character_sheet(ids[0])["xp_tracker"]
    assert m.adjudicate_effect(key,enemy,"damage",**opts)["already_applied"]
    assert m.get_character_sheet(ids[0])["xp_tracker"]==before
    m.claim_enemy_loot(e["key"],enemy,recipient_id=ids[0],accessible_remains=True)
    assert m.claim_enemy_loot(e["key"],enemy,recipient_id=ids[0],accessible_remains=True)["already_claimed"]


def test_effect_cost_and_immunity(manager):
    pc=manager.create_character(**BUILD)["character_id"]
    e=manager.start_regional_encounter("wolf",creature_specs=[{"creature_id":"wolf","rank":"typical"}])
    target=e["enemy_ids"][0]
    state=e["state"]
    if state["combatants"][state["current_turn_index"]]["character_id"]!=pc:
        manager.advance_combat_turn("wolf","pass",actor_id=target,round_no=1)
    opts=dict(source="ability",source_actor_id=pc,reason="Unmodelled protective invocation",
              slot_level=1,encounter_key="wolf",amount=1)
    result=manager.adjudicate_effect("blessing",pc,"healing",**opts)
    assert result["after"]["slots"]["1"]==[1,2]
    with pytest.raises(ValueError,match="economy"):
        manager.adjudicate_effect("again",pc,"healing",**opts)
    from dm_engine.actor_effects import damage
    from dm_engine.state import CharacterState
    actor=CharacterState.from_dict(manager.get_mechanical_actor(pc))
    actor.immunities=["fire"]
    damage(actor,100,"fire")
    assert actor.hp_current==actor.hp_max


def test_named_priest_38_29_38_with_real_spell(manager):
    """Choose a disposable encounter stream that heals at least nine damage."""
    from dm_engine.encounter_director import EncounterDirector
    from copy import deepcopy
    m=manager
    m.create_character(**BUILD)
    target=m.generate_named_npc("keeper",class_id="pontifex",race_id="aegyptii",level=5)
    healer=m.generate_named_npc("healer",class_id="pontifex",race_id="aegyptii",level=5,
                                spells=["salus_vulnerantis"])
    assert target["hp_current"]==38 and healer["spell_slots"][1]==[4,4]
    a,b=target["id"],healer["id"]
    def rehearse(key):
        d=EncounterDirector(deepcopy(m.get_campaign_snapshot()),ROOT/"data")
        state=d.start(key,named_ids=[a,b])["state"]
        if state["combatants"][0]["character_id"]!=b:
            return False
        return d.action(key,"heal",b,a,"salus_vulnerantis",distance_ft=5)["raw"]>=9
    key=next(k for i in range(150) if rehearse(k:=f"chapel-{i}"))
    m.start_regional_encounter(key,named_ids=[a,b])
    m.adjudicate_effect("fall",a,"damage",source="hazard",amount=9,damage_type="bludgeoning",
                        reason="Fallen masonry",encounter_key=key)
    assert m.get_mechanical_actor(a)["hp_current"]==29
    receipt=m.resolve_combat_action(key,"heal",b,a,"salus_vulnerantis",distance_ft=5)
    assert (receipt["hp_before"],receipt["hp_after"])==(29,38)
    m.enter_mode(m.active_campaign_id)
    saved=m.get_mechanical_encounter(key)
    assert next(c for c in saved["state"]["combatants"] if c["character_id"]==a)["hp_at_start"]==38
    assert saved["actors"][a]["hp_current"]==38
    assert saved["actors"][b]["spell_slots"][1]==[3,4]
    assert m.resolve_combat_action(key,"heal",b,a,"salus_vulnerantis",distance_ft=5)["already_applied"]
    assert m.get_mechanical_actor(b)["spell_slots"][1]==[3,4]


def test_defeat_at_end_of_round_expires_conditions_once(manager):
    m = manager
    party = [m.create_character(**dict(BUILD, character_name=name, character_level=2,
             character_subclass="circle_of_the_moon"))["character_id"] for name in ("Hori", "Meryt")]
    for pc in party:
        m.wild_shape("shape-" + pc, pc, "wolf")
    guards = [m.generate_named_npc(key, level=3)["id"] for key in ("gate", "bridge")]
    state = m.start_regional_encounter("shore", player_ids=party, named_ids=guards)["state"]
    order = [c["character_id"] for c in state["combatants"]]
    for actor in order[:-1]:
        m.advance_combat_turn("shore", "advance-" + actor, actor_id=actor, round_no=1)
    survivor = next(pc for pc in party if pc != order[-1])
    remaining = m.wild_shape_forms(survivor)["active"]["remaining_rounds"]
    m.adjudicate_effect("dust", survivor, "condition", condition="blinded", rounds=1,
                        source="hazard", reason="Dust", encounter_key="shore")
    assert "blinded" in m.get_mechanical_actor(survivor)["conditions"]

    def collapse():
        return m.adjudicate_effect("collapse", order[-1], "damage", amount=100, damage_type="force",
                                   source="hazard", reason="Collapse", encounter_key="shore")

    assert not collapse()["already_applied"]
    m.enter_mode(m.active_campaign_id)
    assert collapse()["already_applied"]
    assert m.get_mechanical_encounter("shore")["state"]["current_round"] == 2
    assert "blinded" not in m.get_mechanical_actor(survivor)["conditions"]
    assert m.wild_shape_forms(survivor)["active"]["remaining_rounds"] == remaining - 1
