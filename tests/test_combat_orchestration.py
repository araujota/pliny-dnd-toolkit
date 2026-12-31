from copy import deepcopy
import json
import shutil

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from dm_engine.combat_orchestration import combat_context
from dm_engine.encounter_director import EncounterDirector
from dm_engine.multiplayer_host import Host
from test_multiplayer_guard import FakeRelay
from test_build_policy import BUILD, manager  # noqa: F401


def op(name,*args,**kwargs):
    return dict(method=name,args=list(args),kwargs=kwargs)


def build(m, name, spells=None):
    return m.create_character(**dict(BUILD,character_name=name,spells=spells or ["cura_iumenti","signum_aquae"],
                                     character_level=5,character_subclass="circle_of_the_moon"))["character_id"]


def initiative(m, first, options, *, second_npc=False):
    snapshot=m.get_campaign_snapshot()
    for i in range(240):
        key=f"fixture-{i}"
        e=EncounterDirector(deepcopy(snapshot),m.dm_engine_dir/"data").start(key,**options)
        order=e["state"]["combatants"]
        if order[0]["character_id"]==first and (not second_npc or order[1]["side"]=="npc"):
            return key
    raise AssertionError("No synthetic initiative fixture")


def setup(m, *, spell="herd_of_axis", creatures=3, rank="greater"):
    p=build(m,"Meryt",[spell,"sandstone_lotus","horn_of_the_monoceros"])
    opts=dict(player_ids=[p],creature_specs=[dict(creature_id="wolf",rank=rank) for _ in range(creatures)])
    key=initiative(m,p,opts)
    e=m.start_regional_encounter(key,**opts)
    m.encounter_tactic(key,"deploy",p,"deploy",reason="All in sight",positions={p:0,**{u:5 for u in e["enemy_ids"]}})
    return p,key,e["enemy_ids"]


def commit(m, key, *ops):
    return m.apply_turn(key,m.get_campaign_snapshot()["revision"],list(ops))


def plan(key,p,operations,**kwargs):
    return op("resolve_combat_turn",key,"intent",p,1,operations,**kwargs)


def test_combat_context(manager):
    m=manager
    p,key,enemies=setup(m)
    before=m.get_campaign_snapshot()
    view=combat_context(m,encounter_key=key,include_forms=True)
    assert view["revision"]==before["revision"]
    assert view["current_actor"]==p and "events" not in view and "action_receipts" not in view
    spec=view["action_specs"][p]["herd_of_axis"]
    assert spec["target_count"]==3
    assert {t["actor_id"] for t in spec["candidate_targets"]}==set(enemies)
    assert all(t["distance_ft"]==5 for t in spec["candidate_targets"])
    assert view["wild_shape_forms"]["unlocked"]
    assert m.get_campaign_snapshot()==before


def test_combat_plan_save_and_advance_matches_primitives(manager,tmp_path):
    m=manager
    p,key,enemies=setup(m)
    root=tmp_path/"paired"
    # Copy only the synthetic campaign's source folders, not temp_path recursively.
    for folder in ("data","campaigns"):
        shutil.copytree(m.dm_engine_dir/folder,root/folder)
    b=CampaignModeManager(root);b.enter_mode(m.active_campaign_id,select=False)
    act=op("resolve_combat_action",key,"cast",p,enemies[0],"herd_of_axis",distance_ft=5,additional_targets={x:5 for x in enemies[1:]})
    req=plan(key,p,[act])
    rev=m.get_campaign_snapshot()["revision"]
    a=m.apply_turn("plan",rev,[req])
    assert a["revision"]==rev+1 and len(a["results"][0]["operations_executed"])==2
    r1=commit(b,"cast",act)
    if r1["results"][0]["encounter_status"]=="active":
        commit(b,"end",op("advance_combat_turn",key,"end",actor_id=p,round_no=1))
    av=combat_context(m,encounter_key=key);bv=combat_context(b,encounter_key=key)
    for field in ("actors","round","current_actor","status","turn_usage","ongoing"):
        assert av.get(field)==bv.get(field)
    # For an exact committed replay, the original public dice and entire state persist.
    before=m.get_campaign_snapshot()
    assert m.apply_turn("plan",rev,[req])==dict(a,already_applied=True)
    assert m.get_campaign_snapshot()==before
    with pytest.raises(StateConflict):
        m.apply_turn("plan",rev,[plan(key,p,[],end_turn=True)])
    assert m.get_campaign_snapshot()==before
    assert [d["faces"] for d in a["public_dice"]]==[d["faces"] for d in r1["public_dice"]]


