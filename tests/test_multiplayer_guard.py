"""Local gate and transactional fault checks, independent of any relay service."""
from pathlib import Path
import shutil
from copy import deepcopy
import pytest
from campaign_mode_manager import CampaignModeManager
from dm_engine.multiplayer_host import Host
from dm_engine.campaign_repository import StateConflict
from dm_engine.campaign_state_tracker import CampaignStateTracker

ROOT=Path(__file__).resolve().parents[1]
ALLOC={"method":"standard_array","base_scores":dict(zip(("strength","dexterity","constitution","intelligence","wisdom","charisma"),(15,14,13,12,10,8)))}


class FakeRelay:
    room_id="fake-room"
    def __init__(self):self.data=None;self.calls=[]
    def call(self,op,**p):
        self.calls.append(op)
        if op=="register":
            if not self.data:self.data={"roomId":self.room_id,"code":p["code"],"seats":[{"id":"owner","characterId":p["characterId"],"name":p["name"],"state":"active"}],"window":None}
        elif op=="open":
            if self.data["window"] is None:self.data["window"]={"windowId":p["windowId"],"prompt":p["prompt"],"version":0,"waiting":"Waiting","baseRevision":p["revision"],"state":"collecting","required":[{"id":s["id"],"characterId":s["characterId"],"name":s["name"]} for s in self.data["seats"] if s["id"] in p["required"]],"responses":[]}
        elif op=="ownerReply":
            self.data["window"].update(state="sealed",responses=[{"seatId":"owner","text":p["text"]}])
        elif op=="publish":self.data["window"].update(state="published",outcome=p["outcome"],finalRevision=p["revision"])
        elif op!="status":raise AssertionError(op)
        return deepcopy(self.data)


@pytest.fixture
def setup(tmp_path):
    shutil.copytree(ROOT/"data",tmp_path/"data")
    shutil.copytree(ROOT/"campaigns/templates",tmp_path/"campaigns/templates")
    m=CampaignModeManager(tmp_path);m.create_campaign("Solo",master_seed=79)
    p=m.create_character("Owner","miles","romani",ability_scores=ALLOC,equipment=["gladius"])
    r=FakeRelay();h=Host(m,r)
    return m,p,h,r


def test_solo_then_host_guard_and_commit_fault(setup,monkeypatch):
    m,p,h,r=setup
    m.set_world_flag("solo",True);assert r.calls==[]
    original=m.get_campaign_snapshot()
    h.enable(p["character_id"])
    current=m.get_campaign_snapshot()
    assert current["game_state"]==original["game_state"]
    path=m._repository().path
    before=path.read_bytes()
    with pytest.raises(StateConflict,match="Multiplayer"):
        m.update_character_hp(p["character_id"],1,reason="Bypass")
    tracker=CampaignStateTracker(path)
    with pytest.raises(StateConflict,match="Multiplayer"):
        tracker.update_hp(p["character_id"],1)
    assert path.read_bytes()==before
    h.open("opening","What do you do?")
    rev=m.get_campaign_snapshot()["revision"]
    ops=[{"method":"set_world_flag","args":["opened",True]}]
    with pytest.raises(StateConflict,match="Wait"):
        h.step("opening","one",rev,ops)
    h.owner_reply("opening","Inspect the door")
    base=path.read_bytes()
    # Misbound or changed sealed decision must never authorize local state.
    r.data["window"]["required"][0]["characterId"]="wrong"
    with pytest.raises(StateConflict,match="mapping"):
        h.step("opening","one",rev,ops)
    r.data["window"]["required"][0]["characterId"]=p["character_id"]
    real=__import__("os").replace
    def fail(src,dst):
        if Path(dst)==path:raise OSError("commit failed")
        return real(src,dst)
    with monkeypatch.context() as patch:
        patch.setattr("os.replace",fail)
        with pytest.raises(OSError):
            h.step("opening","one",rev,ops)
    assert path.read_bytes()==base and m.get_turn_receipt("mp:opening:one") is None
    receipt=h.step("opening","one",rev,ops)
    assert h.step("opening","one",rev,ops)["already_applied"]
    with pytest.raises(StateConflict,match="different"):
        h.step("opening","one",rev,[{"method":"set_world_flag","args":["changed",True]}])
    assert m.get_campaign_snapshot()["revision"]==receipt["revision"]
    h.publish("opening","The door opens.")
    assert h.publish("opening","The door opens.")["window"]["state"]=="published"
    assert m.get_campaign_snapshot()["game_state"]["world_flags"]=={"solo":True,"opened":True}


