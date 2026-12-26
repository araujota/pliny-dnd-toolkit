from pathlib import Path
# Import helpers only; do not replay the previous campaign.
exec(Path(__file__).with_name('agent_playtest.py').read_text().split("check('launcher and live CLI',cli)")[0])
OUT=BASE/'supplemental.json'
from dm_engine.elemental_affinity import get_region_affinity,resolve_elemental_affinity
from dm_engine.patron_hooks import apply_patron_hour_bonus
from dm_engine.planetary_hour import GameTime, resolve_planetary_hour
from dm_engine.wind_selection import select_wind
from dm_engine.language_learning import resolve_study_check,resolve_immersion_progress,LanguageTier,LanguageState,can_use_ritual_language,apply_tier_advancement
from dm_engine.language_partial import resolve_partial_knowledge
from dm_engine.rules import resolve_ability_check,resolve_saving_throw,resolve_attack,apply_damage

def boss_play():
 n=CampaignModeManager(BASE/'Nile expedition');n.enter_mode()
 if expedition_lost(n):
  raise ValueError('no survivor after expedition')
 party=[c['character_id'] for c in n.active_campaign['characters']['roster'] if n.get_mechanical_actor(c['character_id'])['hp_current']>0];assert party;n.rest_party('roadkeeper-rest',player_ids=party)
 n.set_current_region('italia');n.set_active_character(party[0]);a=n.claim_container_loot('road-cache','small_chest');assert n.claim_container_loot('road-cache','small_chest')['already_claimed'];npc=n.generate_named_npc('roadkeeper-test',level=2,class_id='miles',name='Gaius the Roadkeeper');assert_eq(n.generate_named_npc('roadkeeper-test',level=2,class_id='miles',name='Gaius the Roadkeeper'),npc)
 e=n.start_regional_encounter('road-chief-fight',named_ids=[npc['id']],player_ids=party);assert rejected(lambda:n.set_current_region('aegyptus'));assert rejected(lambda:n.claim_container_loot('duringcombat','small_chest'));n,e,win=fight(n,'road-chief-fight',reload_at=2);assert win,'party defeated (game outcome)';r=n.claim_enemy_loot('road-chief-fight',npc['id'],accessible_remains=True);assert n.claim_enemy_loot('road-chief-fight',npc['id'],accessible_remains=True)['already_claimed'];n.add_session('Defeated the roadkeeper','Italia');n=reload(n);assert n.get_campaign_status()['completed_plot_hooks']==1;return {'party_survivors':len(party),'boss':npc['name'],'loot':r['loot'],'session_count':n.get_campaign_status()['session_count']}
check('outdoor named boss and loot, continued from dungeon survivors',boss_play)

def clip():
 p=new('cli-mechanical');p1=pc(p,'Test Hero',level=6,equipment=['gladius','scutum','lorica_hamata']);root=p.dm_engine_dir
 for f in ('campaign_launcher.py','campaign_cli.py','campaign_mode_manager.py'):shutil.copy(ROOT/f,root/f)
 commands=['/enter','/npc named-1 3 {"class_id":"miles"}','/actor '+p1['character_id'],'/boss boss-1 {"level":3,"class_id":"miles"}','/combat boss-1','/disengage boss-1','/dungeon demo {"size":"small","type_id":"italia_dungeon"}','/dungeonmap demo','/dungeonenter demo','/dungeonlook','/dungeonnote note Entrance marked','/dungeonmove bad 999','/context','/dungeonexit','/quit']
 run=subprocess.run([sys.executable,str(root/'campaign_launcher.py')],input='\n'.join(commands)+'\n',text=True,capture_output=True,cwd='/tmp',timeout=60);(BASE/'cli-mechanical.log').write_text(run.stdout+run.stderr);assert run.returncode==0 and 'Ground-truth links' in run.stdout and 'Entrance marked' in run.stdout and 'Traceback' not in run.stderr
 errors=[l for l in run.stdout.splitlines() if 'Error:' in l];assert len(errors)==1,errors;return '14 commands including named NPC, boss, dungeon, context and invalid move'
check('mechanical live CLI',clip)

def language():
 n=new('language','aegyptus');c=pc(n,'Roman visitor');before=deepcopy(c['languages']);study=resolve_study_check('aegyptiaca','rare',2,15,17);assert study.success and study.new_tier==LanguageTier.CONVERSATIONAL;part=resolve_partial_knowledge('aegyptiaca','rare',2,2,20,24);assert part.success and not part.full_comprehension;imm=resolve_immersion_progress('aegyptiaca','rare',1,2,20,22);assert not imm.success;assert not can_use_ritual_language(LanguageState(tier=LanguageTier.CONVERSATIONAL));assert can_use_ritual_language(LanguageState(tier=LanguageTier.SCHOLARLY));n.learn_language('aegyptiaca',tier='conversational',weeks_studied=1);n=reload(n);assert any(i['language_id']=='aegyptiaca' and i['tier']=='conversational' for i in n.active_character['languages']);return 'successful study resolved and learned proficiency persisted'
