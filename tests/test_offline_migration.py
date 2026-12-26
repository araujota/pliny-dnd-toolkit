import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from test_build_policy import BUILD,manager,ROOT
from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import CampaignRepository,StateConflict
from scripts.pliny_decision import process
from scripts.pliny_migrate import export,transfer,packet,publish


def fresh(root):
    for name in ("data","campaigns/templates"):
        shutil.copytree(ROOT/name,root/name)
    return root


def test_handoff_and_pending_decision(manager,tmp_path):
    m=manager
    cid=m.active_campaign_id
    pc=m.create_character(**BUILD)["character_id"]
    m.generate_named_npc("keeper",level=3)
    m.generate_dungeon("gate",type_id="aegyptus_dungeon",size="small",player_ids=[pc])
    m.enter_dungeon("gate")
    m.apply_turn("mark",m.get_campaign_snapshot()["revision"],[dict(method="set_world_flag",args=["mark"])])
    original=m.get_campaign_snapshot()
    pending=process(m,"prepare",dict(expected_revision=original["revision"],
                                   operations=[dict(method="set_world_flag",args=["resume"])]))
    dest=fresh(tmp_path/"dest")
    bundle=tmp_path/"move.pliny"
    ticket=tmp_path/"request.pliny"
    proof=tmp_path/"release.pliny"
    def cli(action,root,*opts,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/"scripts/pliny_migrate.py"),action,"--root",str(root),"--bundle",
                         str(bundle),*map(str,opts)],capture_output=True,text=True)
        assert p.returncode==(0 if ok else 1),p.stdout+p.stderr
        return json.loads(p.stdout)
    summary=cli("export",tmp_path,"--campaign",cid)
    assert summary["rooms"] and summary["npcs"] and summary["pending"] and summary["receipts"]
    assert cli("preview",dest)==summary
    cli("prepare",dest,"--ticket",ticket)
    cli("activate",dest,"--proof",proof,"--confirm",cid,ok=False)
    cli("retire",tmp_path,"--ticket",ticket,"--proof",proof,"--confirm",cid)
    with pytest.raises(StateConflict,match="retired"):m.set_world_flag("duplicate")
    cli("activate",dest,"--proof",proof,"--confirm",cid)
    cli("activate",dest,"--proof",proof,"--confirm",cid,ok=False)
    for path in [bundle,ticket,proof,dest/"campaigns"/(cid+".json"),dest/".pliny-decisions/pending.json"]:
        if os.name!="nt":assert path.stat().st_mode & 0o077==0
    restored=CampaignModeManager(dest)
    restored.enter_mode(cid,select=False)
    assert restored.get_campaign_snapshot()==original
    process(restored,"submit",{"turn_key":pending["request"]["turn_key"]})
    assert restored.get_campaign_snapshot()["game_state"]["world_flags"]["resume"]


def test_cancel_after_failed_publish(manager,tmp_path,monkeypatch):
    m=manager
    cid=m.active_campaign_id
    dest=fresh(tmp_path/"new")
    bundle,ticket,proof,cancel=[tmp_path/n for n in ("bundle","ticket","proof","cancel")]
    export(tmp_path,cid,bundle)
    transfer(dest,"prepare",bundle,ticket=ticket)
    transfer(tmp_path,"retire",bundle,ticket=ticket,proof=proof,confirm=cid)
    with monkeypatch.context() as patch:
        def fail(*a):raise OSError("disk full")
        patch.setattr(CampaignRepository,"_write",fail)
        with pytest.raises(OSError):transfer(dest,"activate",bundle,proof=proof,confirm=cid)
    assert not (dest/"campaigns"/(cid+".json")).exists()
    transfer(dest,"cancel",bundle,proof=cancel,confirm=cid)
    transfer(tmp_path,"rollback",bundle,proof=cancel,confirm=cid)
    m.set_world_flag("resumed")
    with pytest.raises(FileNotFoundError):transfer(dest,"activate",bundle,proof=proof,confirm=cid)


