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
    for token in ('apply_turn', 'expected_revision', 'already_applied', 'receipt', 'generate_dungeon', 'dungeon_map', 'never award combat XP again'):
        assert token.lower() in text.lower()
    assert '.venv/bin/python scripts/pliny_agent.py' in text
    assert len(text.split()) <= 800
    text += (paths[0].parent/'references/host.md').read_text()
    text += (paths[0].parent/'references/guest.md').read_text()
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


def test_live_shell_turn_retry_rollback_generation_and_navigation(agent):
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
    retired = call("turn", {"turn_key":"old","expected_revision":1,
        "operations":[{"method":"discover_dungeon","args":["temple"]}]},cid,success=False)
    assert "Unsupported turn operation" in retired["error"]
    # Real on-demand generation: one stable event, exact reasoned retry, no reroll.
    roll = turn('search', [{'method':'generate_dungeon','args':['road-search'],'kwargs':{'place_type':'mine'}}],1)
    repeat = turn('search', [{'method':'generate_dungeon','args':['road-search'],'kwargs':{'place_type':'mine'}}],1)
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


@pytest.mark.parametrize("directory", [".agents/skills/pliny-dm", ".claude/skills/pliny-dm", "skills/pliny-dm"])
def test_isolated_procedure_manifest(directory, tmp_path):
    import re
    from scripts.sync_agent_skills import PACKAGES, verify
    for package in PACKAGES:
        shutil.copytree(ROOT/package, tmp_path/package)
    package = tmp_path / directory
    index = (package/'SKILL.md').read_text()
    links = re.findall(r'\]\((references/[^)]+)\)', index)
    assert len(set(links)) >= 12
    assert all((package/link).is_file() for link in links)
    assert not verify(tmp_path)
    path = package/'references/guest.md'
    path.unlink()
    assert verify(tmp_path) == [path]
    if directory != PACKAGES[0]:
        assert not verify(tmp_path, write=True)
    path.write_text('outdated')
    assert path in verify(tmp_path) or directory == PACKAGES[0]


def test_operation_document_is_current():
    from scripts.document_operations import render
    assert render() == (ROOT/'docs/AGENT_OPERATIONS.md').read_text()


def test_discover_validate_and_compact_external(agent):
    call, root = agent
    cid = call("create", {"campaign_name":"Temple", "starting_region":"aegyptus","master_seed":79})["campaign_id"]
    def read(method, *args, **kwargs):
        return call("read",dict(method=method,args=list(args),kwargs=kwargs),cid)["result"]

    before = read("snapshot")
    rows = read("operations","witness temple")["operations"]
    assert {row["method"] for row in rows} == {"record_npc","record_location","establish_office",
                                             "record_incident","report_incident","local_inquiry",
                                             "scene_brief","record_claim","record_knowledge"}
    rows=[row for row in rows if row["method"] in {"record_npc","record_location"}]
    ops = [row["example"]["operations"][0] for row in rows]
    assert all([p["name"] for p in row["parameters"]][-1]=="data" for row in rows)
    roll = {"method":"generate_dungeon","args":["seeded-event"]}
    check = read("validate_operations",ops+[roll],expected_revision=0)
    assert not check["committed"] and "random results" in check["checks"][-1]["unresolved"]
    for bad in ({"method":"record_npc","args":["missing"]},{"method":"unlisted"},
                {"method":"start_regional_encounter","args":["x"],"kwargs":{"_prepared_ids":[]}}):
        call("read",{"method":"validate_operations","args":[[bad]],"kwargs":{"expected_revision":0}},cid,success=False)
    assert read("snapshot")==before
    call("turn", dict(turn_key="scene",expected_revision=0,operations=ops),cid)
    delta = read("compact",since_revision=0,turn_key="scene")
    assert delta["changes"] == [delta["receipt"]] and not delta["full_refresh"]
    assert read("compact",since_revision=99)["full_refresh"]
    assert read("compact",since_revision=1)["changes"] == []
    pc = {"method":"create_character","args":["Titus","miles","romani"],"kwargs":{
        "ability_scores":{"method":"standard_array","base_scores":dict(zip(
        ("strength","dexterity","constitution","intelligence","wisdom","charisma"),(15,14,13,12,10,8)))},
        "equipment":["gladius"]}}
    call("turn",dict(turn_key="pc",expected_revision=1,operations=[pc]),cid)
    call("turn",dict(turn_key="fight",expected_revision=2,operations=[
        {"method":"start_regional_encounter","args":["court"],"kwargs":{"count":1}}]),cid)
    brief = read("compact",since_revision=1)
    full = read("encounter","court")
    assert brief["current_actor"] in full["actors"] and brief["encounter_key"]=="court"
    assert len(json.dumps(brief)) < len(json.dumps(full))
    for aid, actor in full["actors"].items():
        for field in ("hp_current","ac","spell_slots"):
            assert brief["actors"][aid][field] == actor[field]
        assert brief["actors"][aid]["actions"] == sorted(actor["actions"])
    assert len(brief["changes"]) == 2