def test_combat_plan_decisive_hit_commits_without_invalid_end(manager):
    m=manager
    # Establish a weak foe and an unquestionably decisive fixed test effect.
    p,key,enemies=setup(m,creatures=1,rank="lesser")
    # Prepared fixture: legitimate hazard reduces enemy to one HP before the turn.
    hp=m.get_mechanical_actor(enemies[0])["hp_current"]
    m.adjudicate_effect("weak",enemies[0],"damage",source="hazard",reason="Fixture",encounter_key=key,amount=hp-1,damage_type="force")
    e=m.get_mechanical_encounter(key);actor=e["actors"][p]
    # Herd has minimum rolled 2; on save it still does one.
    a=commit(m,"decisive",plan(key,p,[op("resolve_combat_action",key,"cast",p,enemies[0],"herd_of_axis",distance_ft=5)]))
    res=a["results"][0]
    assert res["stop_reason"]=="encounter_ended" and res["committed_operations"]==1
    assert res["after"]["status"]=="completed" and res["after"]["actors"][enemies[0]]["hp_current"]==0
    assert m.get_mechanical_encounter(key)["state"]["status"]=="completed"


def test_combat_plan_invalid_child_and_scope_roll_back(manager):
    m=manager;p,key,enemies=setup(m)
    before=m.get_campaign_snapshot()
    bad=plan(key,p,[op("resolve_combat_action",key,"cast",p,enemies[0],"herd_of_axis",distance_ft=5),op("set_world_flag","bypass",True)])
    with pytest.raises(ValueError):
        commit(m,"bad",bad)
    assert m.get_campaign_snapshot()==before
    with pytest.raises(ValueError):
        commit(m,"other",plan(key,p,[],npc_turns=[dict(actor_id=p,round_no=2,operations=[])]))
    assert m.get_campaign_snapshot()==before


def test_group_hazard_individual_saves_and_replay(manager):
    m=manager;p,key,enemies=setup(m)
    args=dict(dc=14,damage_type="fire",reason="Established collapsing brazier",amount=6,half_on_save=True,condition="frightened")
    req=op("resolve_hazard",key,"fire",[p,*enemies],"dexterity",**args)
    rev=m.get_campaign_snapshot()["revision"]
    r=m.apply_turn("hazard",rev,[req]);result=r["results"][0]
    assert len(result["targets"])==4 and len(r["public_dice"])==4
    assert all(row["raw"]==(3 if row["save"]["success"] else 6) for row in result["targets"].values())
    before=m.get_campaign_snapshot()
    assert m.apply_turn("hazard",rev,[req])["already_applied"]
    assert m.get_campaign_snapshot()==before
    with pytest.raises(ValueError):
        commit(m,"invalid",op("resolve_hazard",key,"bad",[p,p],"dexterity",**args))
    assert m.get_campaign_snapshot()==before


