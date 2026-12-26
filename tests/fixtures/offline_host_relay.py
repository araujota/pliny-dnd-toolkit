"""Single-window transport double for disposable host trials only. Never installed in play."""
from copy import deepcopy
import json
from pathlib import Path


class OfflineRelay:
    room_id = "synthetic-room"

    def __init__(self, path):
        self.path = Path(path)

    def call(self, op, **payload):
        store = json.loads(self.path.read_text()) if self.path.exists() else {"calls": [], "room": None}
        room = store["room"]
        store["calls"].append({"op": op, "payload": payload})
        if op == "register" and not room:
            room = store["room"] = dict(roomId=self.room_id, code=payload["code"], window=None,
                revision=payload["revision"], seats=[dict(id="owner", characterId=payload["characterId"],
                                                        name=payload["name"], state="active")])
        elif op == "assign":
            guest = next(s for s in room["seats"] if s["id"] == payload["seatId"])
            guest.update(state="active", name=payload["name"], characterId=payload["characterId"])
            room["revision"] = payload["revision"]
        elif op == "open":
            if room["window"] is not None:
                raise ValueError("Fixture ends with one decision")
            required = [{k: s[k] for k in ("id", "name", "characterId")}
                        for s in room["seats"] if s["id"] in payload["required"]]
            room["window"] = dict(windowId=payload["windowId"], baseRevision=payload["revision"],
                prompt=payload["prompt"], required=required, responses=[], received=[], version=0,
                state="collecting", waiting="Waiting on Livia and You.", outcome=None, finalRevision=None)
            room["revision"] = payload["revision"]
        elif op == "ownerReply":
            room["window"].update(received=["owner"], responses=[dict(seatId="owner", text=payload["text"])],
                                  version=1, waiting="Waiting on Livia.")
        elif op == "publish":
            w = room["window"]
            if w["state"] != "sealed" or payload["windowId"] != w["windowId"]:
                raise ValueError("No matching sealed decision")
            w.update(state="published", outcome=payload["outcome"], finalRevision=payload["revision"],
                     waiting="Turn resolved.")
            room["revision"] = payload["revision"]
        elif op not in ("status", "register"):
            raise ValueError("Unsupported fixture command")
        self.path.write_text(json.dumps(store))
        view = deepcopy(room)
        if view["window"] and view["window"]["state"] == "collecting":
            view["window"]["responses"] = []
        return view


def offline_wake(request, *, timeout):
    """Capture the watcher's real outgoing job without a socket or any headers with credentials."""
    from io import BytesIO
    path = Path(__file__).with_name("wakes.jsonl")
    body = json.loads(request.data)
    assert request.full_url == "http://127.0.0.1:8642/v1/runs"
    with path.open("a") as stream:
        stream.write(json.dumps(dict(key=request.get_header("Idempotency-key"), body=body)) + "\n")
    return BytesIO(b'{"run_id":"synthetic-run"}')
