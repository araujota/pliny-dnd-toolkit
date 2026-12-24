"""Smoke the portable skill's actual shell interface in a disposable campaign.

These are integration tests of the promised transport and state boundary, not
claims that an external model will always obey the skill's narration policy.
"""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / 'scripts/pliny_agent.py'


@pytest.fixture
def agent(tmp_path):
    shutil.copytree(ROOT / 'data', tmp_path / 'data')
    shutil.copytree(ROOT / 'campaigns/templates', tmp_path / 'campaigns/templates')
    def invoke(command, body=None, campaign=None, *, success=True):
        args = [sys.executable, str(BRIDGE), command, '--root', str(tmp_path)]
        if campaign is not None:
            args += ['--campaign', campaign]
        out = subprocess.run(args, input=json.dumps(body or {}), cwd=tmp_path.parent,
                             text=True, capture_output=True, timeout=45)
        assert out.returncode == (0 if success else 1), (out.stdout, out.stderr)
        result = json.loads(out.stdout)
        assert result['ok'] is success
        return result
    return invoke, tmp_path


def test_skill_mirrors_are_identical_and_portable():
    paths = [ROOT / '.agents/skills/pliny-dm/SKILL.md',
             ROOT / '.claude/skills/pliny-dm/SKILL.md', ROOT / 'skills/pliny-dm/SKILL.md']
    raw = paths[0].read_bytes()
    assert all(p.read_bytes() == raw for p in paths)
    text = raw.decode()
    assert text.startswith('---\nname: pliny-dm\ndescription: ')
    assert '\n---\n' in text and len(text.splitlines()) < 500
    for token in ('apply_turn', 'expected_revision', 'already_applied', 'receipt', 'discover_dungeon', 'dungeon_map', 'never award combat XP again'):
        assert token.lower() in text.lower()
    assert '.venv/bin/python scripts/pliny_agent.py' in text
    for token in ('https://rightful-wildcat-756.convex.site', '@plinyndbot',
                  'PLINY_REGISTER_KEY', 'PLINY_HOST_SECRET', 'PLINY_HERMES_API_KEY',
                  'scripts/pliny_multiplayer.py watch --campaign', 'operator-issued',
                  'one bound room per Telegram identity'):
        assert token in text
    for relpath in ('AGENTS.md', 'CLAUDE.md', 'multiplayer/AGENTS.md',
                    'docs/AGENT_SKILLS.md', 'docs/TELEGRAM_MULTIPLAYER.md', 'README.md'):
        guide = (ROOT / relpath).read_text()
        assert 'https://rightful-wildcat-756.convex.site' in guide
        assert '@plinyndbot' in guide
    assert 'uv run python scripts/pliny_agent.py' not in text
    subprocess.run([sys.executable, str(ROOT/'scripts/sync_agent_skills.py')], check=True, capture_output=True)


def test_explicit_selection_no_default_or_config_rewrite(agent):
    call, root = agent
    assert call('list')['campaigns'] == []
    assert call('context', success=False)['error_type'] == 'ValueError'
    a = call('create', {'campaign_name': 'First', 'starting_region': 'italia', 'master_seed': 79})
    b = call('create', {'campaign_name': 'Second', 'starting_region': 'aegyptus', 'master_seed': 80})
    assert len(call('list')['campaigns']) == 2
    cfg = (root/'campaign_mode_config.json').read_bytes()
    got = call('context', campaign=a['campaign_id'])
    assert got['campaign_id'] == a['campaign_id'] and 'revision 0' in got['result']
    assert call('status', campaign=b['campaign_id'])['campaign_name'] == 'Second'
    assert call('context', campaign='missing', success=False)['error_type'] == 'ValueError'
    assert (root/'campaign_mode_config.json').read_bytes() == cfg
    # No write escape hatch from the read dispatcher.
    denied = call('read', {'method': 'set_world_flag', 'args': ['bad', True]}, a['campaign_id'], success=False)
    assert 'Unsupported read' in denied['error']
    assert call('status', campaign=a['campaign_id'])['revision'] == 0


