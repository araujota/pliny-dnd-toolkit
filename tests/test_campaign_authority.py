from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path
import json
import shutil
import time
import pytest
from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import CampaignRepository,StateConflict
from dm_engine.campaign_state_tracker import CampaignStateTracker
from dm_engine.campaign_narrative_tracker import CampaignNarrativeTracker
from dm_engine.campaign_progression import initialize_xp
from dm_engine.actor_factory import ActorFactory
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore
from dm_engine.state import CharacterState,LocationState
from dm_engine.mutations import CampaignMutator
from dm_engine.spell_mutations import SpellMutator
from dm_engine.inventory_mutations import InventoryMutator
from dm_engine.location_mutations import LocationMutator
from dm_engine.replay import replay_campaign
from dm_engine.legacy_import import import_sqlite_campaign
from dm_engine.loot_integration import buy_item_from_campaign

ROOT=Path(__file__).resolve().parents[1]
ALLOC={'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(15,14,13,12,10,8)))}
@pytest.fixture
def m(tmp_path):
    shutil.copytree(ROOT/'data',tmp_path/'data');shutil.copytree(ROOT/'campaigns/templates',tmp_path/'campaigns/templates')
    m=CampaignModeManager(tmp_path);m.create_campaign('Test',master_seed=79);m.create_character('Marcus','miles','romani',ability_scores=ALLOC,equipment=['gladius']);return m

def reopen(m):
    n=CampaignModeManager(m.dm_engine_dir);n.enter_mode(m.active_campaign_id);return n

def test_batch_revision_retries_rollback_and_stale_context(m,monkeypatch):
    base=m.get_campaign_snapshot();rev=base['revision'];pid=m.active_character_id
    ops=[{'method':'record_npc','args':['scribe',{'name':'Scribe'}]}, {'method':'set_world_flag','args':['found',True]}, {'method':'award_xp','args':['discovery',50,'Found scribe']}, {'method':'add_session','args':['Interviewed Scribe']}, {'method':'set_extension','args':['chronicle','witness',{'npc':'scribe'}]}]
    receipt=m.apply_turn('turn1',rev,ops);assert receipt['revision']==rev+1
    n=reopen(m);assert n.get_campaign_snapshot()['revision']==rev+1
    assert n.apply_turn('turn1',rev,ops)['already_applied'];assert n.get_campaign_snapshot()['revision']==rev+1
    with pytest.raises(StateConflict):n.apply_turn('turn1',rev,ops[:-1])
    with pytest.raises(StateConflict):n.apply_turn('stale',rev,ops)
    before=n._repository().path.read_bytes();state=n.get_campaign_snapshot()
    bad=[{'method':'set_world_flag','args':['will_rollback',True]},{'method':'set_current_region','args':['invalid']}]
    with pytest.raises(ValueError):n.apply_turn('bad',rev+1,bad)
    assert n._repository().path.read_bytes()==before and n.get_campaign_snapshot()==state and n.get_turn_receipt('bad') is None
    real=__import__('os').replace
    def fail(src,dest):
        if Path(dest)==n._repository().path:raise OSError('injected commit failure')
        return real(src,dest)
    monkeypatch.setattr('os.replace',fail)
    with pytest.raises(OSError):n.apply_turn('diskfail',rev+1,[{'method':'set_world_flag','args':['diskfail',True]}])
    assert n._repository().path.read_bytes()==before and n.get_turn_receipt('diskfail') is None
    monkeypatch.setattr('os.replace',real)
    assert n.apply_turn('diskfail',rev+1,[{'method':'set_world_flag','args':['diskfail',True]}])['revision']==rev+2
    ctx=n.get_turn_context(budget_tokens=1000);assert f'revision {rev+2}' in ctx and 'XP 50' in ctx

def test_reader_blocks_until_commit_and_second_writer_rejects_stale(m):
    repo=m._repository();start=Event();release=Event();rev=m.get_campaign_snapshot()['revision'];n=reopen(m)
    def writer():
        def mutate(c):c['game_state']['world_flags']['test']=True;start.set();assert release.wait(10)
        return repo.transact(mutate)
    with ThreadPoolExecutor(max_workers=2) as pool:
        w=pool.submit(writer);assert start.wait(5)
        r=pool.submit(n.get_campaign_snapshot)
        time.sleep(.1);assert not r.done()
        release.set();w.result(timeout=5);snapshot=r.result(timeout=5)
    assert snapshot['revision']==rev+1 and snapshot['game_state']['world_flags']['test']
    with pytest.raises(StateConflict):n.apply_turn('old',rev,[{'method':'set_world_flag','args':['old',True]}])

def test_interleaved_tracker_and_manager_writes_and_stale_dirty_draft(m):
    pid=m.active_character_id;repo=m._repository();st=CampaignStateTracker(repo.path);nt=CampaignNarrativeTracker(repo.path)
    hp=m.get_mechanical_actor(pid)['hp_current'];st.update_hp(pid,hp-3);nt.add_npc('scribe',{'name':'Scribe','first_met':'79 CE','relationship_to_pc':'ally','faction':'temple','status':'active','last_interaction':'79 CE','notes':[]})
    m.add_session('Saved session');assert m.get_mechanical_actor(pid)['hp_current']==hp-3;assert m.get_campaign_snapshot()['npc_registry']['scribe']['name']=='Scribe'
    m.active_character['backstory']='unsaved draft';nt.add_location('port',{'name':'Port'})
    with pytest.raises(StateConflict):m.save_campaign()
    n=reopen(m);assert n.active_character['backstory']!='unsaved draft' and n.get_campaign_snapshot()['locations']['port']['name']=='Port'
    n.active_character['backstory']='explicit edit';n.save_campaign();assert reopen(n).active_character['backstory']=='explicit edit'

def test_migrate_preserves_xp_and_original_legacy_bytes(m):
    path=m._repository().path;raw=m.get_campaign_snapshot();raw.pop('schema_version');raw.pop('revision');p=raw['characters']['roster'][0];p['character_level']=3;p['xp_tracker']={'xp_total':1800,'level':3,'history':[{'source':'legacy','xp_gained':1800}],'custom':'preserve'};p['hp_current']=7;p['hp_max']=25;p['inventory']=[{'item_id':'gladius','quantity':1}];p['combat_state']={'hp_current':18,'hp_max':25,'inventory':[],'profile':{},'unknown_cached_field':'retained in backup'};raw['unknown_world_extension']={'sacred':'yes'};original=json.dumps(raw).encode();path.write_bytes(original)
    n=CampaignModeManager(m.dm_engine_dir);n.enter_mode(m.active_campaign_id);assert path.read_bytes()==original and n.get_mechanical_actor(p['character_id'])['hp_current']==7
    assert 'combat_state' not in n.active_character;assert n.active_character['xp_tracker']['xp_total']==1800;n.set_world_flag('migrated')
    backup=path.parent/'.legacy-backups'/(path.name+'.v0');assert backup.read_bytes()==original
    current=n.get_campaign_snapshot();assert current['schema_version']==1 and current['revision']==1 and current['unknown_world_extension']=={'sacred':'yes'}
    assert len(current['migration']['legacy_pc_conflicts'])==2 and current['characters']['roster'][0]['xp_tracker']['custom']=='preserve'
    n.set_world_flag('next');assert backup.read_bytes()==original and n.get_campaign_snapshot()['revision']==2

def test_victory_awards_once_then_level_up_from_real_earned_xp(m):
    pid=m.active_character_id;n=m
    # Real fight, use a low threat and real attack/turn actions. Enemy passes
    # to isolate the award, while the agent playtest exercises both sides.
    e=n.start_regional_encounter('wolf',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);xp=e['estimated_total_xp'];last=None
    for j in range(150):
        e=n.get_mechanical_encounter('wolf');s=e['state']
        if s['status']=='completed':break
        actor=s['combatants'][s['current_turn_index']]['character_id']
        if actor==pid:
            last=n.resolve_combat_action('wolf',f'hit-{j}',pid,e['enemy_ids'][0],'gladius',distance_ft=5)
            if last['encounter_status']=='completed':break
        n.advance_combat_turn('wolf',f'turn-{j}',actor_id=actor,round_no=s['current_round'])
    assert last and last['encounter_status']=='completed' and last['xp_award']['total_xp']==xp
    n=reopen(n);assert n.active_character['xp_tracker']['xp_total']==xp
    assert n.get_mechanical_encounter('wolf')['xp_award']['total_xp']==xp
    n.claim_enemy_loot('wolf',e['enemy_ids'][0],accessible_remains=True);assert n.active_character['xp_tracker']['xp_total']==xp
    n.award_xp('discovery',300-xp,'Major discovery');assert n.active_character['character_level']==1 and n.active_character['xp_tracker']['pending_level_up']
    before=n.get_mechanical_actor(pid);r=n.apply_level_up('lv2');assert r['new_level']==2 and r['hp_gain']==6+(before['ability_scores']['constitution']-10)//2
    assert n.apply_level_up('lv2')['already_applied'];n=reopen(n);assert n.active_character['character_level']==2 and not n.active_character['xp_tracker']['pending_level_up']
    n.award_xp('next',2400,'Completed arc');assert n.active_character['xp_tracker']['level']==4
    with pytest.raises(ValueError):n.apply_level_up('lv4')
    assert n.advancement(pid)["eligible_levels"]==[3,4]
    r=n.apply_level_up("lv3",subclass_id="champion")
    assert r["new_level"]==3 and r["pending_level_up"]
    assert n.advancement(pid)["ability_points"]==2
    with pytest.raises(ValueError):n.apply_level_up("lv4")
    r=n.apply_level_up('lv4',ability_increases={'strength':2});assert r['new_level']==4 and r['subclass_id']=='champion'
    assert n.get_mechanical_actor(pid)['level']==4 and n.get_mechanical_actor(pid)['subclass_id']=='champion'

def test_projection_alias_ammo_equipment_and_story(m):
    pc=m.create_character('Wizard','Wizard','romani',ability_scores=ALLOC,character_level=5,spells=['magic_missile']);assert m.get_mechanical_actor(pc['character_id'])['class_id']=='rerum_investigator' and 'ictus_invisibilia' in m.get_mechanical_actor(pc['character_id'])['actions']
    arch=m.create_character('Archer','sagittarius','romani',ability_scores=ALLOC,equipment=['arcus_compositus'],inventory=[{'item_id':'arrow_bundle_unit','quantity':20}]);assert any(i['item_id']=='arrow_bundle_unit' and i['quantity']==20 for i in m.get_mechanical_actor(arch['character_id'])['inventory'])
    m.add_plot_hook({'hook_id':'h','title':'Find the scribe','description':'Recover him'});m.add_npc_relationship('Scribe','ally');m.add_faction_reputation('Temple',20);m.add_session('Arrived at the temple')
    ctx=m.get_turn_context(budget_tokens=12000);assert all(x in ctx for x in ('Find the scribe','Scribe','Temple','Arrived at the temple','HP','slots'))
    assert 'Find the scribe' in m.get_turn_context(budget_tokens=50)
    for cname in ('warlock','paladin','sorcerer'):
        with pytest.raises(ValueError,match='mechanical class adapter'):m.create_character('Unsupported',cname,'romani',ability_scores=ALLOC)

def test_legacy_sqlite_import_and_replay_anchor(tmp_path):
    db=tmp_path/'old.db';ev=EventStore(db);store=CampaignStore(db,ev);c=store.create_campaign('legacy','Legacy');c.characters['pc']=CharacterState(id='pc',campaign_id='legacy',character_type='pc',name='Prior',hp_max=20,hp_current=20,spell_slots={1:(3,3)},location_id='a',inventory=[{'item_id':'dagger','quantity':2}]);c.characters['ally']=CharacterState(id='ally',campaign_id='legacy',character_type='pc',name='Ally',location_id='a');c.locations['a']=LocationState(id='a',name='Port',campaign_id='legacy',neighbors=['b']);c.locations['b']=LocationState(id='b',name='Market',campaign_id='legacy',neighbors=['a']);store.save_campaign(c);base=store.load_campaign('legacy');ev.save_snapshot('legacy',ev.get_latest_event_id('legacy'),base.to_dict(),'test');SpellMutator(store,ev).expend_spell_slot('legacy','pc',1,'test');LocationMutator(store,ev).move_character('legacy','pc','b');InventoryMutator(store,ev).transfer_item('legacy','pc','ally','dagger',1)
    replay=replay_campaign(ev,'legacy');actual=store.load_campaign('legacy');assert replay.characters['pc'].spell_slots==actual.characters['pc'].spell_slots and replay.characters['pc'].location_id=='b' and replay.characters['ally'].inventory==actual.characters['ally'].inventory
    ev.save_snapshot('legacy',ev.get_latest_event_id('legacy'),actual.to_dict(),'test');assert replay_campaign(ev,'legacy',json.dumps(actual.to_dict())).characters['pc'].inventory==actual.characters['pc'].inventory
    store.close();ev.close();original=db.read_bytes();r=import_sqlite_campaign(db,'legacy',tmp_path/'campaigns',starting_region='italia');assert db.read_bytes()==original and r['migration']['rules_conversion_required']
    assert r['characters']['roster'][0]['character_name'] in {'Prior','Ally'};assert import_sqlite_campaign(db,'legacy',tmp_path/'campaigns',starting_region='italia')==r

def test_external_save_edit_conflict_and_explicit_turn_rejects_dirty_draft(m):
    revision=m.get_campaign_snapshot()['revision'];m.active_character['backstory']='unsaved local edits'
    with pytest.raises(StateConflict,match='explicit turn operations'):m.apply_turn('bad',revision,[{'method':'set_world_flag','args':['test',True]}])
    m.save_campaign();path=m._repository().path;raw=json.loads(path.read_bytes());raw['story']['current_arc']='externally changed';path.write_text(json.dumps(raw));before=path.read_bytes()
    with pytest.raises(StateConflict,match='outside a committed transaction'):m.set_world_flag('new')
    assert path.read_bytes()==before

def test_cross_process_writer_blocks_reader(m,tmp_path):
    import subprocess,sys
    ready=tmp_path/'ready';release=tmp_path/'release';repo=m._repository();rev=m.get_campaign_snapshot()['revision']
    code='''import sys,time\nfrom pathlib import Path\nfrom dm_engine.campaign_repository import CampaignRepository\nrepo=CampaignRepository(sys.argv[1]);ready=Path(sys.argv[2]);release=Path(sys.argv[3])\ndef mutate(s):\n s['game_state']['world_flags']['process_write']=True\n ready.touch();deadline=time.monotonic()+10\n while not release.exists():\n  if time.monotonic()>deadline:raise TimeoutError('test release')\n  time.sleep(.02)\nrepo.transact(mutate)\n'''
    process=subprocess.Popen([sys.executable,'-c',code,str(repo.path),str(ready),str(release)])
    try:
        deadline=time.monotonic()+5
        while not ready.exists() and time.monotonic()<deadline:time.sleep(.02)
        assert ready.exists()
        with ThreadPoolExecutor(max_workers=1) as pool:
            read=pool.submit(m.get_campaign_snapshot);time.sleep(.15);assert not read.done()
            release.touch();current=read.result(timeout=5)
        assert current['revision']==rev+1 and current['game_state']['world_flags']['process_write'];assert process.wait(5)==0
    finally:
        release.touch()
        if process.poll() is None:process.kill();process.wait()

def test_migration_recovers_tracker_written_to_old_documented_key(m):
    path=m._repository().path;raw=m.get_campaign_snapshot();raw.pop('schema_version');raw.pop('revision');raw.pop('state_digest');row=raw['characters']['roster'][0];pid=row['character_id'];row.pop('xp_tracker');raw['characters'][pid]={'xp_tracker':{'xp_total':275,'level':1,'history':[{'xp':275}]},'other':'keep'};original=json.dumps(raw).encode();path.write_bytes(original)
    n=reopen(m);assert n.active_character['xp_tracker']['xp_total']==275;n.award_xp('story',25,'Recovered clue');snapshot=n.get_campaign_snapshot();assert n.active_character['xp_tracker']['xp_total']==300 and n.active_character['xp_tracker']['pending_level_up'];assert snapshot['characters'][pid]=={'other':'keep'};assert (path.parent/'.legacy-backups'/(path.name+'.v0')).read_bytes()==original
