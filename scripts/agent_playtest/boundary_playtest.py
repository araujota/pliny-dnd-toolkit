from pathlib import Path
exec(Path(__file__).with_name('agent_playtest.py').read_text().split("check('launcher and live CLI',cli)")[0])
OUT=BASE/'boundary.json'
from dm_engine.loot_integration import buy_item_from_campaign,sell_item_from_inventory
from dm_engine.economy import WealthState,COIN_RATES

def context():
 n=CampaignModeManager(BASE/'Nile expedition');n.enter_mode();c=n.active_character;a=n.get_mechanical_actor(c['character_id']);ctx=n.get_turn_context(budget_tokens=12000);(BASE/'outdoor-context.txt').write_text(ctx);assert 'HP ' + str(a['hp_current'])+'/'+str(a['hp_max']) in ctx or 'Hit points: '+str(a['hp_current']) in ctx,f"active character HP {a['hp_current']}/{a['hp_max']} and spell slots absent from character sheet block"
check('current PC HP included in agent context',context)

def story_details():
 n=CampaignModeManager(BASE/'Nile expedition')
 n.enter_mode()
 ctx=n.get_turn_context(budget_tokens=12000)
 expected=['The Missing Scribe','Scribe Petosiris','Local temple','Arrived in Egypt']
 if expedition_lost(n):
  assert 'Recovered the scribe' not in ctx, 'Invented rescue after defeat'
 else:
  assert n.get_campaign_status()['completed_plot_hooks']==1, 'Reported victory lacks completed scribe hook'
  expected.append('Recovered the scribe')
 absent=[x for x in expected if x not in ctx]
 assert not absent,f'missing from context: {absent}'
check('manager-written story appears in narrator context',story_details)

def trade():
 n=new('trade');p=pc(n);n.claim_container_loot('cache','small_chest');c=n.active_character;coins=WealthState.from_dict(c['wealth']).total_value_cp();price=next(COIN_RATES[k] for k,v in c['wealth']['coins'].items() if v>0);r=buy_item_from_campaign(n.active_campaign,c,'gladius',price);assert r['success'];r=sell_item_from_inventory(c,'gladius',10);assert r['success'];n.save_campaign();n=reload(n);assert_eq(n.active_character['inventory'],c['inventory']);assert_eq(n.active_character['wealth'],c['wealth']);return 'inventory and coins persist via helper + explicit manager save'
check('buy/sell inventory integration through explicit JSON save',trade)

def stale_trade():
 n=new('trade-stale');p=pc(n);pid=p['character_id'];n.start_regional_encounter('test',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);n.finish_mechanical_encounter('test');n.claim_container_loot('cache','small_chest');c=n.active_character;price=next(COIN_RATES[k] for k,v in c['wealth']['coins'].items() if v>0);r=buy_item_from_campaign(n.active_campaign,c,'gladius',price);assert r['success'];n.save_campaign();n=reload(n);assert any(i['item_id']=='gladius' for i in n.get_mechanical_actor(pid)['inventory']),'purchase present on saved roster but absent from combat actor inventory'
check('purchase syncs to existing mechanical actor',stale_trade)

def failed_sale():
 c={'inventory':[{'item_id':'gladius','quantity':1}],'wealth':{'coins':{'as':1}}};before=deepcopy(c);rejected(lambda:sell_item_from_inventory(c,'gladius',-10));assert_eq(c,before)
check('invalid sale does not delete item',failed_sale)

def snapshot_double():
 db=BASE/'double.sqlite';db.unlink(missing_ok=True);ev=EventStore(db);st=CampaignStore(db,ev);c=st.create_campaign('double','Double');c.characters['pc']=CharacterState(id='pc',campaign_id='double',character_type='pc',name='PC',hp_current=10,hp_max=10,ac=10);st.save_campaign(c);mut=CampaignMutator(st,ev);mut.add_item('double','pc','gladius',1);c=st.load_campaign('double');ev.save_snapshot('double',ev.get_latest_event_id('double'),c.to_dict(),'79 CE');r=replay_campaign(ev,'double',json.dumps(c.to_dict()));assert_eq(r.characters['pc'].inventory,c.characters['pc'].inventory)
