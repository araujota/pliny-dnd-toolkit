"""Host-side authority for the thin Telegram coordination relay.

No multiplayer state or network calls exist in the ordinary solo path.
The local repository stays authoritative; the relay receives only seat IDs,
names, prompt, intentions and committed public narration.
"""
from copy import deepcopy
import hashlib
import hmac
import json
import os
import secrets
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from dm_engine.campaign_repository import StateConflict, json_copy

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class Relay:
    def __init__(self, url, root_secret, campaign_id, register_key=None):
        if not url.startswith(("https://", "http://127.0.0.1:", "http://localhost:")):
            raise ValueError("Relay must use HTTPS (HTTP only for a local test server)")
        if not isinstance(root_secret,str) or len(root_secret)<32:
            raise ValueError("Set a private PLINY_HOST_SECRET of at least 32 characters")
        self.url=url.rstrip("/")+"/host"
        self.secret=hmac.new(root_secret.encode(),("host:"+campaign_id).encode(),hashlib.sha256).hexdigest()
        self.room_id=hmac.new(root_secret.encode(),("room:"+campaign_id).encode(),hashlib.sha256).hexdigest()[:32]
        self.register_key=register_key

    @classmethod
    def from_env(cls,campaign_id):
        return cls(os.environ.get("PLINY_RELAY_URL",""),os.environ.get("PLINY_HOST_SECRET",""),
                   campaign_id,os.environ.get("PLINY_REGISTER_KEY"))

    def call(self,op,**payload):
        headers={"Content-Type":"application/json","Authorization":"Bearer "+self.secret}
        if op=="register":
            if not self.register_key:raise ValueError("Set PLINY_REGISTER_KEY for first multiplayer registration")
            headers["X-Pliny-Register-Key"]=self.register_key
        request=Request(self.url,data=json.dumps({"op":op,"roomId":self.room_id,"payload":payload}).encode(),headers=headers,method="POST")
        try:
            with urlopen(request,timeout=20) as res:result=json.load(res)
        except HTTPError as error:
            try:result=json.load(error)
            except Exception:raise StateConflict("Relay request failed") from None
        if not result.get("ok"):raise StateConflict(result.get("error","Relay request rejected"))
        return result["result"]


