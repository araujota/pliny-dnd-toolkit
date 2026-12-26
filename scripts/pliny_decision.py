"""Optional solo decision journal. Only CampaignModeManager.apply_turn writes game state."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.pliny_agent import CampaignModeManager, emit, request_object, require_keys
from dm_engine.campaign_repository import _atomic_bytes, _lock, matches_turn_receipt
from dm_engine.agent_operations import validate


def reject_credentials(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            if re.search(r"password|credential|authorization|access.token|api.key|host.secret|register.key|private.key",key,re.I):
                raise ValueError("Never include credentials in a decision")
            reject_credentials(nested)
    elif isinstance(value, list):
        for nested in value:
            reject_credentials(nested)
    elif isinstance(value,str) and re.search(r"Bearer\s+\S+|PLINY_\w+\s*=|-----BEGIN .*PRIVATE KEY",value,re.I):
        raise ValueError("Never include credentials in a decision")


def process(manager, action, body):
    directory = manager.dm_engine_dir / ".pliny-decisions"
    directory.mkdir(mode=0o700,exist_ok=True)
    if directory.is_symlink() or (os.name != "nt" and
            (directory.stat().st_mode & 0o077 or directory.stat().st_uid != os.getuid())):
        raise ValueError("Decision directory must be private to the current user")
    path = directory / "pending.json"
    cid = manager.active_campaign_id
    with _lock(directory/"journal.lock"):
        if path.is_symlink():
            raise ValueError("Unsafe journal path")
        def save():
            _atomic_bytes(path,json.dumps(record,allow_nan=False).encode())
        if action == "prepare":
            require_keys(body,allowed=("operations","expected_revision"),required=("operations","expected_revision"))
            if path.exists():
                raise ValueError("Resolve the pending decision before preparing another")
            reject_credentials(body)
            manager._refresh()
            if manager.active_campaign.get("multiplayer",{}).get("enabled"):
                raise ValueError("Use the sealed host connector for multiplayer")
            validate(manager,**body)
            record = {"campaign_id":cid,"phase":"prepared","request":dict(body,turn_key=uuid4().hex)}
            save()
            return record
        if not path.exists():
            raise ValueError("No pending decision")
        record = json.loads(path.read_bytes())
        if record["campaign_id"] != cid:
            raise ValueError("Pending decision belongs to another campaign")
        request = record["request"]
        key = request["turn_key"]
        require_keys(body, allowed=("turn_key",), required=() if action=="status" else ("turn_key",))
        if action != "status" and body["turn_key"] != key:
            raise ValueError("Wrong pending key")
        receipt = manager.get_turn_receipt(key)
        if record["phase"] not in ("prepared", "presented"):
            raise ValueError("Unknown decision phase. Reconcile the journal before proceeding.")
        if record["phase"] == "presented" and receipt is None:
            raise ValueError("Presented decision has no receipt. Reconcile the campaign and journal before proceeding.")
        if receipt is not None and not matches_turn_receipt(receipt, **request):
            raise ValueError("Stored receipt does not match pending request")
        if action == "status":
            return {"phase":record["phase"],"turn_key":key,"committed":receipt is not None,
                    "expected_revision":request["expected_revision"],"revision":manager.active_campaign["revision"]}
        if action == "discard":
            if receipt:
                raise ValueError("A committed decision requires delivery review")
            path.unlink()
            return {"discarded":key}
        if action == "ack":
            if not receipt or record["phase"] != "presented":
                raise ValueError("Review the committed decision first")
            path.unlink()
            return {"delivered":key}
        if record["phase"] == "presented":
            return {"turn_key":key,"delivery":"uncertain","instruction":"Check prior delivery and read original receipt. Do not narrate again automatically."}
        if receipt is None:
            if manager.active_campaign["revision"] != request["expected_revision"]:
                raise ValueError("Stale decision. Read fresh context and explicitly discard before reconsidering.")
            receipt = manager.apply_turn(**request)
        record["phase"] = "presented"
        save()
        return {"turn_key":key,"revision":receipt["revision"],
                "methods":[op["method"] for op in receipt["operations"]],
                "delivery":"review receipt before narration","read":{"method":"receipt","args":[key]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","submit","status","ack","discard"))
    parser.add_argument("--campaign",required=True)
    parser.add_argument("--root",type=Path,default=ROOT)
    args=parser.parse_args()
    try:
        manager=CampaignModeManager(args.root.resolve())
        manager.enter_mode(args.campaign,select=False)
        emit({"ok":True,"result":process(manager,args.action,request_object())})
        return 0
    except Exception as exc:
        emit({"ok":False,"error":str(exc),"error_type":type(exc).__name__})
        return 1


if __name__=="__main__":
    raise SystemExit(main())