check('explicit replay snapshot does not double-apply historical rewards',snapshot_double)

def active_battle():
 n=new('battle-context');q=pc(n,level=6,equipment=['gladius']);e=n.start_regional_encounter('actual-battle',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);ctx=n.get_turn_context(budget_tokens=12000);assert 'Mechanical combat actual-battle' in ctx;assert current(n.get_mechanical_encounter('actual-battle')) in ctx;return 'active encounter key, initiative-turn owner, inspection hint projected'
check('active combat context',active_battle)

def reject_action():
 n=new('invalid-actions');a=pc(n,'Fighter',level=6,equipment=['gladius']);b=pc(n,'Ally',level=6,equipment=['gladius']);ids=[a['character_id'],b['character_id']];e=n.start_regional_encounter('battle',player_ids=ids,creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);cur=current(inspect(n,'battle'));state=inspect(n,'battle'); opp=state['enemy_ids'] if cur in ids else ids;before=deepcopy(n.active_campaign);bad=next(x for x in ids+opp if x!=cur);rejected(lambda:n.resolve_combat_action('battle','bad1',bad,opp[0],'unarmed',distance_ft=5));rejected(lambda:n.resolve_combat_action('battle','bad2',cur,opp[0],'fake',distance_ft=5));rejected(lambda:n.resolve_combat_action('battle','bad3',cur,opp[0],next(iter(state['actors'][cur]['actions'])),distance_ft=10000));assert_eq(n.active_campaign,before);return 'wrong turn, nonexistent action, out of range rejected with no state change'
check('combat adversarial action rollback',reject_action)

def new_cli():
 p=BASE/'launcher-fresh';p.mkdir(exist_ok=True);shutil.copytree(ROOT/'data',p/'data',dirs_exist_ok=True);shutil.copytree(ROOT/'campaigns/templates',p/'campaigns/templates',dirs_exist_ok=True)
 for f in ('campaign_launcher.py','campaign_cli.py','campaign_mode_manager.py'):shutil.copy(ROOT/f,p/f)
 r=subprocess.run([sys.executable,str(p/'campaign_launcher.py')],input='/create Fresh 79 CE\n/enter\n/status\n/quit\n',text=True,capture_output=True,cwd='/tmp');assert r.returncode==0 and 'Created campaign: Fresh 79 CE' in r.stdout and 'Entered campaign: Fresh 79 CE' in r.stdout;return 'fresh /create and /enter, no manual state edits'
check('README fresh-install launch workflow',new_cli)

def package():
 r=subprocess.run([str(ROOT/'.venv/bin/dm-engine')],text=True,capture_output=True,input='/quit\n',cwd='/tmp',timeout=15);assert r.returncode==0 and 'PLINY HISTORICAL CAMPAIGN SETTING' in r.stdout and 'Hello from dm-engine!' not in r.stdout,'console entry point only prints Hello from dm-engine!'
check('installed source-checkout command-line entry point',package)

def class_aliases():
 n=new('upper-class');found={}
 for raw in ('Wizard','wizard'):
  c=pc(n,raw,raw,level=5,spells=['ignis_orbis'],ability_scores=CAST_ALLOC);a=n.get_mechanical_actor(c['character_id']);found[raw]=(a['class_id'],list(a['actions']))
 assert found['Wizard']==found['wizard'],str(found)
 for raw in ('warlock','paladin','sorcerer'):rejected(lambda:pc(n,raw,raw,level=5))
 return found
check('accepted class aliases preserve class mechanics',class_aliases)

print('FINAL',Counter(r['status'] for r in rows),flush=True);OUT.write_text(json.dumps({'checks':rows,'trace':traces,'metrics':dict(COUNTS)},indent=2,ensure_ascii=False))

if any(r['status']=='FAIL' for r in rows):raise SystemExit(1)