class Host:
    def __init__(self,manager,relay):
        self.m=manager
        self.relay=relay
        if not manager.active_campaign_id:raise ValueError("Explicit campaign ID required")

    def snapshot(self):
        return self.m.get_campaign_snapshot()

    def _mp(self,data):
        mp=data.get("multiplayer",{})
        if not mp.get("enabled") or mp.get("room_id")!=self.relay.room_id:
            raise StateConflict("Campaign not bound to this host; use explicit multiplayer enable")
        return mp

    def _tx(self,fn):
        if self.m._dirty():raise StateConflict("Commit or discard local drafts before multiplayer")
        old=self.m.active_campaign
        def change(data):
            self.m._bind(data,baseline=False);self.m._in_transaction=True
            try:return fn(data)
            finally:self.m._in_transaction=False
        try:data,result=self.m._repository().transact(change,multiplayer=True)
        except BaseException:
            self.m._bind(old);raise
        self.m._bind(data)
        return result

    @staticmethod
    def _quiet(data):
        gs=data["game_state"]
        if gs.get("active_dungeon") or any(e["state"]["status"] in {"active","suspended"} for e in gs.get("mechanical_encounters",{}).values()):
            raise StateConflict("Regroup outside dungeons and combat before enabling multiplayer or admitting members")

    def enable(self,character_id):
        before=self.snapshot()
        if before.get("multiplayer",{}).get("enabled"):
            return deepcopy(self._mp(before))
        self._quiet(before)
        row=next((r for r in before["characters"]["roster"] if r["character_id"]==character_id),None)
        if not row:raise ValueError("Select the existing owner's character by ID")
        # Register metadata only; retry-safe room ID, no private save uploaded.
        for _ in range(10):
            code="".join(secrets.choice(ALPHABET) for i in range(10))
            registered=self.relay.call("register",code=code,name=row["character_name"],characterId=character_id,revision=before["revision"])
            if not registered.get("collision"):break
        else:raise StateConflict("Unable to reserve invitation code")
        owner=next(s for s in registered["seats"] if s["id"]=="owner")
        if owner["characterId"]!=character_id:raise StateConflict("Room already registered with another owner character")
        def bind(data):
            if data.get("multiplayer",{}).get("enabled"):return deepcopy(self._mp(data))
            if data["revision"]!=before["revision"]:raise StateConflict("Campaign changed while registering; refresh and retry")
            self._quiet(data)
            value={"enabled":True,"room_id":registered["roomId"],"code":registered["code"],
                   "seats":{"owner":{"character_id":character_id,"name":row["character_name"]}},
                   "current":None,"completed":{}}
            data["multiplayer"]=value
            return deepcopy(value)
        return self._tx(bind)

    def status(self):
        self._mp(self.snapshot())
        return self.relay.call("status")

    def admit(self,seat_id,*,character_id=None,create=None):
        if (character_id is None)==(create is None):raise ValueError("Choose existing character ID or explicit new build")
        request=json_copy({"character_id":character_id,"create":create})
        snapshot=self.snapshot();mp=self._mp(snapshot)
        remote=self.relay.call("status")
        seat=next((s for s in remote["seats"] if s["id"]==seat_id),None)
        if seat_id=="owner" or seat is None:raise ValueError("Unknown pending guest")
        def assign(data):
            m=self._mp(data)
            prior=m["seats"].get(seat_id)
            if prior:
                if prior.get("request")!=request:raise StateConflict("Seat already assigned differently")
                return deepcopy(prior)
            self._quiet(data)
            if m["current"] and m["current"]["state"]!="published":raise StateConflict("Finish current decision before admission")
            if remote["window"] and remote["window"]["state"]!="published":raise StateConflict("Guest remains pending until next safe decision")
            if len(m["seats"])>=6:raise StateConflict("Party full")
            if seat["state"]!="pending":raise StateConflict("Relay seat already active without local assignment")
            if create is not None:
                r=self.m.apply_turn("mp:admit:"+seat_id,data["revision"],[{"method":"create_character","kwargs":create}])
                cid=r["results"][0]["character_id"]
                # Guest creation must not change the owner's selected PC.
                self.m.set_active_character(m["seats"]["owner"]["character_id"])
            else:cid=character_id
            if any(s["character_id"]==cid for s in m["seats"].values()):raise StateConflict("Character already assigned")
            row=self.m._pc_record(cid)
            result={"character_id":cid,"name":row["character_name"],"request":request}
            m["seats"][seat_id]=result
            return deepcopy(result)
        assigned=self._tx(assign)
        # Local assignment is committed before relay activation. Retry this
        # exact request if the network fails between the two commits.
        return self.relay.call("assign",seatId=seat_id,characterId=assigned["character_id"],name=assigned["name"],revision=self.snapshot()["revision"])

    def open(self,window_id,prompt):
        if not isinstance(window_id,str) or not window_id.strip() or len(window_id)>120 or not isinstance(prompt,str) or not prompt.strip() or len(prompt)>8000:raise ValueError("Stable window ID and public prompt required")
        remote=self.status()
        def begin(data):
            m=self._mp(data);prior=m["current"]
            if prior and prior["id"]==window_id:
                if prior["prompt"]!=prompt:raise StateConflict("Window key already used")
                return deepcopy(prior)
            if window_id in m["completed"]:raise StateConflict("Window already published")
            if prior and prior["state"]!="published":raise StateConflict("Finish current decision")
            if remote["window"] and remote["window"]["state"]!="published":raise StateConflict("Relay has unresolved decision")
            active={s["id"]:s for s in remote["seats"] if s["state"]=="active"}
            if set(active)!=set(m["seats"]) or any(active[k]["characterId"]!=s["character_id"] for k,s in m["seats"].items()):raise StateConflict("Complete guest activation before opening a decision")
            required=list(m["seats"])
            encounters=[e for e in data["game_state"].get("mechanical_encounters",{}).values() if e["state"]["status"]=="active"]
            if encounters:
                e=encounters[0];state=e["state"];actor=state["combatants"][state["current_turn_index"]]["character_id"]
                # All NPC actions following a PC decision must be resolved as
                # part of that sealed decision; don't ask players to take NPC turns.
                required=[k for k,s in m["seats"].items() if s["character_id"]==actor]
                if not required:raise StateConflict("Resolve the NPC or unowned PC turn inside the prior sealed decision")
            value={"id":window_id,"prompt":prompt,"required":required,"base_revision":data["revision"]+1,"state":"collecting","steps":{}}
            m["current"]=value
            return deepcopy(value)
        window=self._tx(begin)
        if window["state"]=="published":raise StateConflict("Window already published")
        return self.relay.call("open",windowId=window_id,prompt=prompt,required=window["required"],revision=window["base_revision"])

    def owner_reply(self,window_id,text):
        self._mp(self.snapshot())
        return self.relay.call("ownerReply",windowId=window_id,text=text)

    def step(self,window_id,step_key,expected_revision,operations):
        if not isinstance(step_key,str) or not step_key.strip() or len(step_key)>60:raise ValueError("Stable step key required")
        remote=self.status()["window"]
        def resolve(data):
            m=self._mp(data);w=m["current"]
            if not w or w["id"]!=window_id:raise StateConflict("Wrong decision window")
            key="mp:"+window_id+":"+step_key
            previous=data.get("turn_receipts",{}).get(key)
            if previous:
                if w["steps"].get(step_key)!=previous["revision"]:raise StateConflict("Turn key collides with a non-window receipt")
                return self.m.apply_turn(key,expected_revision,operations)
            if w["state"]=="published" or not remote or remote["windowId"]!=window_id or remote["state"]!="sealed":
                raise StateConflict("Wait for all required players before advancing")
            if remote["baseRevision"]!=w["base_revision"] or [s["id"] for s in remote["required"]]!=w["required"] or set(r["seatId"] for r in remote["responses"])!=set(w["required"]):
                raise StateConflict("Relay decision does not match local window")
            if any(s["characterId"]!=m["seats"][s["id"]]["character_id"] or s["name"]!=m["seats"][s["id"]]["name"] for s in remote["required"]):
                raise StateConflict("Relay seat mapping changed")
            if "responses" in w and w["responses"]!=remote["responses"]:raise StateConflict("Sealed intentions changed")
            if not w["steps"] and data["revision"]!=w["base_revision"]:raise StateConflict("Local state changed since window opened")
            # No admission, transfer, or direct character construction as an
            # ordinary decision step; those are explicit checkpoint controls.
            if any(o.get("method") in {"create_character","import_character","depart_character"} for o in operations):
                raise StateConflict("Roster changes require a separate checkpoint")
            w["responses"]=json_copy(remote["responses"])
            w["state"]="resolving"
            result=self.m.apply_turn(key,expected_revision,operations)
            w["steps"][step_key]=result["revision"]
            return result
        return self._tx(resolve)

    def publish(self,window_id,outcome):
        if not isinstance(outcome,str) or not outcome.strip() or len(outcome)>16000:raise ValueError("Public narration required")
        def finalize(data):
            m=self._mp(data);w=m["current"]
            if not w or w["id"]!=window_id:raise StateConflict("Wrong decision window")
            if w["state"]=="published":
                if w["outcome"]!=outcome:raise StateConflict("Different narration already committed")
                return deepcopy(w)
            if w["state"]!="resolving" or not w["steps"]:raise StateConflict("No committed resolution steps")
            w.update(state="published",outcome=outcome,final_revision=data["revision"]+1)
            m["completed"][window_id]={"final_revision":w["final_revision"]}
            return deepcopy(w)
        w=self._tx(finalize)
        return self.relay.call("publish",windowId=window_id,outcome=outcome,revision=w["final_revision"])