def test_host_combat_scope_stops_next_pc_and_reaction(manager):
    m=manager
    p=build(m,"Meryt",["herd_of_axis","sandstone_lotus","horn_of_the_monoceros"])
    other=build(m,"Hori",["herd_of_axis","sandstone_lotus","horn_of_the_monoceros"])
    m.set_active_character(p)
    relay=FakeRelay();host=Host(m,relay);host.enable(p)
    # Add a controlling guest seat to the synthetic relay.
    relay.data["seats"].append(dict(id="guest",state="pending",name="Guest"))
    original=relay.call
    def transport(operation,**kw):
        if operation=="assign":
            relay.data["seats"][1].update(state="active",characterId=kw["characterId"],name=kw["name"])
            return deepcopy(relay.data)
        if operation=="open" and relay.data["window"] and relay.data["window"]["state"]=="published":
            relay.data["window"]=None
        return original(operation,**kw)
    relay.call=transport
    host.admit("guest",character_id=other)
    host.open("start","Stand together?")
    relay.data["window"].update(state="sealed",responses=[dict(seatId="owner",text="Ready"),dict(seatId="guest",text="Ready")])
    opts=dict(player_ids=[p,other],creature_specs=[dict(creature_id="wolf",rank="greater")]*2)
    key=initiative(m,p,opts,second_npc=True)
    def step(w,s,*ops):
        return host.step(w,s,host.snapshot()["revision"],list(ops))
    e=step("start","begin",op("start_regional_encounter",key,**opts))["results"][0]
    enemies=e["enemy_ids"]
    step("start","deploy",op("encounter_tactic",key,"deploy",p,"deploy",reason="Adjacent",positions={p:0,other:0,**{x:5 for x in enemies}}))
    # Exploration window cannot authorize the first ordinary PC turn.
    with pytest.raises(StateConflict,match="new sealed"):
        step("start","bad",op("advance_combat_turn",key,"bad",actor_id=p,round_no=1))
    host.publish("start","The wolves approach.")
    host.open("play","Meryt acts.")
    host.owner_reply("play","End my turn; do not choose another character's reaction.")
    npc=e["state"]["combatants"][1]["character_id"]
    attack=op("resolve_combat_action",key,"bite",npc,other,"bite",distance_ft=5)
    rev=host.snapshot()["revision"]
    req=plan(key,p,[],npc_turns=[dict(actor_id=npc,round_no=1,operations=[attack])])
    result=host.step("play","player-and-npc",rev,[req])
    res=result["results"][0]
    assert res["stop_reason"]=="reaction_choice" and res["committed_operations"]==1
    pending=res["pending_reaction"]
    assert pending["defender_id"]==other
    before=host.snapshot()
    assert host.step("play","player-and-npc",rev,[req])["already_applied"]
    assert host.snapshot()==before
    with pytest.raises(StateConflict):
        step("play","bypass",op("resolve_pending_reaction",pending["key"],other,"decline"))
    assert host.snapshot()==before
    host.publish("play","A wolf lunges at Hori.")
    host.open("reaction","Hori, use Sandstone Lotus?")
    assert [s["id"] for s in relay.data["window"]["required"]]==["guest"]
    relay.data["window"].update(state="sealed",responses=[dict(seatId="guest",text="Decline")])
    r=step("reaction","resolve",op("resolve_pending_reaction",pending["key"],other,"decline"))
    assert r["results"][0]["result"]["request"]["target_id"]==other
    assert not host.snapshot()["game_state"].get("combat_pending_reaction")
    # Finish NPC turns only, then attempt an unauthorized PC advancement.
    for i in range(6):
        c=combat_context(m,encounter_key=key)
        actor=c["current_actor"]
        if c["actors"][actor]["side"]=="pc":
            break
        step("reaction",f"npc{i}",op("advance_combat_turn",key,f"npc{i}",actor_id=actor,round_no=c["round"]))
    assert c["actors"][actor]["side"]=="pc"
    before=host.snapshot()
    with pytest.raises(StateConflict,match="new sealed"):
        step("reaction","wrongpc",op("advance_combat_turn",key,"wrongpc",actor_id=actor,round_no=c["round"]))
    assert host.snapshot()==before


