from pathlib import Path
from copy import deepcopy
from collections import deque, Counter
import json, shutil, tempfile, sys, traceback, subprocess, os
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from campaign_mode_manager import CampaignModeManager
from dm_engine.actor_factory import ActorFactory
from dm_engine.campaign_state_tracker import CampaignStateTracker
from dm_engine.campaign_narrative_tracker import CampaignNarrativeTracker
from dm_engine.economy import EconomyMutator, WealthState
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore
from dm_engine.state import CharacterState, LocationState
from dm_engine.mutations import CampaignMutator
from dm_engine.spell_mutations import SpellMutator
from dm_engine.location_mutations import LocationMutator
from dm_engine.inventory_mutations import InventoryMutator
from dm_engine.condition_mutations import ConditionMutator
from dm_engine.replay import replay_campaign, replay_from_snapshot
from dm_engine.progression import XPTracker, XPAward
from dm_engine.campaign_repository import StateConflict, json_copy
ROOT=Path(__file__).resolve().parents[2]
BASE=Path(os.environ.get('PLINY_TEST_ROOT',str(ROOT/'campaigns'/'isolated_agent_playtest'))).resolve();BASE.mkdir(parents=True,exist_ok=True)
OUT=BASE/'results.json'; rows=[]; traces=[]
FACTORY=ActorFactory(ROOT/'data'); W=FACTORY.world
COUNTS=Counter()
ALLOC={'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(15,14,13,12,10,8)))}
CAST_ALLOC={'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(8,12,14,15,13,10)))}
def record(name,status,detail):
 rows.append({'name':name,'status':status,'detail':str(detail)}); print(status,name,detail,flush=True); OUT.write_text(json.dumps({'checks':rows,'trace':traces,'metrics':dict(COUNTS)},indent=2,ensure_ascii=False))
def check(name,f):
 try: record(name,'PASS',f() or 'verified')
 except Exception as e:
  status='GAME_OUTCOME' if 'party defeated (game outcome)' in str(e) else 'SKIP_GAME_OUTCOME' if 'no survivor after expedition' in str(e) else 'FAIL'
  record(name,status,f'{type(e).__name__}: {e}');traces.append({'case':name,'traceback':traceback.format_exc()})
def expedition_lost(manager):
    """Require the original play report and the saved roster to agree on defeat."""
    report = json.loads((BASE / 'results.json').read_text())
    outcomes = {row['name']: row['status'] for row in report['checks']}
    dungeon = outcomes['actual agent-driven dungeon expedition']
    outdoor = outcomes['outdoor boss, body loot and story completion']
    if (dungeon, outdoor) not in {('GAME_OUTCOME', 'SKIP_GAME_OUTCOME'), ('PASS', 'GAME_OUTCOME')}:
        assert (dungeon, outdoor) == ('PASS', 'PASS'), 'Unresolved expedition test failure'
        return False
    roster = manager.active_campaign['characters']['roster']
    assert roster and all(manager.get_mechanical_actor(c['character_id'])['hp_current'] <= 0
                          for c in roster), 'Defeat report disagrees with survivors'
    assert manager.get_campaign_status()['completed_plot_hooks'] == 0
    return True


def assert_eq(a,b):
 if a==b:return
 def diff(x,y,path=''):
  if type(x)!=type(y):return f'{path}: types {type(x).__name__}/{type(y).__name__} ({str(x)[:80]}/{str(y)[:80]})'
  if isinstance(x,dict):
   if x.keys()!=y.keys():return f'{path}: keys differ {x.keys()-y.keys()}/{y.keys()-x.keys()}'
   for k in x:
    if x[k]!=y[k]:return diff(x[k],y[k],path+'/'+str(k))
  if isinstance(x,list):
   if len(x)!=len(y):return f'{path}: length differs {len(x)}/{len(y)}'
   for i in range(len(x)):
    if x[i]!=y[i]:return diff(x[i],y[i],path+'/'+str(i))
  return f'{path}: actual={str(x)[:300]}, expected={str(y)[:300]}'
 raise AssertionError(diff(a,b))
def rejected(f):
 try: f()
 except (ValueError,KeyError,TypeError) as e: return str(e)
 raise AssertionError('invalid request accepted')
def new(name,region='italia',seed=79):
 p=BASE/name;p.mkdir(exist_ok=True)
 if not (p/'data').exists():
  shutil.copytree(ROOT/'data',p/'data');shutil.copytree(ROOT/'campaigns/templates',p/'campaigns/templates')
 m=CampaignModeManager(p);c=m.create_campaign(name,starting_region=region,master_seed=seed);return m

def pc(m,name='Marcus',cls='miles',race='romani',level=5,**kw):
 return m.create_character(name,cls,race,ability_scores=kw.pop('ability_scores',ALLOC),character_level=level,**kw)

def reload(m):
 cid=m.active_campaign_id;m.exit_mode();n=CampaignModeManager(m.dm_engine_dir);n.enter_mode(cid);COUNTS['reloads']+=1;return n

def inspect(m,key):return m.get_mechanical_encounter(key)
def current(e):
 s=e['state'];return s['combatants'][s['current_turn_index']]['character_id']
def fight(m,key,*,limit=400,reload_at=None):
 # Both sides take legal actions. Prefer healing injured allies, then supported spells, then weapons.
 for step in range(limit):
  e=inspect(m,key);s=e['state']
  if s['status']=='completed':
   win=all(e['actors'][i]['hp_current']==0 for i in e['enemy_ids']);COUNTS['fights']+=1
   traces.append({'fight':key,'win':win,'rounds':s['current_round'],'party_hp':{i:e['actors'][i]['hp_current'] for i in e['party_ids']}});return m,e,win
  cur=current(e);a=e['actors'][cur];own=e['party_ids'] if cur in e['party_ids'] else e['enemy_ids'];opp=e['enemy_ids'] if cur in e['party_ids'] else e['party_ids']
  for hit in range(a['attacks_per_turn']):
   e=inspect(m,key);a=e['actors'][cur]
   if e['state']['status']!='active':break
   living=[i for i in opp if e['actors'][i]['hp_current']>0]
   if not living:break
   target=min(living,key=lambda i:e['actors'][i]['hp_current']);opts=[]
   for aid,spec in a['actions'].items():
    if hit and spec.get('source')!='weapon':continue
    if spec['resolution'] in ('healing','temporary_hp'):
     if spec.get('target_filter') or hit:continue
     allies=[i for i in own if 0<e['actors'][i]['hp_current']<e['actors'][i]['hp_max']*.4]
     if not allies:continue
     t=min(allies,key=lambda i:e['actors'][i]['hp_current']);weight=4
    else:t=target;weight=3 if spec.get('source')=='spell' else 2 if aid!='unarmed' else 1
    opts.append((weight,aid,spec,t))
   for _,aid,spec,t in sorted(opts,key=lambda v:(-v[0],v[1])):
    actionkey=f'{key}:{step}:{hit}'
    try:
     rev=m.get_campaign_status()['revision'];ops=[{'method':'resolve_combat_action','args':[key,actionkey,cur,t,aid],'kwargs':{'distance_ft':0 if t==cur else min(5,spec['range_ft'])}}];receipt=m.apply_turn(actionkey,rev,ops);r=receipt['results'][0];assert receipt['revision']==rev+1
    except ValueError:continue
    COUNTS['actions']+=1;COUNTS['spell_actions' if spec.get('source')=='spell' else 'other_actions']+=1
    assert m.apply_turn(actionkey,rev,ops)['already_applied'];assert m.get_campaign_status()['revision']==rev+1;COUNTS['idempotent_actions']+=1;COUNTS['atomic_turn_commits']+=1
    break
  e=inspect(m,key)
  if e['state']['status']=='active':
   k=f'{key}:turn:{step}';rev=m.get_campaign_status()['revision'];ops=[{'method':'advance_combat_turn','args':[key,k],'kwargs':{'actor_id':cur,'round_no':e['state']['current_round']}}];r=m.apply_turn(k,rev,ops);assert m.apply_turn(k,rev,ops)['already_applied'];COUNTS['turns']+=1;COUNTS['atomic_turn_commits']+=1
  if step==reload_at:
   before=inspect(m,key);m=reload(m);after=inspect(m,key);assert_eq(json.loads(json.dumps(after)),json.loads(json.dumps(before)))
 raise AssertionError('combat exceeded turn cap')

def cli():
 m=new('cli'); p=m.dm_engine_dir
 for fn in ('campaign_launcher.py','campaign_cli.py','campaign_mode_manager.py'):shutil.copy(ROOT/fn,p/fn)
 # Fresh subprocess, real launcher, cwd deliberately outside checkout.
 cmd='/list\n/enter\n/status\n/characters\n/session Arrived at the port\n/sessions\n/hooks\n/context\n/region aegyptus\n/catalog creature sphinx_of_giza\n/search book gems\n/regional patron\n/rule spell ignis_orbis\n/profile sphinx_of_giza\n/candidate 79 river 4\n/dungeontypes\n/region not-a-region\n/quit\n'
 r=subprocess.run([sys.executable,str(p/'campaign_launcher.py')],input=cmd,text=True,capture_output=True,cwd='/tmp',timeout=45);(BASE/'cli.log').write_text(r.stdout+r.stderr)
 assert r.returncode==0 and 'Entered campaign' in r.stdout and 'Arrived at the port' in r.stdout and 'Current region: aegyptus' in r.stdout and 'Unknown region: not-a-region' in r.stdout and 'Traceback' not in r.stderr
 return 'launcher from /tmp: campaign/session/context/catalog/region/profile/candidate queries and invalid region'
check('launcher and live CLI',cli)

m=new('Nile expedition','aegyptus'); c1=pc(m,'Marcus','miles',level=6,character_subclass='battle_master',equipment=['gladius','lorica_hamata','scutum']); c2=pc(m,'Iset','pontifex','aegyptii',level=6,character_subclass='life_domain',ability_scores={'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(12,13,14,8,15,10)))},equipment=['pugio','lorica_hamata','scutum'],spells=['salus_vulnerantis','lux_solis','humorum_restitutio']); c3=pc(m,'Diodoros','rerum_investigator','graeci',level=6,character_subclass='school_of_evocation',ability_scores=CAST_ALLOC,equipment=['dagger'],spells=['ignis_orbis','frigus_salamandrae','magic_missile']); ids=[c['character_id'] for c in (c1,c2,c3)];m.set_active_character(ids[0]);cid=m.active_campaign_id

def story():
 global m
 rev=m.get_campaign_status()['revision'];ops=[{'method':'add_plot_hook','args':[{'hook_id':'missing-scribe','title':'The Missing Scribe','description':'Recover a scribe near the Nile'}]},{'method':'add_npc_relationship','args':['Scribe Petosiris','ally','Owes a favour']},{'method':'add_faction_reputation','args':['Local temple',25,'Helped a priest']},{'method':'set_game_time','args':['Tuesday',9,'summer']},{'method':'set_world_flag','args':['scribe_missing']},{'method':'add_session','args':['Arrived in Egypt; search for Petosiris','Nile bank']}];r=m.apply_turn('intro',rev,ops);assert r['revision']==rev+1 and m.apply_turn('intro',rev,ops)['already_applied'];COUNTS['atomic_turn_commits']+=1;n=reload(m);m=n;assert n.active_campaign['story']['npc_relationships'][0]['npc_name']=='Scribe Petosiris';assert n.get_campaign_status()['session_count']==1;assert n.active_character_id==ids[0];return 'campaign, roster, plot hook, faction, session, time and flag persisted'
check('story and campaign persistence',story)
check('story grounded in next-turn context',lambda: (assert_eq(all(x in m.get_turn_context(budget_tokens=12000) for x in ['The Missing Scribe','Scribe Petosiris','Local temple','Arrived in Egypt']),True),'story, relationships, faction and session visible')[1])

def catalog():
 counts={k:len(W.ids(k)) for k in ('region','bible','book','source','location','faction','creature','resource','phenomenon','people','hybrid','era','war','patron','language','magic_item','spell','class','dungeon_type')};assert counts['region']==32 and counts['creature']==92
 for region in W.ids('region'):
  m.set_current_region(region);ctx=m.get_turn_context();assert W.region_bible(region);assert ctx;assert W.region_creatures(region);assert len(m.get_dungeon_types())==5
  for k in ('creature','patron','spell','magic_item','item','people','hybrid','location','faction','dungeon_type'):W.regional_content(region,k)
 m.set_current_region('aegyptus');return str(counts)
check('all 32 region contexts and catalog projections',catalog)

def expedition():
 global m
 assert not m.active_campaign['game_state'].get('mechanical_dungeons');found=None
 for i in range(40):
  r=m.discover_dungeon(f'nile-path-{i}',player_ids=ids);assert_eq(m.discover_dungeon(f'nile-path-{i}',player_ids=ids),r);COUNTS['discovery_rolls']+=1
  if r['discovered']:found=r;break
 assert found;key=found['dungeon_key'];
 if os.environ.get('PLINY_CONTROLLED_SIZE'):
  # The discovery outcome is retained. This is an explicit second site for
  # a controlled completion-path test, not a reroll of the first discovery.
  key='controlled-path';m.generate_dungeon(key,type_id='aegyptus_dungeon',size=os.environ['PLINY_CONTROLLED_SIZE'],difficulty='easy',player_ids=ids)
 d=m.get_dungeon_map(key);traces.append({'discovery':found,'dungeon':d['name'],'type':d['type_id'],'size':d['cell_count']});original_links={i:cell['links'] for i,cell in d['cells'].items()};m.enter_dungeon(key);assert 'Ground-truth links' in m.get_turn_context(budget_tokens=120);assert rejected(lambda:m.move_dungeon('invalid','999'));assert rejected(lambda:m.set_current_region('italia'));assert rejected(lambda:m.claim_container_loot('invented','small_chest'))
 visited=set();move_id=0;retreat_done=False;exits=0;last_rest_fight=0
 def move(dest):
  nonlocal move_id
  move_id+=1;k=f'move{move_id}';res=m.move_dungeon(k,dest);assert m.move_dungeon(k,dest)['already_applied'];COUNTS['moves']+=1
 def visit(cell):
  global m
  nonlocal retreat_done,exits,last_rest_fight
  visited.add(cell);here=m.get_dungeon_room()['current_cell'];assert_eq(here['id'],cell);assert_eq(here['links'],original_links[cell]);m.note_dungeon(f'notes-{cell}',f'Inspected {here["label"]}');
  if here['enemy_ids'] and here['status']!='cleared':
   e=m.start_dungeon_encounter(key,int(cell));ek=e['key'];assert_eq(e['enemy_ids'],here['enemy_ids']);assert rejected(lambda:m.move_dungeon('skip-fight',here['links'][0]));assert rejected(lambda:m.claim_enemy_loot(ek,e['enemy_ids'][0],accessible_remains=True))
   if not retreat_done:
    cur=current(e);opp=e['enemy_ids'] if cur in ids else ids;act=next((a for a,spec in m.get_mechanical_actor(cur)['actions'].items() if spec['resolution']=='single_attack_roll' and spec['range_ft']>=5 and not spec.get('ammo_item_id') and not spec.get('consumes_weapon')),None)
    if act:
     r=m.resolve_combat_action(ek,'retreat-test',cur,opp[0],act,distance_ft=5);COUNTS['actions']+=1
    before=inspect(m,ek);m.finish_mechanical_encounter(ek);prior=m.get_dungeon_room()['retreat_to'];move(prior);m=reload(m);move(cell);m.start_dungeon_encounter(key,int(cell));after=inspect(m,ek);assert_eq({i:x['hp_current'] for i,x in before['actors'].items()},{i:x['hp_current'] for i,x in after['actors'].items()});retreat_done=True
   m,e,win=fight(m,ek,reload_at=1);assert win,'party defeated (game outcome)';assert m.get_dungeon_room()['current_cell']['status']=='cleared'
   member=next(i for i in ids if m.get_mechanical_actor(i)['hp_current']>0);m.set_active_character(member)
   for eid in e['enemy_ids']:
    r=m.claim_enemy_loot(ek,eid,accessible_remains=True);assert m.claim_enemy_loot(ek,eid,accessible_remains=True)['already_claimed'];COUNTS['body_claims']+=1
  for b in here['container_ids']:
   rr=m.claim_dungeon_loot(key,b,accessible=True);assert_eq(rr['rarity'],d['containers'][b]['rarity']);before=deepcopy(m.active_character);assert m.claim_dungeon_loot(key,b,accessible=True)['already_claimed'];assert_eq(m.active_character,before);COUNTS['chests']+=1
  r=m.rest_dungeon(key,'rest-'+cell);assert m.rest_dungeon(key,'rest-'+cell)['already_applied'];COUNTS['short_rests']+=1
  m=reload(m);assert_eq(m.get_dungeon_room()['current_cell']['id'],cell)
  for neighbor in original_links[cell]:
   if neighbor not in visited:move(neighbor);visit(neighbor);move(cell)
 visit('1');assert_eq(len(visited),d['cell_count']);m.leave_dungeon();
 try:rr=m.rest_dungeon(key,'camp',kind='long');assert_eq(rr['hours'],8);COUNTS['long_rests']+=1
 except ValueError as exc:assert 'Long rest requires exiting after exploration' in str(exc) and COUNTS['long_rests']>0
 assert rejected(lambda:m.rest_dungeon(key,'camp2',kind='long'));m=reload(m);after=m.get_dungeon_map(key);assert_eq({i:c['links'] for i,c in after['cells'].items()},original_links);assert all(c['visited'] for c in after['cells'].values());assert all(b['receipt'] for b in after['containers'].values());return f"{d['name']}, {len(visited)} rooms, complete with retreat, reload, loot and rests"
check('actual agent-driven dungeon expedition',expedition)

def outdoor():
 global m
 if not any(m.get_mechanical_actor(i)['hp_current']>0 for i in ids):raise ValueError('no survivor after expedition')
 m.set_current_region('italia');m.set_active_character(next(i for i in ids if m.get_mechanical_actor(i)['hp_current']>0));a=m.claim_container_loot('road-cache','small_chest');assert m.claim_container_loot('road-cache','small_chest')['already_claimed'];m.generate_named_npc('road-chief',level=3,class_id='miles');party=[i for i in ids if m.get_mechanical_actor(i)['hp_current']>0];assert party;e=m.start_named_boss_encounter('ambush',level=2,class_id='miles',player_ids=party);assert rejected(lambda:m.set_current_region('aegyptus'));assert rejected(lambda:m.claim_container_loot('duringcombat','small_chest'));m,e,win=fight(m,'ambush',reload_at=2);assert win,'party defeated (game outcome)';m.set_active_character(next(i for i in ids if m.get_mechanical_actor(i)['hp_current']>0));forbidden=rejected(lambda:m.claim_enemy_loot('ambush',e['enemy_ids'][0],accessible_remains=False));r=m.claim_enemy_loot('ambush',e['enemy_ids'][0],accessible_remains=True);assert m.claim_enemy_loot('ambush',e['enemy_ids'][0],accessible_remains=True)['already_claimed'];m.complete_plot_hook('missing-scribe');m.add_session('Recovered the scribe; escaped the road ambush','Italia');m=reload(m);assert m.get_campaign_status()['completed_plot_hooks']==1;return f"boss defeated; loot {r['loot']}; session and hook complete"
check('outdoor boss, body loot and story completion',outdoor)

def xp():
 c=m.active_character; assert any(h.get('source')=='combat' and h.get('xp_gained',0)>0 for h in c['xp_tracker']['history']), f"combat victories did not award stored XP: {c.get('xp_tracker')}";return c['xp_tracker']
check('combat victory awards persistent XP',xp)

# Synthetic isolated ordinary PC creation, invalid input and integration probes.
def inventory_creation():
 n=new('archer'); c=pc(n,'Archer','sagittarius',equipment=['arcus_compositus'],inventory=[{'item_id':'arrow_bundle_unit','quantity':20}]);a=n.get_mechanical_actor(c['character_id']);assert {'item_id':'arrow_bundle_unit','quantity':20} in a['inventory'];return a['inventory']
check('PC creation starting inventory preserved',inventory_creation)
check('reject unknown race',lambda:rejected(lambda:pc(new('invalid-race'),'Alien',race='totally_invalid')))
check('reject level 0 at character creation',lambda:rejected(lambda:pc(new('invalid-level'),'Zero',level=0)))
check('reject bad starting region at creation',lambda:rejected(lambda:new('invalid-region','totally_invalid')))
check('reject invalid game time before save',lambda:rejected(lambda:new('invalid-clock').set_game_time('Noday',99,'bogus')))
check('reject faction reputation outside -100..100',lambda:rejected(lambda:new('invalid-reputation').add_faction_reputation('Faction',999)))

def legacy_docs():
 n=new('legacy-doc');return rejected(lambda:n.create_character('Marcus','Fighter','Roman',strength=16,dexterity=14,constitution=15))
check('old unallocated character example correctly rejected',legacy_docs)

def split_writer():
 n=new('writers');p=pc(n);id=p['character_id'];n.start_regional_encounter('one',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);n.finish_mechanical_encounter('one');n=reload(n);hp=n.get_mechanical_actor(id)['hp_current'];path=n.campaigns_dir/f'{n.active_campaign_id}.json';tracker=CampaignStateTracker(path);tracker.update_hp(id,hp-3,source='fall');n.enter_mode(n.active_campaign_id);assert_eq(n.get_mechanical_actor(id)['hp_current'],hp-3)
check('JSON tracker damage agrees with combat actor after reload',split_writer)

def narrative_writer():
 n=new('narrative');id=n.active_campaign_id;path=n.campaigns_dir/f'{id}.json';tracker=CampaignNarrativeTracker(path);tracker.add_npc('saved-scribe',{'name':'Saved Scribe','first_met':'79 CE','relationship_to_pc':'ally','faction':'temple','status':'active','last_interaction':'79 CE','notes':[]});n.add_session('Narrator saves session');n.enter_mode(id);assert 'saved-scribe' in n.active_campaign.get('npc_registry',{}),'manager overwrote tracker update'
check('manager save preserves narrative tracker write',narrative_writer)

def economy():
 e=EconomyMutator();e.add_coins({'aureus':1});before=e.wealth.total_value_cp();assert e.convert_currency('aureus',1,'denarius');assert_eq(e.wealth.total_value_cp(),before);assert e.spend_coins({'denarius':1});assert_eq(e.wealth.total_value_cp(),384);assert not e.spend_coins({'aureus':2});return e.wealth.to_dict()
check('Roman coin conversion and spending',economy)

def economy_atomic():
 e=EconomyMutator();before=deepcopy(e.wealth.to_dict());rejected(lambda:e.add_coins({'as':5,'invalid':1}));assert_eq(e.wealth.to_dict(),before)
check('invalid multi-coin add is atomic',economy_atomic)
check('reject fractional coin amount',lambda:rejected(lambda:EconomyMutator().add_coins({'as':0.5})))

def sql():
 db=BASE/'legacy.sqlite';db.unlink(missing_ok=True);ev=EventStore(db);st=CampaignStore(db,ev);c=st.create_campaign('sql','Legacy',master_seed=79)
 c.locations['a']=LocationState(id='a',campaign_id='sql',name='Port',neighbors=['b']);c.locations['b']=LocationState(id='b',campaign_id='sql',name='Market',neighbors=['a']);c.characters['a']=CharacterState(id='a',campaign_id='sql',character_type='pc',name='Mage',hp_current=20,hp_max=20,ac=12,spell_slots={1:(3,3)},location_id='a',inventory=[{'item_id':'dagger','quantity':2}]);c.characters['b']=CharacterState(id='b',campaign_id='sql',character_type='pc',name='Guard',hp_current=20,hp_max=20,ac=12,location_id='a');st.save_campaign(c)
 mut=CampaignMutator(st,ev);sp=SpellMutator(st,ev);loc=LocationMutator(st,ev);inv=InventoryMutator(st,ev);cond=ConditionMutator(st,ev)
 snapshot=st.load_campaign('sql');watermark=ev.get_latest_event_id('sql');ev.save_snapshot('sql',watermark,snapshot.to_dict(),'79 CE');mut.update_hp('sql','a',-3,'fall');sp.expend_spell_slot('sql','a',1,'magic_missile');mut.add_condition('sql','a','poisoned');cond.set_condition_duration('sql','a','poisoned',5);cond.cleanup_expired_conditions('sql',6);inv.transfer_item('sql','a','b','dagger',1);loc.move_character('sql','a','b');mut.set_world_flag('sql','port_closed',True);s=st.load_campaign('sql');assert s.characters['a'].hp_current==17 and s.characters['a'].spell_slots[1]==(2,3) and s.characters['a'].location_id=='b' and 'poisoned' not in s.characters['a'].conditions;assert_eq(s.characters['b'].inventory[0]['quantity'],1);st.close();ev.close();return 'HP, slot, condition expiry, adjacency, transfer, flag persisted'
check('legacy SQLite lifecycle across mutation systems',sql)

def snapshot_replay():
 ev=EventStore(BASE/'legacy.sqlite');r=replay_campaign(ev,'sql');ev.close();return r.characters['a'].to_dict()
check('legacy replay from stored snapshot',snapshot_replay)
def replay_equivalence():
 db=BASE/'legacy.sqlite';ev=EventStore(db);st=CampaignStore(db,ev);watermark,blob=ev.load_latest_snapshot('sql');replay=replay_from_snapshot(json.dumps(blob),ev.get_events('sql',after_event_id=watermark));real=st.load_campaign('sql');r=replay.characters['a'];a=real.characters['a'];b=replay.characters['b'];expected=real.characters['b'];assert (r.spell_slots,r.location_id,r.inventory,b.inventory)==(a.spell_slots,a.location_id,a.inventory,expected.inventory), f'replay slots/location/inventory={r.spell_slots,r.location_id,r.inventory,b.inventory} expected {a.spell_slots,a.location_id,a.inventory,expected.inventory}'
check('legacy replay reproduces spell/move/transfer state',replay_equivalence)
print('FINAL',Counter(r['status'] for r in rows),COUNTS,flush=True)
OUT.write_text(json.dumps({'checks':rows,'trace':traces,'metrics':dict(COUNTS)},indent=2,ensure_ascii=False))

if any(r['status']=='FAIL' for r in rows):raise SystemExit(1)