def test_enable_rejects_active_dungeon_without_relay(setup):
    m,p,h,r=setup
    m.generate_dungeon("site",type_id="italia_dungeon",size="small")
    m.enter_dungeon("site")
    before=m.get_campaign_snapshot()
    with pytest.raises(StateConflict,match="Regroup"):
        h.enable(p["character_id"])
    assert r.calls==[] and m.get_campaign_snapshot()==before


def test_sale_receipt_reports_actual_credited_denominations(setup):
    m,p,h,r=setup
    m.claim_container_loot("payment","small_chest")
    m.buy_item("grain_sack",0)
    before=m.get_campaign_snapshot()["characters"]["roster"][0]["wealth"]["coins"]
    result=m.sell_item("grain_sack",50,haggle=False)
    after=m.get_campaign_snapshot()["characters"]["roster"][0]["wealth"]["coins"]
    assert result["coins_received"]=={"as":2,"denarius":3}
    assert {k: after.get(k,0)-before.get(k,0) for k in result["coins_received"]}==result["coins_received"]
    assert result["total_received_cp"]==50


def test_new_ranged_build_has_ammo_but_explicit_stock_and_opt_out_are_respected(setup):
    m,p,h,r=setup
    archer=m.create_character("Archer","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"])
    assert {"item_id":"arrow_bundle_unit","quantity":20} in archer["inventory"]
    specified=m.create_character("Scout","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"],inventory=[{"item_id":"arrow_bundle_unit","quantity":3}])
    assert [i for i in specified["inventory"] if i["item_id"]=="arrow_bundle_unit"]==[{"item_id":"arrow_bundle_unit","quantity":3}]
    no_ammo=m.create_character("Unloaded","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"],starting_ammo=False)
    assert not any(i["item_id"]=="arrow_bundle_unit" for i in no_ammo["inventory"])


@pytest.mark.parametrize("fault",["room","window","revision","prompt","name","duplicate","missing","blank"])
def test_watcher_and_manual_resolution_reject_bad_seal(setup,monkeypatch,fault):
    from scripts import pliny_multiplayer as adapter
    m,pc,host,relay=setup
    host.enable(pc["character_id"])
    host.open("gate","Enter?")
    host.owner_reply("gate","Wait")
    w=relay.data["window"]
    if fault=="room":relay.data["roomId"]="elsewhere"
    if fault=="window":w["windowId"]="other"
    if fault=="revision":w["baseRevision"]-=1
    if fault=="prompt":w["prompt"]="Replaced"
    if fault=="name":w["required"][0]["name"]="Other"
    if fault=="duplicate":w["responses"].append(deepcopy(w["responses"][0]))
    if fault=="missing":w["responses"].clear()
    if fault=="blank":w["responses"][0]["text"]="  "
    monkeypatch.setenv("PLINY_HERMES_API_KEY","synthetic-key")
    monkeypatch.setattr(adapter,"hermes_request",lambda *a:pytest.fail("Unexpected dispatch"))
    before=m.get_campaign_snapshot()
    with pytest.raises(StateConflict):
        adapter.watch(host,once=True)
    with pytest.raises(StateConflict):
        host.step("gate","resolve",before["revision"],[dict(method="set_world_flag",args=["unsafe",True])])
    assert m.get_campaign_snapshot()==before


