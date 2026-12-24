"""Live acceptance scenario: a winning spell, blocked commit and lost reply.

Run in disposable checkout. No synthetic HP edits to determine victory; the
real actor/director resolves a trial on a detached snapshot only to identify
which upcoming actual turn is the winning one for fault injection.
"""
from pathlib import Path
exec(Path(__file__).with_name('agent_playtest.py').read_text().split("check('launcher and live CLI',cli)")[0])
from unittest.mock import patch
from dm_engine.encounter_director import EncounterDirector
OUT=BASE/'fault.json'

def scenario():
 n=new('fault-victory');p=pc(n,'Apprentice','rerum_investigator',level=1,ability_scores=CAST_ALLOC,spells=['ictus_invisibilia']);pid=p['character_id'];path=n._repository().path
 # Synthetic legacy save with existing XP and a prior cached PC sheet. Preserve
 # exact original bytes on first write. The player is genuinely near level 2.
 legacy=n.get_campaign_snapshot();legacy.pop('schema_version');legacy.pop('revision');legacy.pop('state_digest',None);row=legacy['characters']['roster'][0];row['xp_tracker']={'xp_total':275,'level':1,'history':[{'source':'legacy','xp_gained':275,'description':'Prior adventure'}],'custom_prior_note':'preserve'};row['combat_state']=n.get_mechanical_actor(pid);original=json.dumps(legacy,indent=2).encode();path.write_bytes(original)
 n=CampaignModeManager(n.dm_engine_dir);n.enter_mode(legacy['campaign_id']);assert path.read_bytes()==original;n.start_regional_encounter('wolf-threat',creature_specs=[{'creature_id':'wolf','rank':'lesser'}]);assert (path.parent/'.legacy-backups'/(path.name+'.v0')).read_bytes()==original
 i=0
 while True:
  e=n.get_mechanical_encounter('wolf-threat');cur=current(e);s=e['state'];revision=n.get_campaign_status()['revision']
  if cur!=pid:
   # At 30 feet the wolf has no legal attack; pass its real turn.
   n.apply_turn('wolf-pass-'+str(i),revision,[{'method':'advance_combat_turn','args':['wolf-threat','pass-'+str(i)],'kwargs':{'actor_id':cur,'round_no':s['current_round']}}]);i+=1;continue
  aid='hit-'+str(i);eid=e['enemy_ids'][0];args=['wolf-threat',aid,pid,eid,'ictus_invisibilia'];trial=EncounterDirector(n.get_campaign_snapshot(),n.dm_engine_dir/'data').action(*args,distance_ft=30)
  ops=[{'method':'resolve_combat_action','args':args,'kwargs':{'distance_ft':30}}]
  if trial['encounter_status']=='completed' and trial['defeated']:break
  n.apply_turn('nonwinning-'+str(i),revision,ops);e=n.get_mechanical_encounter('wolf-threat');n.apply_turn('advance-'+str(i),n.get_campaign_status()['revision'],[{'method':'advance_combat_turn','args':['wolf-threat','advance-'+str(i)],'kwargs':{'actor_id':pid,'round_no':e['state']['current_round']}}]);i+=1;assert i<8
 # Include all planned turn state writes together: no narrative/XP ahead of commit.
 ops += [{'method':'record_narrative_beat','args':[{'beat_id':'wolf-defeated','description':'The wolf fell to celestial darts.'}]},{'method':'set_world_flag','args':['wolf_defeated',True]}]
 baseline=n.get_campaign_snapshot();revision=baseline['revision'];before=n.get_mechanical_actor(pid);assert before['spell_slots'][1][0]>0
 original_bytes=path.read_bytes();real=os.replace
 def reject_write(src,dst):
  if Path(dst)==path:raise OSError('simulated durable write failure')
  real(src,dst)
 with patch('dm_engine.campaign_repository.os.replace',side_effect=reject_write):
  try:n.apply_turn('winning-turn',revision,ops)
  except OSError:pass
  else:raise AssertionError('injected write failure did not stop turn')
 assert path.read_bytes()==original_bytes;assert n.get_campaign_snapshot()==baseline;assert n.get_turn_receipt('winning-turn') is None;assert n.get_mechanical_encounter('wolf-threat')['state']['status']=='active';assert n.get_mechanical_actor(pid)['spell_slots']==before['spell_slots'];assert n.active_character['xp_tracker']['xp_total']==275
 # Commit succeeds; model simulates a lost response. Fresh client has no
 # transcript or previous manager. Inspect original receipt before narrating.
 n.apply_turn('winning-turn',revision,ops);n=CampaignModeManager(n.dm_engine_dir);n.enter_mode(legacy['campaign_id']);receipt=n.get_turn_receipt('winning-turn');assert receipt and receipt['revision']==revision+1
 retry=n.apply_turn('winning-turn',revision,ops);assert retry['already_applied'];assert retry['results']==receipt['results'] and n.get_campaign_status()['revision']==revision+1
 assert rejected(lambda:n.apply_turn('winning-turn',revision,ops[:-1]));assert rejected(lambda:n.apply_turn('different-stale-turn',revision,[{'method':'set_world_flag','args':['bad',True]}]))
 pcrow=n.get_campaign_snapshot()['characters']['roster'][0];after=n.get_mechanical_actor(pid);assert pcrow['xp_tracker']['xp_total']==300 and pcrow['xp_tracker']['pending_level_up'] and pcrow['character_level']==1;assert after['spell_slots'][1][0]==before['spell_slots'][1][0]-1
 assert len([h for h in pcrow['xp_tracker']['history'] if h.get('source')=='combat'])==1;assert pcrow['xp_tracker']['custom_prior_note']=='preserve';ctx=n.get_turn_context();assert 'XP 300' in ctx and 'pending level-up True' in ctx;assert n.get_mechanical_encounter('wolf-threat')['state']['status']=='completed';assert len(n.get_campaign_snapshot()['narrative_beats'])==1
 # Player accepts actual choice, in a new committed turn.
 r=n.apply_turn('level-choice',n.get_campaign_status()['revision'],[{'method':'apply_level_up','args':['wolf-level'],'kwargs':{'character_id':pid,'subclass_id':'school_of_evocation'}}]);n=reload(n);assert n.active_character['character_level']==2 and not n.active_character['xp_tracker']['pending_level_up'];assert n.get_mechanical_actor(pid)['level']==2
 return {'prior_xp':275,'earned_xp':300,'winning_revision':receipt['revision'],'after_level_revision':r['revision'],'spell_slots_before':before['spell_slots'],'spell_slots_after':after['spell_slots'],'level':2,'backup_byte_exact':True,'fault_rolled_back':True,'lost_reply_recovered':True,'changed_intent_rejected':True,'stale_revision_rejected':True}
check('migrated PC winning spell: failed commit, lost reply, exactly-once XP and level-up',scenario)
OUT.write_text(json.dumps({'checks':rows,'trace':traces,'metrics':dict(COUNTS)},indent=2,ensure_ascii=False))
if any(r['status']=='FAIL' for r in rows):raise SystemExit(1)
