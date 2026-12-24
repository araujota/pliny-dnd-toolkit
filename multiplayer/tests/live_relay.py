"""End-to-end acceptance against a disposable real Convex deployment.

Uses the real Python/agent CLI, real relay HTTP actions and synthetic private
Telegram webhook messages. No Telegram bot token/live users or AI API spend.
Run only against a loopback relay with disposable campaigns.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import Request,urlopen
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from campaign_mode_manager import CampaignModeManager
from dm_engine.multiplayer_host import Host,Relay
from dm_engine.campaign_repository import StateConflict
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread

URL=os.environ["PLINY_RELAY_URL"]
assert URL.startswith("http://127.0.0.1:"),"Only disposable loopback test deployments"
SECRET=os.environ["TELEGRAM_WEBHOOK_SECRET"]
ALLOC={"method":"standard_array","base_scores":dict(zip(("strength","dexterity","constitution","intelligence","wisdom","charisma"),(15,14,13,12,10,8)))}
count=0

def webhook(tg,text,*,duplicate=None,secret=SECRET):
 global count
 count+=1
 body={"update_id":duplicate or count,"message":{"chat":{"type":"private","id":tg},"from":{"id":tg,"is_bot":False},"text":text,"date":int(time.time())}}
 req=Request(URL.rstrip("/")+"/telegram",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-Telegram-Bot-Api-Secret-Token":secret})
 try:
  with urlopen(req,timeout=10) as r:return json.load(r),count
 except HTTPError as e:return {"ok":False,"status":e.code},count

with tempfile.TemporaryDirectory(prefix="pliny-mp-live-") as td:
 root=Path(td)
 shutil.copytree(ROOT/"data",root/"data")
 shutil.copytree(ROOT/"campaigns/templates",root/"campaigns/templates")
 # Solo user operates normal agent CLI with no Convex URL or credentials.
 env={k:v for k,v in os.environ.items() if not k.startswith("PLINY_")}
 def cli(script,cmd,body=None,cid=None,*,solo=False,ok=True,extra=()):
  args=[sys.executable,str(ROOT/"scripts"/script),cmd,"--root",str(root)]
  if cid:args+=["--campaign",cid]
  args+=list(extra)
  p=subprocess.run(args,input=json.dumps(body or {}),text=True,capture_output=True,env=env if solo else None,timeout=30)
  result=json.loads(p.stdout)
  assert result["ok"] is ok and p.returncode==(0 if ok else 1),(p.stdout,p.stderr)
  return result
 def solo(cmd,body=None,cid=None,ok=True):return cli("pliny_agent.py",cmd,body,cid,solo=True,ok=ok)
 created=solo("create",{"campaign_name":"Original solo campaign","starting_region":"italia","master_seed":79})
 cid=created["campaign_id"]
 def read(method,*args):return solo("read",{"method":method,"args":list(args)},cid)["result"]
 def oldturn(key,revision,ops,ok=True):return solo("turn",{"turn_key":key,"expected_revision":revision,"operations":ops},cid,ok=ok)
 initial=oldturn("pc",0,[{"method":"create_character","kwargs":{"character_name":"Aulus","character_class":"miles","character_race":"romani","character_level":6,"ability_scores":ALLOC,"equipment":["gladius","scutum"]}}])
 pid=initial["result"]["results"][0]["character_id"]
 oldturn("solo-adventure",1,[{"method":"award_xp","args":["solo-clue",75,"Recovered a clue"]},{"method":"set_world_flag","args":["found_scribe",True]},{"method":"record_npc","args":["scribe",{"name":"Petosiris"}]}])
 before=read("snapshot")
 assert "multiplayer" not in before and before["revision"]==2
 assert before["characters"]["roster"][0]["xp_tracker"]["xp_total"]>=75
 print("PASS solo creation, earned XP and world state with all relay credentials absent",flush=True)

 def mp(cmd,body=None,ok=True,extra=()):return cli("pliny_multiplayer.py",cmd,body,cid,ok=ok,extra=extra)
 enabled=mp("enable",{"character_id":pid})
 code=enabled["result"]["code"]
 assert len(code)==10 and enabled["revision"]==3
 assert mp("enable",{"character_id":pid})["revision"]==3
 after=read("snapshot")
 for field in ("campaign_id","characters","game_state","story","npc_registry","turn_receipts"):
  assert after[field]==before[field],field
 oldturn("illegal-bypass",3,[{"method":"set_world_flag","args":["bypass",True]}],ok=False)
 print("PASS same campaign/PC/XP/world/receipts; explicit enable only; former solo write path blocked",flush=True)

 mp("open",{"window_id":"old-solo-decision","prompt":"What do you do at the harbor?"})
 assert webhook(10001,"/join "+code,secret="wrong")[0]["status"]==403
 webhook(10001,"/join "+code)
 webhook(10001,"I'd like to play Charys, a Roman fighter.")
 status=mp("status")["result"]
 assert [p["id"] for p in status["window"]["required"]]==["owner"]
 assert status["seats"][-1]["state"]=="pending"
 mp("admit",{"seat_id":"tg:10001","create":{"character_name":"Charys","character_class":"miles","character_race":"romani","character_level":6,"ability_scores":ALLOC,"equipment":["gladius"]}},ok=False)
 mp("step",{"window_id":"old-solo-decision","step_key":"advance","expected_revision":mp("status")["revision"],"operations":[{"method":"set_world_flag","args":["bypass",True]}]},ok=False)
 mp("owner-reply",{"window_id":"old-solo-decision","text":"I search the harbor."})
 # Use the actual sealed text to adjudicate a narrative discovery through the engine.
 assert mp("status")["result"]["window"]["responses"][0]["text"]=="I search the harbor."
 rev=mp("status")["revision"]
 mp("step",{"window_id":"old-solo-decision","step_key":"search","expected_revision":rev,"operations":[{"method":"record_location","args":["harbor",{"name":"Ostia harbor"}]}]})
 mp("publish",{"window_id":"old-solo-decision","outcome":"Aulus searches the harbor and discovers a mooring."})
 print("PASS guest remains pending during an owner-only decision; no extra voter, no early writes",flush=True)
 for tg,name in [(10001,"Charys"),(10002,"Zealander"),(10003,"Orniphius")]:
  if tg!=10001:webhook(tg,"/join "+code);webhook(tg,"I want to play "+name)
  body={"seat_id":"tg:"+str(tg),"create":{"character_name":name,"character_class":"miles","character_race":"romani","character_level":6,"ability_scores":ALLOC,"equipment":["gladius","scutum"]}}
  mp("admit",body)
  mp("admit",body) # lost response retry must not recreate
 assert len(read("snapshot")["characters"]["roster"])==4
 webhook(10001,"/join "+code)
 assert len(mp("status")["result"]["seats"])==4
 print("PASS three Telegram guests assigned actual PCs; retry and same Telegram identity do not duplicate seats",flush=True)
 mp("open",{"window_id":"party-1","prompt":"A doorway stands before you. What do you do?"})
 def waiting(expected):
  s=mp("status")["result"]["window"];assert s["waiting"]==expected,(s["waiting"],expected);print("WAIT",expected,flush=True);return s
 waiting("Waiting on Charys, Zealander, Orniphius and You.")
 mp("owner-reply",{"window_id":"party-1","text":"Examine the frame."})
 waiting("Waiting on Charys, Zealander and Orniphius.")
 _,delivery=webhook(10001,"Look for traps.")
 waiting("Waiting on Zealander and Orniphius.")
 webhook(10001,"Different duplicate text",duplicate=delivery)
 waiting("Waiting on Zealander and Orniphius.")
 webhook(10002,"/pass")
 waiting("Waiting on Orniphius.")
 snap=read("snapshot")
 mp("step",{"window_id":"party-1","step_key":"door","expected_revision":snap["revision"],"operations":[{"method":"set_world_flag","args":["premature",True]}]},ok=False)
 mp("publish",{"window_id":"party-1","outcome":"Premature."},ok=False)
 assert read("snapshot")==snap
 # Watcher invokes an AI host only after every player submits, with stable
 # Hermes run idempotency key. A fake HTTP endpoint records the exact job.
 requests=[]
 class Recorder(BaseHTTPRequestHandler):
  def do_POST(self):
   requests.append((self.headers["Idempotency-Key"],json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
   self.send_response(202);self.send_header("Content-Type","application/json");self.end_headers();self.wfile.write(b'{"run_id":"fixture-dm"}')
  def log_message(self,*args):pass
 server=ThreadingHTTPServer(("127.0.0.1",0),Recorder);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
 with patch.dict(os.environ,{"PLINY_HERMES_URL":f"http://127.0.0.1:{server.server_port}","PLINY_HERMES_API_KEY":"fixture-not-a-real-key"}):
  assert mp("watch",extra=("--once",))["result"]["waiting"]=="Waiting on Orniphius."
  assert requests==[]
  webhook(10003,"Watch the passage.")
  sealed=waiting("All players ready. Waiting for the DM.")
  assert len(sealed["responses"])==4
  assert sealed["responses"][1]["text"]=="Look for traps."
  mp("watch",extra=("--once",));mp("watch",extra=("--once",))
 assert requests[0]==requests[1] and "Look for traps." in requests[0][1]["input"]
 server.shutdown();server.server_close()
 print("PASS host dispatch only on sealed window, stable idempotent Hermes job; synthetic API receiver",flush=True)
 # Act as a DM using all four intentions: deterministic dungeon discovery,
 # assign the entire party, then persist a real narrative beat.
 roster=read("snapshot")["characters"]["roster"]
 ops=[{"method":"generate_dungeon","args":["harbor-cellar"],"kwargs":{"type_id":"italia_dungeon","size":"small","player_ids":[p["character_id"] for p in roster]}},{"method":"record_narrative_beat","args":[{"beat_id":"door","description":"Aulus and Charys examine the frame; Zealander passes; Orniphius guards the passage."}]}]
 body={"window_id":"party-1","step_key":"door","expected_revision":snap["revision"],"operations":ops}
 receipt=mp("step",body)
 assert mp("step",body)["result"]["already_applied"]
 dungeon=read("dungeon_map","harbor-cellar")
 assert dungeon["party_ids"]==[p["character_id"] for p in roster] and dungeon["region_id"]=="italia"
 # Inject lost publication after local commit. Fresh host resumes from the
 # local persisted outcome rather than calling the agent or rerolling.
 manager=CampaignModeManager(root);manager.enter_mode(cid,select=False)
 relay=Relay.from_env(cid);host=Host(manager,relay)
 original=relay.call
 def fail_publish(op,**payload):
  if op=="publish":raise OSError("injected relay disconnection after local commit")
  return original(op,**payload)
 with patch.object(relay,"call",side_effect=fail_publish):
  try:host.publish("party-1","The party discovers a cellar entrance.")
  except OSError:pass
  else:raise AssertionError("Fault did not interrupt publish")
 assert read("snapshot")["multiplayer"]["current"]["state"]=="published"
 assert mp("status")["result"]["window"]["state"]=="sealed"
 with patch.dict(os.environ,{"PLINY_HERMES_API_KEY":"fixture-not-a-real-key"}):
  recovered=mp("watch",extra=("--once",))
 assert recovered["result"]["recovered_publication"]=="party-1"
 assert mp("status")["result"]["window"]["outcome"]=="The party discovers a cellar entrance."
 print("PASS actual four-PC dungeon generation; publish lost after engine commit; recovery without reroll",flush=True)
 # New decision on same existing game; enter and move through real map.
 mp("open",{"window_id":"party-2","prompt":"Do you enter the cellar?"})
 mp("owner-reply",{"window_id":"party-2","text":"Enter."})
 for tg in (10001,10002,10003):webhook(tg,"Enter together.")
 latest=mp("status")
 mp("step",{"window_id":"party-2","step_key":"enter","expected_revision":latest["revision"],"operations":[{"method":"enter_dungeon","args":["harbor-cellar"]}]})
 current=read("dungeon_room");assert current["current_cell"]["id"]=="1"
 mp("publish",{"window_id":"party-2","outcome":"All four adventurers enter the cellar."})
 assert read("snapshot")["game_state"]["world_flags"]["found_scribe"]
 assert read("snapshot")["characters"]["roster"][0]["xp_tracker"]==before["characters"]["roster"][0]["xp_tracker"]
 print("PASS next multiplayer decision requires everybody again, original solo progress survives",flush=True)
 print("LIVE RELAY ACCEPTANCE COMPLETE",flush=True)