def test_two_seats_watcher_retries_and_publication_recovery(setup,monkeypatch):
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from scripts import pliny_multiplayer as adapter
    m,pc,host,relay=setup
    campaign=m.active_campaign_id
    guest=m.create_character("Guest","miles","romani",ability_scores=ALLOC)
    m.set_active_character(pc["character_id"])
    assert not relay.calls
    host.enable(pc["character_id"])
    relay.data["seats"].append(dict(id="guest",state="pending",name="Traveller"))
    original=relay.call
    def transport(op,**payload):
        if op=="assign":
            relay.data["seats"][1].update(state="active",characterId=payload["characterId"],name=payload["name"])
            return deepcopy(relay.data)
        return original(op,**payload)
    monkeypatch.setattr(relay,"call",transport)
    host.admit("guest",character_id=guest["character_id"])
    host.open("gate","Enter?")
    rev=host.snapshot()["revision"]
    assert campaign==m.active_campaign_id
    w=relay.data["window"]
    assert [s["id"] for s in w["required"]]==["owner","guest"]
    monkeypatch.setenv("PLINY_HERMES_API_KEY","synthetic-hermes")
    monkeypatch.setenv("PLINY_HERMES_URL","http://127.0.0.1:1")
    w.update(waiting="Guest",received=["owner"])
    assert adapter.watch(host,once=True)=={"waiting":"Guest"}
    ops=[dict(method="set_world_flag",args=["door",True])]
    with pytest.raises(StateConflict,match="Wait"):
        host.step("gate","open",rev,ops)
    w.update(state="sealed",responses=[dict(seatId="owner",text="Open the door"),dict(seatId="guest",text="Stand guard")])
    w["required"][1]["private"]="private-marker"
    received=[]
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body=self.rfile.read(int(self.headers["Content-Length"]))
            received.append((self.headers["Idempotency-Key"],body))
            if len(received)==1:
                self.close_connection=True
                return
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"run_id":"accepted"}')
        def log_message(self,*args):pass
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        monkeypatch.setenv("PLINY_HERMES_URL",f"http://127.0.0.1:{server.server_port}")
        try:
            with pytest.raises(ConnectionError):adapter.watch(host,once=True)
            assert adapter.watch(Host(m,relay),once=True)=={"dispatched":"accepted","window":"gate"}
        finally:
            server.shutdown()
            worker.join(3)
    assert len(received)==2 and received[0]==received[1]
    sent=json.loads(received[0][1])["input"]
    assert "Stand guard" in sent and "Open the door" in sent
    assert "private-marker" not in sent and "synthetic-hermes" not in sent
    assert host.snapshot()["revision"]==rev
    receipt=host.step("gate","open",rev,ops)
    assert receipt["revision"]==rev+1
    assert Host(m,relay).step("gate","open",rev,ops)["already_applied"]
    w["responses"][1]["text"]="Changed after seal"
    with pytest.raises(StateConflict,match="intentions"):
        adapter.watch(host,once=True)
    w["responses"][1]["text"]="Stand guard"
    def fail_delivery(op,**payload):
        if op=="publish":raise ConnectionError("lost connection")
        return transport(op,**payload)
    monkeypatch.setattr(relay,"call",fail_delivery)
    with pytest.raises(ConnectionError):host.publish("gate","The door opens.")
    committed=host.snapshot()
    assert committed["multiplayer"]["current"]["state"]=="published"
    monkeypatch.setattr(relay,"call",transport)
    assert adapter.watch(Host(m,relay),once=True)=={"recovered_publication":"gate"}
    assert relay.data["window"]["outcome"]=="The door opens."
    acknowledged=host.snapshot()
    assert acknowledged["revision"]==committed["revision"]+1
    assert acknowledged["multiplayer"]==committed["multiplayer"]
    assert acknowledged["turn_receipts"]==committed["turn_receipts"]
    assert not committed["continuity"]["candidates"]["relay:gate"]["delivered_at"]
    assert m.delivery_history("party")[0]["narration"]=="The door opens."
    assert committed["game_state"]["world_flags"]=={"door":True}


@pytest.mark.parametrize("url", [
    "http://example.invalid", "http://localhost:9000@example.invalid",
    "https://user@example.invalid", "https://", "https://example.invalid?next=x",
    "http://127.0.0.1:9000/#test",
])
def test_host_destinations_reject_ambiguous_or_remote_plaintext(url):
    from dm_engine.multiplayer_host import validate_endpoint
    with pytest.raises(ValueError):
        validate_endpoint(url)