check('language study, immersion, partial understanding and ritual gate',language)

def occult():
 n=new('occult');n.set_game_time('Sunday',1,'summer');assert resolve_planetary_hour(GameTime('Sunday',1))=='Sun';assert apply_patron_hour_bonus('sol','Sunday',1,10).final_damage==11;assert resolve_elemental_affinity('fire','fire',3,10).final_damage==13;assert select_wind('italia','summer').wind_id;assert 'Sun' in n.get_turn_context();return 'planetary hour, wind, matching-element and Sol helper work'
check('astrology, elemental affinity and patron helpers',occult)

def patron_live():
 # Use real typed fire spell in actual matching regional element; no monkeypatch.
 region=next(r for r in W.ids('region') if get_region_affinity(r)=='fire');n=new('fire-patron',region);n.set_game_time('Sunday',1,'summer');p=pc(n,'Fire sage','rerum_investigator',level=6,ability_scores=CAST_ALLOC,spells=['ignis_orbis'],patron_id='sol');pid=p['character_id'];e=n.start_regional_encounter('test',creature_specs=[{'creature_id':'wolf','rank':'greater'}]);key=e['key'];
 for i in range(8):
  e=inspect(n,key);cur=current(e)
  if cur==pid:break
  n.advance_combat_turn(key,'skip'+str(i),actor_id=cur,round_no=e['state']['current_round'])
 assert_eq(current(inspect(n,key)),pid);r=n.resolve_combat_action(key,'fire',pid,e['enemy_ids'][0],'ignis_orbis',distance_ft=30);dice=r['rolls']['damage']['total'];expected=(dice+4) if r['rolls']['save']['outcome']=='failure' else (dice+4)//2;assert r['raw']==expected and r['rolls']['world_modifiers']['elemental_delta']==3 and r['rolls']['world_modifiers']['patron_delta']==1, f"{region}, fire spell roll {dice}, save {r['rolls']['save']['outcome']}, raw {r['raw']}; helper requires +3 matching-element damage (Sol +1 separately)"
check('live spell includes elemental affinity and patron effects',patron_live)

def xp_standalone():
 t=XPTracker('test');r=t.add_xp(XPAward('narrative','major_discovery',300));assert_eq(r['level'],2);c=t.apply_level_up('miles');assert_eq(c['hit_dice_size'],'d10');return c
check('XP level-up accepts canonical Pliny class ID',xp_standalone)

def forced_hybrid():
 n=new('hybrid-disabled');n.active_campaign['settings']['hybrid_species_enabled']=False;n.save_campaign();race=W.ids('hybrid')[0];return rejected(lambda:pc(n,'Hybrid',race=race))
check('disabled hybrid species prevents PC creation',forced_hybrid)

def stale_actor():
 n=new('region-actor');p=pc(n);pid=p['character_id'];n.start_regional_encounter('fight',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);n.finish_mechanical_encounter('fight');n.set_current_region('aegyptus');assert_eq(n.get_mechanical_actor(pid)['region_id'],'aegyptus')
check('mechanical actor region follows campaign travel before next fight',stale_actor)

def legacy_spell():
 n=new('alias');p=pc(n,'Wizard','wizard',level=4,ability_scores=CAST_ALLOC,spells=['magic_missile']);assert n.get_rules_data().get_spell('magic_missile');a=n.get_mechanical_actor(p['character_id']);assert 'magic_missile' in a['actions'] or 'ictus_invisibilia' in a['actions'],f"known spells {a['known_spells']}; actions {list(a['actions'])}"
check('legacy spell alias accepted by rules is usable in combat',legacy_spell)

def buy_sell():
 e=EconomyMutator();e.add_coins({'denarius':2});a=e.buy_item('gladius',16);assert a;assert_eq(e.wealth.total_value_cp(),16);assert e.sell_item('unowned-gladius',16)==8;assert_eq(e.wealth.total_value_cp(),24);return 'coin arithmetic correct, but item ownership not checked; standalone API is not an inventory transaction'
check('economy buy/sell arithmetic and ownership boundary',buy_sell)
print('FINAL',Counter(r['status'] for r in rows),COUNTS,flush=True);OUT.write_text(json.dumps({'checks':rows,'trace':traces,'metrics':dict(COUNTS)},indent=2,ensure_ascii=False))

if any(r['status']=='FAIL' for r in rows):raise SystemExit(1)