@pytest.mark.parametrize('choice', ['decline','take_opportunity'])
def test_npc_movement_waits_for_explicit_opportunity(manager, choice):
    m=manager;p,key,enemies=setup(m,creatures=1)
    npc=enemies[0]
    move=op('encounter_tactic',key,'move',npc,'move',reason='Wolf backs away',destination=20)
    start=commit(m,'npc-movement',plan(key,p,[],npc_turns=[dict(actor_id=npc,round_no=1,operations=[move])]))
    result=start['results'][0];pending=result['pending_reaction']
    assert result['stop_reason']=='reaction_choice' and pending['kind']=='opportunity'
    assert pending['defender_id']==p and pending['choices']==['take_opportunity']
    assert result['after']['actors'][npc]['hp_current']>0
    assert m.get_mechanical_encounter(key)['battlefield']['positions'][npc]==5
    before=m.get_campaign_snapshot()
    with pytest.raises(StateConflict):
        commit(m,'wrong',op('resolve_pending_reaction',pending['key'],npc,choice))
    assert m.get_campaign_snapshot()==before
    res=commit(m,'opportunity',op('resolve_pending_reaction',pending['key'],p,choice))['results'][0]['result']
    assert ('reaction' in res)==(choice=='take_opportunity')
    assert not m.get_campaign_snapshot()['game_state'].get('combat_pending_reaction')
    board=m.get_mechanical_encounter(key)['battlefield']
    if choice=='decline':
        assert p not in board['reactions'] and board['positions'][npc]==20
    else:
        assert board['reactions'][p]==1
        assert board['positions'][npc]==(5 if res.get('interrupted') else 20)


def test_child_hidden_dice_stay_private(manager):
    m=manager;p,key,enemies=setup(m)
    cast=op('resolve_combat_action',key,'secret-cast',p,enemies[0],'herd_of_axis',distance_ft=5)
    cast['dice']=dict(visibility='host_until_reveal',hidden_reason='Secret resistance',hide_dc=True)
    before={a: m.roll_history(audience=a) for a in ('host','party',p)}
    res=commit(m,'hidden',plan(key,p,[cast],end_turn=False))
    assert not res['public_dice']
    assert len(m.roll_history(audience='host'))>len(before['host'])
    assert m.roll_history(audience='party')==before['party']
    assert m.roll_history(audience=p)==before[p]


def test_six_target_rolled_hazard(manager):
    m=manager;p,key,enemies=setup(m,creatures=5)
    req=op('resolve_hazard',key,'swarm',[p,*enemies],'dexterity',dc=14,damage_type='fire',
           reason='Six caught in a flare',damage_dice='2d6',half_on_save=True)
    r=commit(m,'flare',req);targets=r['results'][0]['targets']
    assert len(targets)==6 and len(r['public_dice'])==12
    assert all(1 <= row['raw'] <= 12 for row in targets.values())
    assert len({x['roll_id'] for x in r['public_dice']})==12


def test_late_illegal_action_rolls_back_entire_plan(manager):
    m=manager;p,key,enemies=setup(m)
    before=m.get_campaign_snapshot()
    first=op('resolve_combat_action',key,'one',p,enemies[0],'herd_of_axis',distance_ft=5)
    second=op('resolve_combat_action',key,'two',p,enemies[1],'herd_of_axis',distance_ft=5)
    with pytest.raises(ValueError):
        commit(m,'illegal',plan(key,p,[first,second]))
    assert m.get_campaign_snapshot()==before


def test_agent_cannot_invent_opportunity_policy(manager):
    m=manager;p,key,enemies=setup(m,creatures=1)
    npc=enemies[0]
    m.advance_combat_turn(key,'end-pc',actor_id=p,round_no=1)
    before=m.get_campaign_snapshot()
    movement=op('encounter_tactic',key,'move',npc,'move',reason='Backs away',destination=20,opportunity_policy={p:False})
    with pytest.raises(StateConflict,match='Opportunity choices'):
        commit(m,'bypass',movement)
    assert m.get_campaign_snapshot()==before
    with pytest.raises(ValueError,match='unauthorized reaction policy'):
        commit(m,'bypass-plan',plan(key,npc,[movement]))
    assert m.get_campaign_snapshot()==before