def test_private_redirect_never_follows_or_accepts_success_body():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread
    from dm_engine.multiplayer_host import Relay
    paths = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            paths.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.end_headers()
            self.wfile.write(b'{"ok":true,"result":"unexpected"}')

        def do_GET(self):
            paths.append(self.path)
            self.send_error(403)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever)
        worker.start()
        try:
            relay = Relay(f"http://127.0.0.1:{server.server_port}", "s"*32, "synthetic")
            with pytest.raises(StateConflict, match="redirect refused"):
                relay.call("status")
            assert paths == ["/host"]
        finally:
            server.shutdown()
            worker.join()


@pytest.mark.parametrize("invalid", [None, [], {}, {"run_id": None}, {"run_id": 12},
                                     {"run_id": "  "}, {"run_id": "bad\nline"},
                                     {"run_id": "ignored", "ok": False},
                                     {"run_id": "ignored", "error": "private-marker"}])
def test_ambiguous_wake_retries_identical_job_without_writing(setup, monkeypatch, invalid):
    import io
    import json
    from scripts import pliny_multiplayer as adapter

    m, pc, host, relay = setup
    host.enable(pc["character_id"])
    host.open("door", "Enter?")
    host.owner_reply("door", "Wait outside.")
    before = m._repository().path.read_bytes()
    monkeypatch.setenv("PLINY_HERMES_API_KEY", "synthetic-key")
    monkeypatch.setenv("PLINY_HERMES_URL", "http://127.0.0.1:1")
    jobs = []

    def submit(request, timeout):
        jobs.append((request.get_header("Idempotency-key"), request.data))
        body = invalid if len(jobs) == 1 else {"run_id": "run_recovered", "status": "started"}
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(adapter, "post_private", submit)
    with pytest.raises(ConnectionError, match="did not acknowledge") as error:
        adapter.watch(host, once=True)
    assert "private-marker" not in str(error.value)
    assert adapter.watch(Host(m, relay), once=True) == {"dispatched":"run_recovered", "window":"door"}
    assert len(jobs) == 2 and jobs[0][0] and jobs[0] == jobs[1]
    assert m._repository().path.read_bytes() == before