def test_refuse_hosted_corrupt_and_stale(manager,tmp_path):
    m=manager
    cid=m.active_campaign_id
    dest=fresh(tmp_path/"dest")
    bundle,ticket,proof=[tmp_path/n for n in ("bundle","ticket","proof")]
    export(tmp_path,cid,bundle)
    new=packet(bundle,"bundle")
    new["version"]=2
    publish(tmp_path/"future",new)
    with pytest.raises(StateConflict):transfer(dest,"preview",tmp_path/"future")
    transfer(dest,"prepare",bundle,ticket=ticket)
    m.set_world_flag("changed")
    with pytest.raises(StateConflict):transfer(tmp_path,"retire",bundle,ticket=ticket,proof=proof,confirm=cid)
    assert not proof.exists()
    bundle.write_bytes(bundle.read_bytes().replace(b'"version": 1',b'"version": 8',1))
    with pytest.raises(StateConflict):transfer(dest,"preview",bundle)
    m._repository().transact(lambda d:d.update(multiplayer={"enabled":True,"code":"private"}),multiplayer=True)
    with pytest.raises(StateConflict):export(tmp_path,cid,tmp_path/"hosted")
    assert not (tmp_path/"hosted").exists()


def test_private_configuration_and_mismatched_destination(manager,tmp_path):
    m=manager
    cid=m.active_campaign_id
    first=fresh(tmp_path/"first")
    second=fresh(tmp_path/"second")
    bundle,ticket,proof,other=[tmp_path/n for n in ("bundle","ticket","proof","other")]
    export(tmp_path,cid,bundle)
    transfer(first,"prepare",bundle,ticket=ticket)
    transfer(second,"prepare",bundle,ticket=other)
    transfer(tmp_path,"retire",bundle,ticket=ticket,proof=proof,confirm=cid)
    with pytest.raises(StateConflict,match="another transfer"):
        transfer(second,"activate",bundle,proof=proof,confirm=cid)
    transfer(first,"activate",bundle,proof=proof,confirm=cid)
    dest=CampaignModeManager(first)
    dest.enter_mode(cid,select=False)
    dest.set_extension("host","bot_token","synthetic")
    with pytest.raises(StateConflict,match="private hosting"):
        export(first,cid,tmp_path/"private")
    assert not (tmp_path/"private").exists()


@pytest.mark.parametrize("action", ["prepare", "retire", "cancel"])
@pytest.mark.parametrize("conflict", ["occupied", "missing-directory"])
def test_packet_conflicts_precede_authority_changes(manager, tmp_path, action, conflict):
    cid = manager.active_campaign_id
    dest = fresh(tmp_path / "dest")
    bundle, ticket, blocked = (tmp_path / name for name in ("bundle", "ticket", "blocked"))
    process(manager, "prepare", dict(expected_revision=manager.get_campaign_snapshot()["revision"],
                                     operations=[dict(method="set_world_flag", args=["later", True])]))
    export(tmp_path, cid, bundle)
    if action != "prepare":
        transfer(dest, "prepare", bundle, ticket=ticket)
    if conflict == "occupied":
        publish(blocked, {"unrelated": True})
    else:
        blocked = tmp_path / "absent" / "out"
    local = dest / ".pliny-decisions" / (cid + ".ticket")
    journal = tmp_path / ".pliny-decisions/pending.json"
    paths = [manager._repository().path, journal, local, blocked]

    def state():
        return [p.read_bytes() if p.exists() else None for p in paths]

    before = state()
    with pytest.raises(StateConflict):
        transfer(tmp_path if action == "retire" else dest, action, bundle,
                 ticket=blocked if action == "prepare" else ticket, proof=blocked, confirm=cid)
    assert state() == before


@pytest.mark.parametrize("version", [True, 1.0])
def test_transfer_packet_version_is_strict(tmp_path, version):
    path = tmp_path / "packet"
    publish(path, {"version": version, "kind": "ticket"})
    with pytest.raises(StateConflict, match="format"):
        packet(path, "ticket")