def test_group_hazard_condition_duration_and_existing_condition(manager):
    m=manager;p,key,enemies=setup(m,creatures=1)
    enemy=enemies[0]
    m.adjudicate_effect('previous',p,'condition',source='hazard',reason='Previous fear',encounter_key=key,condition='frightened',rounds=4)
    r=commit(m,'new-fear',op('resolve_hazard',key,'fear',[p,enemy],'constitution',dc=40,damage_type='fire',reason='Sparks',condition='frightened',rounds=1))
    r=r['results'][0]['targets']
    assert not r[p]['condition_applied'] and r[enemy]['condition_applied']
    assert m.get_mechanical_actor(p)['conditions']['frightened']['expiry_round']==5
    assert m.get_mechanical_actor(enemy)['conditions']['frightened']['expiry_round']==2
    for _ in range(2):
        c=combat_context(m,encounter_key=key)
        m.advance_combat_turn(key,'advance-'+c['current_actor'],actor_id=c['current_actor'],round_no=c['round'])
    assert 'frightened' not in m.get_mechanical_actor(enemy)['conditions']
    assert 'frightened' in m.get_mechanical_actor(p)['conditions']


def test_group_hazard_simultaneous_defeat_and_reward(manager):
    m=manager;p,key,enemies=setup(m,creatures=2)
    r=commit(m,'terminal-hazard',op('resolve_hazard',key,'collapse',enemies,'dexterity',dc=40,damage_type='force',reason='All enemies caught in a collapse',amount=400))
    receipt=r['results'][0]
    assert receipt['encounter_status']=='completed' and receipt['xp_award']['total_xp']>0
    assert all(v['hp_after']==0 for v in receipt['targets'].values())
    e=m.get_mechanical_encounter(key)
    assert set(e['defeated_loot'])==set(enemies)
    before=m.get_campaign_snapshot()
    assert commit(m,'terminal-hazard-retry',op('resolve_hazard',key,'collapse',enemies,'dexterity',dc=40,damage_type='force',reason='All enemies caught in a collapse',amount=400))['results'][0]['already_applied']
    assert m.get_mechanical_encounter(key)['xp_award']==e['xp_award']


def test_multiple_opportunities_require_each_distinct_defender(manager):
    m=manager
    p=build(m,'Meryt');other=build(m,'Hori');third=build(m,'Dedi')
    opts=dict(player_ids=[p,other,third],creature_specs=[dict(creature_id='wolf',rank='greater')])
    key=initiative(m,p,opts,second_npc=True)
    e=m.start_regional_encounter(key,**opts);npc=e['enemy_ids'][0]
    m.encounter_tactic(key,'deploy',p,'deploy',reason='Adjacent',positions={p:0,other:0,third:0,npc:5})
    move=op('encounter_tactic',key,'withdraw',npc,'move',reason='Wolf withdraws',destination=20)
    r=commit(m,'turn',plan(key,p,[],npc_turns=[dict(actor_id=npc,round_no=1,operations=[move])]))
    pending=r['results'][0]['pending_reaction'];seen=[]
    for i in range(3):
        seen.append(pending['defender_id']);rev=m.get_campaign_snapshot()['revision']
        request=op('resolve_pending_reaction',pending['key'],pending['defender_id'],'decline')
        r=m.apply_turn(f'reaction-{i}',rev,[request]);assert m.apply_turn(f'reaction-{i}',rev,[request])['already_applied']
        pending=r['results'][0].get('pending_reaction')
        assert m.get_mechanical_encounter(key)['battlefield']['positions'][npc]==(5 if i<2 else 20)
    assert set(seen)=={p,other,third} and pending is None
    assert m.get_mechanical_encounter(key)['battlefield']['reactions']=={}


def test_new_plan_cannot_reuse_old_action_key(manager):
    m=manager;p,key,enemies=setup(m)
    cast=op('resolve_combat_action',key,'old-action',p,enemies[0],'herd_of_axis',distance_ft=5)
    commit(m,'cast',cast)
    before=m.get_campaign_snapshot()
    with pytest.raises(StateConflict,match='child operation key'):
        commit(m,'stale-child',plan(key,p,[cast]))
    assert m.get_campaign_snapshot()==before