def test_restarted_connectors_over_two_seat_loopback(setup):
    """Use real CLI transports and synthetic relay state only."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import json
    import os
    import subprocess
    import sys
    import threading

    manager, owner, _, relay = setup
    cid = manager.active_campaign_id
    guest = manager.create_character("Guest", "miles", "romani", ability_scores=ALLOC)
    manager.set_active_character(owner["character_id"])
    manager.record_npc("scribe", {"name": "Scribe", "secret": "LOCAL-ONLY-710"})
    messages = []
    runs = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            messages.append(body)
            if self.path == "/v1/runs":
                runs.append((self.headers["Idempotency-Key"], body))
                response = {"run_id": "loopback-run", "status": "started"}
            else:
                assert self.path == "/host" and self.headers["Authorization"].startswith("Bearer ")
                op, payload = body["op"], body["payload"]
                if op == "register":
                    assert self.headers["X-Pliny-Register-Key"] == "fake-registration"
                    relay.room_id = body["roomId"]
                else:
                    assert body["roomId"] == relay.room_id
                    assert "X-Pliny-Register-Key" not in self.headers
                if op == "assign":
                    relay.data["seats"][1].update(state="active", characterId=payload["characterId"],
                                                  name=payload["name"])
                elif op == "ownerReply":
                    relay.data["window"].update(waiting="Guest", received=["owner"],
                                                responses=[dict(seatId="owner", text=payload["text"])])
                else:
                    relay.call(op, **payload)
                response = dict(ok=True, result=relay.data)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        url = f"http://127.0.0.1:{server.server_port}"
        env = dict(os.environ, PLINY_RELAY_URL=url, PLINY_REGISTER_KEY="fake-registration",
                   PLINY_HOST_SECRET="synthetic-host-key-for-testing-only", PLINY_HERMES_URL=url,
                   PLINY_HERMES_API_KEY="synthetic-wake", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")

        def invoke(command, *, solo=False, success=True, **body):
            script = "pliny_agent.py" if solo else "pliny_multiplayer.py"
            args = [sys.executable, str(ROOT/"scripts"/script), command,
                    "--root", str(manager.dm_engine_dir), "--campaign", cid]
            if command == "watch":
                args.append("--once")
            proc = subprocess.run(args, text=True, capture_output=True, env=env, input=json.dumps(body),
                                  timeout=25, cwd=manager.dm_engine_dir)
            assert proc.returncode == (0 if success else 1), (proc.stdout, proc.stderr)
            result = json.loads(proc.stdout)
            assert result["ok"] is success
            assert "synthetic-host-key" not in proc.stdout and "synthetic-wake" not in proc.stdout
            return result

        try:
            assert invoke("context", solo=True)["campaign_id"] == cid
            assert not messages
            invoke("enable", character_id=owner["character_id"])
            relay.data["seats"].append(dict(id="guest", state="pending", name="Visitor"))
            invoke("admit", seat_id="guest", character_id=guest["character_id"])
            opening = invoke("open", window_id="gate", prompt="Open the gate?")
            fallback = "\n\nCharacter Status · Private sheet\nDetails visible only to the player"
            assert relay.data["window"]["prompt"] == "Open the gate?" + fallback
            rev = opening["revision"]
            decision = dict(window_id="gate", step_key="latch", expected_revision=rev,
                            operations=[dict(method="set_world_flag", args=["gate_open", True])])
            invoke("owner-reply", window_id="gate", text="Open it")
            assert invoke("watch")["result"] == {"waiting":"Guest"}
            assert not runs
            invoke("step", success=False, **decision)
            invoke("turn", solo=True, success=False, turn_key="bypass", expected_revision=rev,
                   operations=decision["operations"])
            assert invoke("status", solo=True)["revision"] == rev
            window = relay.data["window"]
            window["responses"].append(dict(seatId="guest", text="Hold the torch"))
            window.update(state="sealed", waiting="", received=["owner", "guest"])
            for _ in range(2):
                assert invoke("watch")["result"]["dispatched"] == "loopback-run"
            assert len(runs) == 2 and runs[0] == runs[1] and runs[0][0]
            assert "Hold the torch" in runs[0][1]["input"]
            assert "Open it" in runs[0][1]["input"]
            from concurrent.futures import ThreadPoolExecutor
            writers = 8
            ready = threading.Barrier(writers)

            def resolve():
                ready.wait(timeout=10)
                return invoke("step", **decision)

            with ThreadPoolExecutor(max_workers=writers) as pool:
                futures = [pool.submit(resolve) for _ in range(writers)]
                results = [f.result(timeout=30) for f in futures]
            assert {r["revision"] for r in results} == {rev + 1}
            assert sorted(r["result"]["already_applied"] for r in results) == [False] + [True] * (writers - 1)
            changed = dict(decision, operations=[dict(method="set_world_flag", args=["gate_open", False])])
            invoke("step", success=False, **changed)
            assert invoke("step", **decision)["result"]["already_applied"]
            invoke("publish", window_id="gate", outcome="The gate opens.")
            assert invoke("status")["result"]["window"]["outcome"] == "The gate opens." + fallback
            assert invoke("watch")["result"] == {"waiting": ""}
            assert len(runs) == 2
            snapshot = invoke("read", solo=True, method="snapshot")["result"]
            assert snapshot["campaign_id"] == cid and snapshot["revision"] == rev + 3
            assert snapshot["multiplayer"]["current"]["final_revision"] == rev + 2
            assert snapshot["game_state"]["world_flags"]["gate_open"]
            assert list(snapshot["turn_receipts"]) == ["mp:gate:latch"]
            assert "LOCAL-ONLY-710" not in json.dumps(messages)
        finally:
            server.shutdown()
            worker.join(3)


@pytest.mark.parametrize("fault", ["room", "window", "state", "outcome", "revision", "float", "missing", "empty", "intentions", "seat"])
def test_publish_requires_exact_acknowledgement_after_remote_commit(setup, fault):
    manager, owner, host, relay = setup
    host.enable(owner["character_id"])
    host.open("dock", "Where next?")
    host.owner_reply("dock", "Stay here")
    host.step("dock", "stay", host.snapshot()["revision"],
              [dict(method="set_world_flag", args=["stayed", True])])
    prior = relay.call
    requests = []

    def damaged(op, **payload):
        result = prior(op, **payload)
        if op != "publish":
            return result
        requests.append(payload)
        if len(requests) > 1:
            return result
        window = result["window"]
        if fault == "room":
            result["roomId"] = "other"
        elif fault == "window":
            window["windowId"] = "other"
        elif fault == "state":
            window["state"] = "sealed"
        elif fault == "outcome":
            window["outcome"] = "Something else"
        elif fault == "revision":
            window["finalRevision"] += 1
        elif fault == "float":
            window["finalRevision"] = float(payload["revision"])
        elif fault == "missing":
            del window["finalRevision"]
        elif fault == "intentions":
            window["responses"][0]["text"] = "Changed"
        elif fault == "seat":
            window["required"][0]["characterId"] = "other"
        else:
            return None
        return result

    relay.call = damaged
    with pytest.raises(StateConflict, match="acknowledge"):
        host.publish("dock", "We stay.")
    committed = host.snapshot()
    assert relay.data["window"]["state"] == "published"
    assert committed["multiplayer"]["current"]["outcome"] == "We stay."
    with pytest.raises(StateConflict, match="Different narration"):
        host.publish("dock", "We leave.")
    assert Host(manager, relay).publish("dock", "We stay.")["window"]["state"] == "published"
    assert requests[0] == requests[1] and len(requests) == 2
    acknowledged=host.snapshot()
    assert acknowledged["revision"]==committed["revision"]+1
    assert acknowledged["turn_receipts"]==committed["turn_receipts"]
    assert acknowledged["multiplayer"]==committed["multiplayer"]
    assert manager.delivery_history("party")[0]["narration"]=="We stay."
    host.publish("dock","We stay.")
    assert host.snapshot()==acknowledged


def test_unicode_limits_before_irreversible_window_and_publication(setup):
    _, owner, host, relay = setup
    host.enable(owner["character_id"])
    initial = host.snapshot()
    with pytest.raises(ValueError):
        host.open("river", "🌊" * 4000 + "!")
    assert host.snapshot() == initial and relay.data["window"] is None
    host.open("river", "🌊" * 4000)
    host.owner_reply("river", "Stay")
    host.step("river", "stay", host.snapshot()["revision"],
              [dict(method="set_world_flag", args=["stayed", True])])
    saved = host.snapshot()
    for invalid in ("🌊" * 8000 + "!", "\ud800", " \ufeff "):
        with pytest.raises(ValueError):
            host.publish("river", invalid)
        assert host.snapshot() == saved and relay.data["window"]["state"] == "sealed"
    assert host.publish("river", "🌊" * 8000)["window"]["state"] == "published"


def resolved_dock(setup):
    m, pc, host, relay = setup
    host.enable(pc["character_id"])
    host.open("dock", "Where next?")
    host.owner_reply("dock", "Wait here")
    host.step("dock", "stay", host.snapshot()["revision"],
              [dict(method="set_world_flag", args=["stayed", True])])
    return m, host, relay


def test_manual_publication_rechecks_committed_intentions(setup):
    m, host, relay = resolved_dock(setup)
    before = host.snapshot()
    relay.data["window"]["responses"][0]["text"] = "Leave"
    with pytest.raises(StateConflict, match="intentions"):
        Host(m, relay).publish("dock", "We stay.")
    assert host.snapshot() == before and "publish" not in relay.calls


@pytest.mark.parametrize("fault", ["text", "revision", "window", "missing", "seat", "responses"])
def test_restarted_hosts_reject_conflicting_publication(setup, monkeypatch, fault):
    from scripts import pliny_multiplayer as adapter
    m, host, relay = resolved_dock(setup)
    host.publish("dock", "We stay.")
    before = host.snapshot()
    w = relay.data["window"]
    if fault == "text":
        w["outcome"] = "Leave"
    elif fault == "revision":
        w["finalRevision"] += 1
    elif fault == "window":
        w["windowId"] = "elsewhere"
    elif fault == "missing":
        relay.data["window"] = None
    elif fault == "seat":
        w["required"][0]["characterId"] = "other"
    else:
        w["responses"][0]["text"] = "Changed"
    monkeypatch.setenv("PLINY_HERMES_API_KEY", "synthetic")
    monkeypatch.setattr(adapter, "hermes_request", lambda *args: pytest.fail("Unexpected wake"))
    with pytest.raises(StateConflict):
        adapter.watch(Host(m, relay), once=True)
    with pytest.raises(StateConflict):
        Host(m, relay).open("next", "What now?")
    relay.data["seats"].append(dict(id="guest", state="pending", name="Visitor"))
    with pytest.raises(StateConflict):
        Host(m, relay).admit("guest", create=dict(character_name="Livia", character_class="miles",
                                                  character_race="romani", ability_scores=ALLOC))
    assert host.snapshot() == before and relay.calls.count("publish") == 1


@pytest.mark.parametrize("identical", [True, False])
def test_competing_host_steps_commit_one_roll(setup, identical):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    m, pc, host, relay = setup
    m.record_npc("scribe", {"name": "Scribe", "secret": "private-marker"})
    host.enable(pc["character_id"])
    host.open("door", "Inspect the door?")
    host.owner_reply("door", "Inspect it")
    rev = host.snapshot()["revision"]
    gate = Barrier(8, timeout=15)

    def resolve(i):
        manager = CampaignModeManager(m.dm_engine_dir)
        manager.enter_mode(m.active_campaign_id, select=False)
        key = "search" if identical else f"search-{i}"
        guard = Host(manager, relay)
        ops = [dict(method="resolve_check", args=[key, [pc["character_id"]], "intelligence"],
                    kwargs=dict(skill="investigation", dc=12, reason="Inspect door")),
               dict(method="set_world_flag", args=[key, True])]
        gate.wait()
        try:
            return guard.step("door", key, rev, ops)
        except StateConflict as error:
            assert "Stale turn revision" in str(error)
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(resolve, range(8)))
    successes = [row for row in rows if row]
    assert len(successes) == (8 if identical else 1)
    assert sum(not row.get("already_applied") for row in successes) == 1
    assert all(row["results"] == successes[0]["results"] for row in successes)
    saved = host.snapshot()
    assert saved["revision"] == rev + 1
    key, = saved["multiplayer"]["current"]["steps"]
    assert list(saved["game_state"]["check_receipts"]) == [key]
    assert saved["game_state"]["world_flags"] == {key: True}
    assert list(saved["turn_receipts"]) == ["mp:door:" + key]
    host.publish("door", "You examine the door.")
    assert host.snapshot()["revision"] == rev + 3
    assert host.snapshot()["multiplayer"]["current"]["final_revision"] == rev + 2
    assert "private-marker" not in str(relay.data)


@pytest.mark.parametrize("invalid", ["🌊" * 2001, "\ufeff ", "\ud800"], ids=["long", "empty", "surrogate"])
def test_owner_and_seal_follow_relay_text_limits(setup, monkeypatch, invalid):
    from scripts import pliny_multiplayer as adapter

    m, owner, host, relay = setup
    host.enable(owner["character_id"])
    host.open("dock", "Where next?")
    before = host.snapshot()
    with pytest.raises(ValueError):
        host.owner_reply("dock", invalid)
    assert "ownerReply" not in relay.calls
    host.owner_reply("dock", "🌊" * 2000)
    relay.data["window"]["responses"][0]["text"] = invalid
    monkeypatch.setenv("PLINY_HERMES_API_KEY", "synthetic")
    monkeypatch.setattr(adapter, "hermes_request", lambda *args: pytest.fail("Unexpected wake"))
    with pytest.raises(StateConflict):
        adapter.watch(host, once=True)
    with pytest.raises(StateConflict):
        host.step("dock", "stay", before["revision"], [dict(method="set_world_flag", args=["stay", True])])
    assert host.snapshot() == before
