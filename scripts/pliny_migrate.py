"""Owner-operated, offline, destination-bound campaign handoff. No network access."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"src"))
from scripts.pliny_decision import reject_credentials
from dm_engine.campaign_repository import (
    CampaignRepository, SCHEMA_VERSION, StateConflict, _atomic_bytes, _lock,
    snapshot_digest, validate_campaign,
)
from dm_engine.encounter_director import EncounterDirector

VERSION=1


def check(test,message):
    if not test:
        raise StateConflict(message)


def private(path):
    check(not path.is_symlink(),"Refusing a symbolic link")
    if os.name!="nt":
        info=path.stat()
        check(info.st_uid==os.getuid() and not info.st_mode & 0o077,"Require owner-only file permissions")


def load(path):
    private(path)
    return json.loads(path.read_bytes())


def write(path,data):
    _atomic_bytes(path,json.dumps(data,ensure_ascii=False,allow_nan=False).encode())


def digest(value):
    return snapshot_digest({"payload":value})


def preflight(path, payload):
    """Check known output conflicts before changing the local authority or ticket."""
    check(not path.is_symlink() and path.parent.is_dir(), "Invalid output path")
    record = {"payload": payload, "digest": digest(payload)}
    if path.exists():
        check(path.is_file(), "Output already exists")
        try:
            existing = load(path)
        except (ValueError, OSError) as exc:
            raise StateConflict("Output already exists") from exc
        check(existing == record, "Output already exists")
        return None
    return record


def publish(path,payload):
    """Recheck after the commit. Hard-link creation still prevents racing overwrites."""
    record = preflight(path, payload)
    if record is None:
        return
    temp=path.with_name(".transfer-"+uuid4().hex)
    try:
        write(temp,record)
        os.link(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def packet(path,kind):
    doc=load(path)
    data=doc["payload"]
    check(doc["digest"]==digest(data),"Transfer integrity failed")
    check(type(data["version"]) is int and data["version"]==VERSION and data["kind"]==kind,"Unsupported transfer format")
    return data


def repository(root,cid):
    check(isinstance(cid,str) and re.fullmatch(r"campaign_[A-Za-z0-9_-]+",cid),"Invalid campaign ID")
    repo=CampaignRepository(root/"campaigns"/(cid+".json"))
    check((root/"data/world/regions.json").is_file() and (root/"campaigns/templates/campaign_template.json").is_file(),"Incompatible toolkit root")
    check(not repo.path.is_symlink() and not repo.path.parent.is_symlink(),"Unsafe campaign path")
    return repo


@contextmanager
def locked(root,repo):
    directory=root/".pliny-decisions"
    directory.mkdir(mode=0o700,exist_ok=True)
    private(directory)
    journal=directory/"pending.json"
    check(not journal.is_symlink(),"Unsafe pending decision")
    with _lock(directory/"journal.lock"), _lock(repo.lock_path):
        yield journal,directory/(repo.path.stem+".ticket")


def reject_host_config(value):
    if isinstance(value,dict):
        for k,v in value.items():
            field=re.sub("[^a-z0-9]","",k.lower())
            if field in {"hostsecret","registerkey","telegramtoken","bottoken","apikey","token",
                         "ownerkey","invitecode","roomid","password","relayurl","authkey"}:
                raise StateConflict("Remove private hosting configuration before moving a campaign")
            reject_host_config(v)
    elif isinstance(value,list):
        for v in value:
            reject_host_config(v)


def inspect(root,bundle):
    data=bundle["campaign"]
    cid=data["campaign_id"]
    repository(root,cid)
    check(type(data["schema_version"]) is int and data["schema_version"]==SCHEMA_VERSION and data["state_digest"]==snapshot_digest(data),
          "Unsupported schema or campaign integrity failure")
    check(type(data["revision"])==int and data["revision"]>=0,"Invalid revision")
    check(data["settings"].get("rules_version","2.0.0-pliny")=="2.0.0-pliny","Incompatible rules")
    check(not data.get("multiplayer") and not data.get("retired_transfer"),"Hosted or retired authority")
    reject_credentials(bundle)
    reject_host_config(bundle)
    validate_campaign(data)
    gs=data["game_state"]
    from copy import deepcopy
    d=EncounterDirector(deepcopy(data),root/"data")
    roster=data["characters"]["roster"]
    for row in roster:
        d.actor(row["character_id"])
    for key,actor in d.actors.items():
        check(key==actor["id"] and actor["campaign_id"]==cid,"NPC identity mismatch")
        d.actor(key)
    for key,entry in d.encounters.items():
        check(entry["key"]==key and entry["state"]["campaign_id"]==cid,"Encounter identity mismatch")
        d.inspect(key)
    for key,site in d.dungeons.items():
        if site.get("schema_version")!=2:
            continue
        cells=site["cells"]
        check(site["key"]==key and site["entry_cell"] in cells and site["cell_count"]==len(cells),"Invalid dungeon")
        for room,cell in cells.items():
            check(cell["id"]==room and all(n in cells and room in cells[n]["links"] for n in cell["links"]),
                  "Invalid room links")
            check(all(i in d.actors for i in cell["enemy_ids"]),"Unknown room opponent")
    if gs.get("active_dungeon"):
        d.dungeon()._current()
    for key,receipt in data.get("turn_receipts",{}).items():
        check(receipt["turn_key"]==key and receipt["revision"]<=data["revision"],"Invalid receipt")
    pending=bundle["pending"]
    if pending is not None:
        request=pending["request"]
        check(pending["campaign_id"]==cid and pending["phase"] in ("prepared","presented"),"Invalid decision")
        saved=data.get("turn_receipts",{}).get(request["turn_key"])
        if saved:
            check(all(saved[k]==v for k,v in request.items()),"Decision receipt mismatch")
        else:
            check(pending["phase"]=="prepared" and request["expected_revision"]==data["revision"],"Stale decision")
    return dict(campaign_id=cid,revision=data["revision"],characters=len(roster),npcs=len(d.actors),
                rooms=sum(len(v.get("cells",{})) for v in d.dungeons.values()),pending=pending is not None,
                receipts=len(data.get("turn_receipts",{})),bundle_id=digest(bundle))


def export(root,cid,path):
    repo=repository(root,cid)
    with locked(root,repo) as (journal,_):
        data=repo._read()[1]
        pending=load(journal) if journal.exists() else None
        if pending and pending["campaign_id"]!=cid:
            pending=None
        bundle=dict(version=VERSION,kind="bundle",campaign=data,pending=pending)
        summary=inspect(root,bundle)
        publish(path,bundle)
        return summary


def transfer(root,action,path,*,ticket=None,proof=None,confirm=None):
    bundle=packet(path,"bundle")
    summary=inspect(root,bundle)
    cid=summary["campaign_id"]
    repo=repository(root,cid)
    with locked(root,repo) as (journal,local):
        if action == "verify":
            check(repo.path.is_file(), "Destination campaign is absent")
            raw = repo._read()[1]
            check(digest(raw) == digest(bundle["campaign"]), "Saved campaign differs from the transfer")
            pending = load(journal) if journal.exists() else None
            if pending and pending["campaign_id"] != cid:
                pending = None
            check(digest(pending) == digest(bundle["pending"]), "Pending decision differs from the transfer")
            return dict(summary, verified=True)
        if action in ("preview","prepare","activate","cancel"):
            check(not repo.path.exists(),"Destination campaign already exists")
            if journal.exists():
                check(action in ("activate","cancel") and bundle["pending"] and load(journal)==bundle["pending"],
                      "Destination has a pending decision")
        if action=="preview":
            return summary
        if action=="prepare":
            if local.exists():
                token=load(local)
                check(token["bundle_id"]==summary["bundle_id"] and token["kind"]=="ticket","Another transfer is pending")
            else:
                token=dict(kind="ticket",version=VERSION,bundle_id=summary["bundle_id"],nonce=uuid4().hex)
                preflight(ticket, token)
                write(local,token)
            publish(ticket,token)
            return summary
        check(confirm==cid,"Confirm the exact campaign ID")
        if action=="retire":
            token=packet(ticket,"ticket")
            check(token["bundle_id"]==summary["bundle_id"],"Ticket does not match bundle")
            marker={"ticket":digest(token),"bundle_id":summary["bundle_id"]}
            release = dict(kind="release", version=VERSION, **marker)
            preflight(proof, release)
            raw=repo._read()[1]
            if raw.get("retired_transfer")!=marker:
                check(raw==bundle["campaign"],"Source changed after export")
                pending=load(journal) if journal.exists() else None
                if pending and pending["campaign_id"]!=cid:
                    pending=None
                check(pending==bundle["pending"],"Pending decision changed after export")
                raw["retired_transfer"]=marker
                raw["state_digest"]=snapshot_digest(raw)
                repo._write(raw)
            if bundle["pending"] and journal.exists() and load(journal)==bundle["pending"]:
                journal.unlink()
            publish(proof, release)
            return dict(summary,retired=True)
        if action=="rollback":
            cancel=packet(proof,"cancel")
            raw=repo._read()[1]
            marker=raw.get("retired_transfer")
            check(marker and marker["bundle_id"]==summary["bundle_id"] and marker["ticket"]==cancel["ticket"],
                  "No matching retirement")
            del raw["retired_transfer"]
            raw["state_digest"]=snapshot_digest(raw)
            check(raw==bundle["campaign"],"Retired source changed")
            if bundle["pending"]:
                check(not journal.exists() or load(journal)==bundle["pending"],"Resolve other pending decision first")
                write(journal,bundle["pending"])
            repo._write(raw)
            return dict(summary,restored=True)
        token=load(local)
        check(token["bundle_id"]==summary["bundle_id"],"Different destination ticket")
        if action=="cancel":
            if token["kind"]=="ticket":
                token=dict(kind="cancel",version=VERSION,ticket=digest(token),bundle_id=summary["bundle_id"])
                preflight(proof, token)
                write(local,token)
            if journal.exists():
                journal.unlink()
            publish(proof,token)
            local.unlink()
            return dict(summary,cancelled=True)
        check(action=="activate" and token["kind"]=="ticket","Missing destination preparation")
        release=packet(proof,"release")
        check(release["ticket"]==digest(token) and release["bundle_id"]==summary["bundle_id"],
              "Release belongs to another transfer")
        if bundle["pending"]:
            write(journal,bundle["pending"])
        try:
            repo._write(bundle["campaign"])
        except BaseException:
            if not repo.path.exists() and bundle["pending"]:
                journal.unlink(missing_ok=True)
            raise
        local.unlink()
        return dict(summary,activated=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["export","preview","prepare","retire","activate","verify","cancel","rollback"])
    p.add_argument("--root",required=True,type=Path)
    p.add_argument("--bundle",required=True,type=Path)
    p.add_argument("--campaign")
    p.add_argument("--ticket",type=Path)
    p.add_argument("--proof",type=Path)
    p.add_argument("--confirm")
    args=p.parse_args()
    try:
        if args.action in ("prepare","retire"):check(args.ticket,"Supply --ticket")
        if args.action in ("retire","activate","cancel","rollback"):check(args.proof,"Supply --proof")
        root=args.root.resolve()
        if args.action=="export":
            result=export(root,args.campaign,args.bundle)
        else:
            result=transfer(root,args.action,args.bundle,ticket=args.ticket,proof=args.proof,confirm=args.confirm)
        print(json.dumps(result))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,IndexError) as error:
        print(json.dumps({"error":str(error) if isinstance(error,StateConflict) else "Invalid or inaccessible transfer data"}))
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