def test_pending_decision_crash_and_conflict(agent):
    call, root = agent
    cid = call("create", {"campaign_name":"First"})["campaign_id"]
    other = call("create", {"campaign_name":"Second"})["campaign_id"]
    def journal(action, body, *, campaign=cid, ok=True):
        p = subprocess.run([sys.executable,str(ROOT/"scripts/pliny_decision.py"),action,
            "--campaign",campaign,"--root",str(root)],input=json.dumps(body),capture_output=True,text=True)
        response = json.loads(p.stdout)
        assert response["ok"] == ok, response
        return response.get("result",response)
    ops = [{"method":"set_world_flag","args":["witness", True]}]
    body = dict(expected_revision=0,operations=ops)
    journal("prepare",dict(body,operations=[{"method":"record_npc","args":["x",{"name":"x","api_key":"private"}]}]),ok=False)
    pending = journal("prepare",body)
    key = dict(turn_key=pending["request"]["turn_key"])
    journal("prepare",body,ok=False)
    journal("submit",key,campaign=other,ok=False)
    # Commit externally and drop the response before journal presentation.
    call("turn",pending["request"],cid)
    assert journal("submit",key)["revision"] == 1
    assert journal("submit",key)["delivery"] == "uncertain"
    assert journal("status",{})["committed"]
    journal("discard",key,ok=False)
    journal("ack",key)
    body["expected_revision"]=1
    pending=journal("prepare",body)
    key=dict(turn_key=pending["request"]["turn_key"])
    call("turn",dict(body,turn_key="competing"),cid)
    assert "Stale" in journal("submit",key,ok=False)["error"]
    assert journal("status",{})["turn_key"]==key["turn_key"]
    journal("discard",key)
    body["expected_revision"]=2
    key=dict(turn_key=journal("prepare",body)["request"]["turn_key"])
    assert journal("submit",key)["revision"]==3
    journal("ack",key)
    assert call("status",campaign=cid)["revision"]==3


def test_new_solo_example_and_recovery_hint(agent):
    call,_=agent
    example=json.loads((ROOT/".agents/skills/pliny-dm/references/session.md").read_text()
                       .split("```json\n",1)[1].split("\n```",1)[0])
    assert not call("list")["campaigns"]
    regions=call("options",{"category":"region","compact":True})["result"]["options"]
    assert example["starting_region"] in {region["id"] for region in regions}
    rejected=call("create",{"name":"The Harbour","region":"italia"},success=False)
    assert all(k in rejected["error"] for k in ("campaign_name","starting_region"))
    assert not call("list")["campaigns"]
    created=call("create",example)
    assert created["character_count"]==0
    items=call("options",{"category":"item","compact":True},created["campaign_id"])
    assert items["revision"]==0 and all("blurb" not in row for row in items["result"]["options"])
    assert [c["campaign_id"] for c in call("list")["campaigns"]]==[created["campaign_id"]]


def test_stable_intent_terms_survive_policy_edits(monkeypatch, tmp_path):
    from dm_engine.agent_operations import INTENT_TERMS, POLICIES
    from scripts.pliny_agent import CampaignModeManager, read_handlers

    for name in ("data", "campaigns/templates"):
        shutil.copytree(ROOT / name, tmp_path / name)
    manager = CampaignModeManager(tmp_path)
    manager.create_campaign("Intent terms", master_seed=79)
    discover = read_handlers(manager)["operations"]
    before = manager.get_campaign_snapshot()
    for name in INTENT_TERMS:
        monkeypatch.setitem(POLICIES, name, "Revised guidance.")

    def matches(query, mode=None):
        return {r["method"] for r in discover(query, mode=mode)["operations"]}

    assert matches("witness temple") == {"record_npc", "record_location", "establish_office",
                                         "record_incident", "report_incident", "local_inquiry", "scene_brief", "record_knowledge"}
    assert "campaign_recall" in matches("forgotten clue", "read")
    assert "record_narrative_beat" in matches("promise", "turn")
    assert "campaign_recall" not in matches("testimony", "turn")
    assert "regional_evidence" in matches("archaeology")
    assert "travel_status" in matches("journey")
    assert manager.get_campaign_snapshot() == before


def test_status_misroute_distinguishes_local_save_from_host_readiness(agent):
    call, _ = agent
    cid = call("create", {"campaign_name": "River", "starting_region": "aegyptus"})["campaign_id"]
    before = call("status", campaign=cid)
    error = call("read", {"method": "status"}, cid, success=False)["error"]
    assert "pliny_agent.py status --campaign ID" in error
    assert "pliny_multiplayer.py status --campaign ID" in error
    assert call("status", campaign=cid) == before
