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
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError
from dm_engine.campaign_repository import StateConflict, json_copy
from dm_engine.continuity import Continuity

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def validate_endpoint(url):
    parts = urlsplit(url)
    local = parts.scheme == "http" and parts.hostname in {"127.0.0.1", "localhost", "::1"} and parts.port
    if (not parts.hostname or parts.username is not None or parts.query or parts.fragment
            or any(c.isspace() for c in url) or (parts.scheme != "https" and not local)):
        raise ValueError("Use HTTPS or a localhost test port without user info, query or fragment")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post_private(request, timeout):
    return build_opener(_NoRedirect).open(request, timeout=timeout)


class Relay:
    def __init__(self, url, root_secret, campaign_id, register_key=None):
        validate_endpoint(url)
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
            with post_private(request,timeout=20) as res:result=json.load(res)
        except HTTPError as error:
            if 300 <= error.code < 400:
                error.close()
                raise StateConflict("Relay redirect refused") from None
            try:result=json.load(error)
            except Exception:raise StateConflict("Relay request failed") from None
        if not result.get("ok"):raise StateConflict(result.get("error","Relay request rejected"))
        return result["result"]


def _relay_text(value, limit):
    """Match the relay's JavaScript string length before persisting a request."""
    if not isinstance(value, str) or not value.replace("\ufeff", "").strip():
        return False
    try:
        return len(value.encode("utf-16-le")) <= 2 * limit
    except UnicodeEncodeError:
        return False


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
        if registered.get("roomId") != self.relay.room_id:
            raise StateConflict("Registration returned a different room")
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

    def status(self, *, include_combat=False, include_forms=False):
        if type(include_combat) is not bool or type(include_forms) is not bool or include_forms and not include_combat:
            raise ValueError("Use boolean include_combat and optional include_forms")
        self._mp(self.snapshot())
        status = self.relay.call("status")
        if not isinstance(status, dict) or status.get("roomId") != self.relay.room_id:
            raise StateConflict("Relay returned a different room")
        data = self.snapshot()
        current = self._mp(data)["current"]
        remote = status.get("window")
        if current and current["state"] == "published":
            if isinstance(remote, dict) and remote.get("state") == "sealed":
                self.validate_seal(data, remote)
            else:
                self._verify_publication(data, remote)
        elif (current and isinstance(remote, dict) and remote.get("state") == "published"
              and remote.get("windowId") == current["id"]):
            raise StateConflict("Relay publication has no matching local commitment")
        elif current and current["state"] == "resolving":
            self.validate_seal(data, remote)
        # Never trust a relay-provided local history or mutate the relay response.
        steps = []
        if current:
            for key, revision in sorted(current["steps"].items(), key=lambda item: item[1]):
                receipt_key = f"mp:{current['id']}:{key}"
                receipt = data.get("turn_receipts", {}).get(receipt_key)
                if (not receipt or receipt.get("revision") != revision
                        or receipt.get("turn_key") != receipt_key):
                    raise StateConflict("Missing or mismatched committed step receipt")
                steps.append(dict(step_key=key, receipt_key=receipt_key, revision=revision))
        result = {**status, "local_progress": dict(
            window_id=current["id"] if current else None,
            state=current["state"] if current else None,
            revision=data["revision"], steps=steps)}
        if include_combat and isinstance(remote, dict) and remote.get("state") == "sealed":
            from dm_engine.combat_orchestration import combat_context, live_encounter
            if live_encounter(data)[0] is not None:
                view = combat_context(self.m, include_forms=include_forms)
                if view["revision"] != data["revision"]:
                    raise StateConflict("Campaign changed during host context assembly")
                result["combat_context"] = view
        return result

    def _verify_publication(self, data, remote):
        current = self._mp(data)["current"]
        if (not isinstance(remote, dict) or remote.get("state") != "published"
                or not current or current["state"] != "published"
                or type(remote.get("finalRevision")) is not int
                or remote["finalRevision"] != current["final_revision"]
                or remote.get("outcome") != current["outcome"]):
            raise StateConflict("Relay publication differs from the committed outcome")
        self.validate_seal(data, remote, published=True)

    def admit(self,seat_id,*,character_id=None,create=None):
        if (character_id is None)==(create is None):raise ValueError("Choose existing character ID or explicit new build")
        request=json_copy({"character_id":character_id,"create":create})
        snapshot=self.snapshot();mp=self._mp(snapshot)
        remote=self.status()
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
            if m["current"]:
                self._verify_publication(data, remote["window"])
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
        if not _relay_text(window_id, 120) or not _relay_text(prompt, 8000):raise ValueError("Stable window ID and public prompt required")
        remote=self.status()
        def begin(data):
            m=self._mp(data);prior=m["current"]
            if prior and prior["id"]==window_id:
                if prior["prompt"]!=prompt:raise StateConflict("Window key already used")
                return deepcopy(prior)
            if window_id in m["completed"]:raise StateConflict("Window already published")
            if prior and prior["state"]!="published":raise StateConflict("Finish current decision")
            if remote["window"] and remote["window"]["state"]!="published":raise StateConflict("Relay has unresolved decision")
            if prior:
                self._acknowledge(data, remote["window"])
            active={s["id"]:s for s in remote["seats"] if s["state"]=="active"}
            if set(active)!=set(m["seats"]) or any(active[k]["characterId"]!=s["character_id"] for k,s in m["seats"].items()):raise StateConflict("Complete guest activation before opening a decision")
            required=list(m["seats"])
            from dm_engine.combat_orchestration import host_combat_scope
            scope=host_combat_scope(data)
            pending=data["game_state"].get("combat_pending_reaction")
            if pending:
                if not scope or scope["encounter_key"] != pending["encounter_key"] or scope["actor_id"] != pending["actor_id"] or scope["round_no"] != pending["round_no"]:
                    raise StateConflict("Pending reaction no longer matches initiative")
                scope=dict(scope, reaction_key=pending["key"], defender_id=pending["defender_id"])
                required=[k for k,s in m["seats"].items() if s["character_id"]==pending["defender_id"]]
                if not required:raise StateConflict("Pending reaction has no controlling seat")
            elif scope:
                required=[k for k,s in m["seats"].items() if s["character_id"]==scope["actor_id"]]
                if not required:raise StateConflict("Resolve the NPC or unowned PC turn inside the prior sealed decision")
            value={"id":window_id,"prompt":prompt,"required":required,"base_revision":data["revision"]+1,"state":"collecting","steps":{},"combat_scope":scope}
            journal=Continuity(data,"mp:open:"+window_id)
            decision_id="relay:"+window_id
            journal.open_decision(decision_id,"reaction" if pending else "combat" if scope else "exploration",prompt,eligible_seat_ids=required)
            journal.decisions[decision_id]["relay"]=True
            m["current"]=value
            return deepcopy(value)
        window=self._tx(begin)
        if window["state"]=="published":raise StateConflict("Window already published")
        return self.relay.call("open",windowId=window_id,prompt=prompt,required=window["required"],revision=window["base_revision"])

    def owner_reply(self,window_id,text):
        self._mp(self.snapshot())
        if not _relay_text(text, 4000):
            raise ValueError("Supply a nonblank intention within the relay limit")
        return self.relay.call("ownerReply",windowId=window_id,text=text)

    def validate_seal(self, data, remote, *, published=False):
        """Reject incomplete or mismatched decisions before dispatch or writes."""
        mp = self._mp(data)
        local = mp["current"]
        if (not local or not isinstance(remote, dict)
                or remote.get("state") != ("published" if published else "sealed")
                or remote.get("windowId") != local["id"]):
            raise StateConflict("Wait for all required players before advancing")
        required = remote.get("required")
        responses = remote.get("responses")
        if (type(remote.get("baseRevision")) is not int
                or remote["baseRevision"] != local["base_revision"]
                or remote.get("prompt") != local["prompt"]
                or not isinstance(required, list) or not isinstance(responses, list)
                or not all(isinstance(s, dict) for s in required + responses)
                or [s.get("id") for s in required] != local["required"]
                or len(responses) != len(required)
                or any(not isinstance(r.get("seatId"), str)
                       or not _relay_text(r.get("text"), 4000) for r in responses)
                or {r["seatId"] for r in responses} != set(local["required"])):
            raise StateConflict("Relay decision does not match local window")
        for seat in required:
            expected = mp["seats"][seat["id"]]
            if seat.get("characterId") != expected["character_id"] or seat.get("name") != expected["name"]:
                raise StateConflict("Relay seat mapping changed")
        if "responses" in local and local["responses"] != responses:
            raise StateConflict("Sealed intentions changed")
        if not local["steps"] and data["revision"] != local["base_revision"]:
            raise StateConflict("Local state changed since window opened")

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
                if w["state"] == "resolving":
                    self.validate_seal(data, remote)
                return self.m.apply_turn(key,expected_revision,operations)
            if w["state"]=="published":
                raise StateConflict("Window already published")
            self.validate_seal(data,remote)
            # No admission, transfer, or direct character construction as an
            # ordinary decision step; those are explicit checkpoint controls.
            if any(o.get("method") in {"create_character","confirm_character","import_character","depart_character"} for o in operations):
                raise StateConflict("Roster changes require a separate checkpoint")
            if not w["steps"]:
                if "combat_scope" not in w:
                    from dm_engine.combat_orchestration import host_combat_scope
                    scope = host_combat_scope(data)
                    if scope is not None and not any(m["seats"][s]["character_id"] == scope["actor_id"] for s in w["required"]):
                        raise StateConflict("Legacy window does not authorize the active PC")
                    w["combat_scope"] = scope
                journal=Continuity(data,key)
                uid="relay:"+window_id
                if uid not in journal.decisions:  # legacy open window
                    journal.open_decision(uid,"exploration",w["prompt"],eligible_seat_ids=w["required"])
                    journal.decisions[uid].update(relay=True,base_revision=w["base_revision"],created_revision=w["base_revision"])
                for reply in remote["responses"]:
                    journal.respond_decision(uid,w["base_revision"],reply["text"],seat_id=reply["seatId"])
                journal.seal_decision(uid)
                journal.resolve_decision(uid)
            w["responses"]=json_copy(remote["responses"])
            w["state"]="resolving"
            result=self.m.apply_turn(key,expected_revision,operations)
            w["steps"][step_key]=result["revision"]
            return result
        return self._tx(resolve)

    def publish(self,window_id,outcome):
        if not _relay_text(outcome, 16000):raise ValueError("Public narration required")
        remote = self.status()["window"]
        def finalize(data):
            m=self._mp(data);w=m["current"]
            if not w or w["id"]!=window_id:raise StateConflict("Wrong decision window")
            if w["state"]=="published":
                if w["outcome"]!=outcome:raise StateConflict("Different narration already committed")
                return deepcopy(w)
            if w["state"]!="resolving" or not w["steps"]:raise StateConflict("No committed resolution steps")
            self.validate_seal(data, remote)
            journal=Continuity(data,"mp:publish:"+window_id)
            last=max(w["steps"],key=w["steps"].get)
            journal.draft_narration("relay:"+window_id,"mp:"+window_id+":"+last,outcome,audience="party")
            w.update(state="published",outcome=outcome,final_revision=data["revision"]+1)
            m["completed"][window_id]={"final_revision":w["final_revision"]}
            return deepcopy(w)
        w=self._tx(finalize)
        committed = self.m.active_campaign
        result = self.relay.call("publish", windowId=window_id, outcome=outcome,
                                 revision=w["final_revision"])
        try:
            if not isinstance(result, dict) or result.get("roomId") != self.relay.room_id:
                raise StateConflict("Unexpected publication room")
            self._verify_publication(committed, result.get("window"))
        except StateConflict as error:
            raise StateConflict("Relay did not acknowledge the committed publication. "
                                "Retry the same window and exact saved narration.") from error
        # An uncertain network response is never a delivery. Retrying the
        # same publication can finish this idempotent acknowledgement.
        self.recover_delivery(result)
        return result

    def recover_delivery(self, status):
        if status.get("roomId") != self.relay.room_id:
            raise StateConflict("Unexpected publication room")
        self._tx(lambda data: self._acknowledge(data, status["window"]))

    def _acknowledge(self, data, window):
        self._verify_publication(data, window)
        window_id = window["windowId"]
        uid = "relay:" + window_id
        row = data.get("continuity", {}).get("candidates", {}).get(uid)
        if row and not row["delivered_at"]:
            journal = Continuity(data, "mp:ack:" + window_id)
            journal.deliver_narration(uid, "telegram", row["narration_digest"])