def test_verify_checks_receipts_and_private_journal_without_printing_them(manager, tmp_path):
    cid = manager.active_campaign_id
    manager.apply_turn("quiet", manager.get_campaign_snapshot()["revision"], [
        dict(method="record_npc", args=["keeper", {"name": "Keeper", "secret": "DECOY-716"}])])
    process(manager, "prepare", dict(expected_revision=manager.get_campaign_snapshot()["revision"],
                                    operations=[dict(method="set_world_flag", args=["SECRET-PLAN", True])]))
    dest = fresh(tmp_path / "dest")
    bundle, ticket, proof = (tmp_path / n for n in ("bundle", "ticket", "proof"))
    summary = export(tmp_path, cid, bundle)
    transfer(dest, "prepare", bundle, ticket=ticket)
    with pytest.raises(StateConflict, match="absent"):
        transfer(dest, "verify", bundle)
    transfer(tmp_path, "retire", bundle, ticket=ticket, proof=proof, confirm=cid)
    with pytest.raises(StateConflict, match="differs"):
        transfer(tmp_path, "verify", bundle)
    transfer(dest, "activate", bundle, proof=proof, confirm=cid)
    save = dest / "campaigns" / (cid + ".json")
    journal = dest / ".pliny-decisions/pending.json"
    before = save.read_bytes(), journal.read_bytes()
    result = subprocess.run([sys.executable, str(ROOT / "scripts/pliny_migrate.py"), "verify",
                             "--root", str(dest), "--bundle", str(bundle)],
                            capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == dict(summary, verified=True)
    assert not any(word in result.stdout + result.stderr for word in ("DECOY-716", "SECRET-PLAN"))
    assert before == (save.read_bytes(), journal.read_bytes())
    journal.write_bytes(before[1].replace(b"SECRET-PLAN", b"NEW-PLAN"))
    with pytest.raises(StateConflict, match="Pending decision differs"):
        transfer(dest, "verify", bundle)
    journal.unlink()
    with pytest.raises(StateConflict, match="Pending decision differs"):
        transfer(dest, "verify", bundle)
    CampaignRepository(save).transact(lambda d: d["game_state"].update(session_count=4))
    with pytest.raises(StateConflict, match="Saved campaign differs"):
        transfer(dest, "verify", bundle)


def test_release_after_interrupted_publish_is_recoverable(manager, tmp_path, monkeypatch):
    from scripts import pliny_migrate
    cid = manager.active_campaign_id
    dest = fresh(tmp_path / "dest")
    bundle, ticket, proof = (tmp_path / n for n in ("bundle", "ticket", "proof"))
    export(tmp_path, cid, bundle)
    transfer(dest, "prepare", bundle, ticket=ticket)
    with monkeypatch.context() as patch:
        def fail(*args):
            raise OSError("simulated full disk")
        patch.setattr(pliny_migrate, "publish", fail)
        with pytest.raises(OSError):
            transfer(tmp_path, "retire", bundle, ticket=ticket, proof=proof, confirm=cid)
    with pytest.raises(StateConflict, match="retired"):
        manager.set_world_flag("unsafe")
    for _ in range(2):
        transfer(tmp_path, "retire", bundle, ticket=ticket, proof=proof, confirm=cid)
    transfer(dest, "activate", bundle, proof=proof, confirm=cid)
    assert transfer(dest, "verify", bundle)["verified"]


@pytest.mark.parametrize("finish", ["activate", "rollback"])
def test_campaign_picker_lists_only_current_authority(manager, tmp_path, finish):
    cid = manager.active_campaign_id
    dest = fresh(tmp_path / "new")
    bundle, ticket, release, cancel = (tmp_path / name for name in ("bundle", "ticket", "release", "cancel"))

    def listed(root):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/pliny_agent.py"), "list",
                                 "--root", str(root)], capture_output=True, text=True, check=True)
        return [row["campaign_id"] for row in json.loads(result.stdout)["campaigns"]]

    export(tmp_path, cid, bundle)
    transfer(dest, "prepare", bundle, ticket=ticket)
    assert listed(tmp_path) == [cid] and not listed(dest)
    transfer(tmp_path, "retire", bundle, ticket=ticket, proof=release, confirm=cid)
    assert not listed(tmp_path) and not listed(dest)
    assert manager._repository().path.exists()
    if finish == "activate":
        transfer(dest, "activate", bundle, proof=release, confirm=cid)
        assert not listed(tmp_path) and listed(dest) == [cid]
    else:
        transfer(dest, "cancel", bundle, proof=cancel, confirm=cid)
        transfer(tmp_path, "rollback", bundle, proof=cancel, confirm=cid)
        assert listed(tmp_path) == [cid] and not listed(dest)