def test_live_shell_turn_retry_rollback_discovery_and_navigation(agent):
    call, root = agent
    a = call('create', {'campaign_name': 'Road', 'starting_region': 'italia', 'master_seed': 79})
    cid = a['campaign_id']
    def turn(key, ops, rev):
        return call('turn', {'turn_key':key, 'expected_revision':rev, 'operations':ops}, cid)
    make_pc = {'method':'create_character','kwargs':{
        'character_name':'Marcus','character_class':'miles','character_race':'romani',
        'ability_scores':{'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(15,14,13,12,10,8)))}, 'equipment':['gladius','scutum']}}
    receipt = turn('setup', [make_pc, {'method':'set_world_flag','args':['arrived',True]}], 0)
    pid = receipt['result']['results'][0]['character_id']
    assert receipt['revision'] == 1
    assert turn('setup', [make_pc, {'method':'set_world_flag','args':['arrived',True]}], 0)['result']['already_applied']
    assert call('read', {'method':'receipt','args':['setup']}, cid)['result']['revision'] == 1
    fail = call('turn', {'turn_key':'bad','expected_revision':1,'operations':[{'method':'set_world_flag','args':['partial',True]},{'method':'set_current_region','args':['invalid']}]}, cid, success=False)
    assert 'Unknown region' in fail['error']
    snapshot = call('read', {'method':'snapshot'}, cid)
    assert snapshot['revision']==1 and 'partial' not in snapshot['result']['game_state']['world_flags']
    assert call('read', {'method':'receipt','args':['bad']}, cid)['result'] is None
    stale = call('turn', {'turn_key':'stale','expected_revision':0,'operations':[{'method':'set_world_flag','args':['stale',True]}]},cid,success=False)
    assert stale['error_type']=='StateConflict'
    changed = call('turn', {'turn_key':'setup','expected_revision':0,'operations':[make_pc]},cid, success=False)
    assert changed['error_type']=='StateConflict'
    # Real on-demand discovery: one stable event, exact reasoned retry, no reroll.
    roll = turn('search', [{'method':'discover_dungeon','args':['road-search']}],1)
    repeat = turn('search', [{'method':'discover_dungeon','args':['road-search']}],1)
    assert repeat['result']['already_applied'] and repeat['result']['results']==roll['result']['results']
    # Make a separate explicit GM site for deterministic navigation-path testing.
    d = turn('site',[{'method':'generate_dungeon','args':['road-cellar'],'kwargs':{'type_id':'italia_dungeon','size':'small','player_ids':[pid]}}],2)
    sheet = d['result']['results'][0]
    assert sheet['cell_count'] in (5,6,7)
    turn('enter',[{'method':'enter_dungeon','args':['road-cellar']}],3)
    here=call('read', {'method':'dungeon_room'},cid)['result']['current_cell']
    assert here['id']=='1'
    move=turn('step',[{'method':'move_dungeon','args':['step-id',here['links'][0]]}],4)
    here2=call('read',{'method':'dungeon_room'},cid)['result']['current_cell']
    assert here2['id']==here['links'][0] and move['revision']==5
    bad=call('turn',{'turn_key':'teleport','expected_revision':5,'operations':[{'method':'move_dungeon','args':['invalid','999']}]},cid,success=False)
    assert call('context',campaign=cid)['revision']==5 and 'Ground-truth links' in call('context',campaign=cid)['result']


def test_shell_agent_real_combat_rewards_and_levelup(agent):
    call,_=agent
    a=call('create',{'campaign_name':'Apprentice','starting_region':'italia','master_seed':85});cid=a['campaign_id'];rev=0
    def turn(key,ops):
        nonlocal rev
        r=call('turn',{'turn_key':key,'expected_revision':rev,'operations':ops},cid)
        old=rev;rev=r['revision'];assert rev==old+1
        duplicate=call('turn',{'turn_key':key,'expected_revision':old,'operations':ops},cid)
        assert duplicate['result']['already_applied'] and duplicate['revision']==rev
        return r['result']['results']
    pc=turn('pc',[{'method':'create_character','kwargs':{'character_name':'Apprentice','character_class':'rerum_investigator','character_race':'romani','ability_scores':{'method':'standard_array','base_scores':dict(zip(('strength','dexterity','constitution','intelligence','wisdom','charisma'),(8,12,14,15,13,10)))},'spells':['ictus_invisibilia']}}])[0]
    pid=pc['character_id']
    turn('story',[{'method':'award_xp','args':['discovery',275,'Found a prior clue']},{'method':'start_regional_encounter','args':['wolf'],'kwargs':{'player_ids':[pid],'creature_specs':[{'creature_id':'wolf','rank':'lesser'}]}}])
    for i in range(10):
        e=call('read',{'method':'encounter','args':['wolf']},cid)['result'];s=e['state']
        if s['status']=='completed':break
        cur=s['combatants'][s['current_turn_index']]['character_id']
        if cur==pid:
            hit=turn(f'action-{i}',[{'method':'resolve_combat_action','args':['wolf',f'hit-{i}',pid,e['enemy_ids'][0],'ictus_invisibilia'],'kwargs':{'distance_ft':30}}])[0]
            if hit['encounter_status']=='completed':break
        # At an established distance of 30 ft the wolf has no valid action;
        # advance its actual turn rather than invent a melee hit.
        turn(f'turn-{i}',[{'method':'advance_combat_turn','args':['wolf',f'advance-{i}'],'kwargs':{'actor_id':cur,'round_no':s['current_round']}}])
    else:pytest.fail('fight did not complete')
    snap=call('read',{'method':'snapshot'},cid)['result'];pcrow=snap['characters']['roster'][0]
    assert pcrow['xp_tracker']['xp_total']==300 and pcrow['xp_tracker']['pending_level_up']
    assert len([h for h in pcrow['xp_tracker']['history'] if h['source']=='combat'])==1
    turn('level',[{'method':'apply_level_up','args':['choice'],'kwargs':{'character_id':pid,'subclass_id':'school_of_evocation'}}])
    actor=call('read',{'method':'actor','args':[pid]},cid)['result'];assert actor['level']==2
    context=call('context',campaign=cid);assert context['revision']==rev and 'XP 300' in context['result']
