"""Dated, audience-scoped projections over the authoritative campaign snapshot."""

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json

from dm_engine.campaign_repository import StateConflict
from dm_engine.campaign_recall import validate_public, words

READS = "view_as scene_brief changes_since what_did_actor_know claim_provenance open_threads pending_decisions context_packet roll_history delivery_history".split()
WRITES = "record_claim record_knowledge open_decision respond_decision seal_decision resolve_decision draft_narration deliver_narration review_narration reveal_roll".split()
MODES = "do say ask secret pass roll".split()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value, limit=160):
    require(
        isinstance(value, str) and value.strip() and len(value) <= limit,
        f"Expected nonblank text within {limit} characters",
    )
    return value


def ids(values):
    require(isinstance(values, list) and len(values) <= 128, "Expected a bounded list")
    for value in values:
        text(value, 512)
    require(len(set(values)) == len(values), "Duplicate identifier")
    return values


def digest(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def scopes(audience):
    group = ids(audience if isinstance(audience, list) else [audience])
    require(
        group
        and all(
            x in ("public", "party", "host")
            or (x.startswith(("actor:", "player:")) and x.partition(":")[2].strip())
            for x in group
        ),
        "Use host, public, party, actor:ID or player:ID",
    )
    return group


class Continuity:
    def __init__(self, data, key=None):
        self.data = data
        self.key = key
        self.rev = data["revision"] + int(key is not None)
        self.log = data.get("continuity", {})
        self.clarified = False
        self.new_roll_ids = []
        if key is not None:
            data["continuity"] = self.log
        self.claims = self.log.setdefault("claims", {})
        self.edges = self.log.setdefault("knowledge", [])
        self.events = self.log.setdefault("events", [])
        self.decisions = self.log.setdefault("decisions", {})
        self.rolls = self.log.setdefault("rolls", {})
        self.drafts = self.log.setdefault("candidates", {})
        self.party = {
            p["character_id"] for p in data.get("characters", {}).get("roster", [])
        }
        self.seats = data.get("multiplayer", {}).get("seats", {})
        self.migrate(initial=True)

    def event(self, kind, summary, audience="host", actors=(), refs=(), **details):
        entry = dict(
            event_id=f"event-{len(self.events) + 1}",
            revision=self.rev,
            turn_key=self.key,
            kind=kind,
            summary=summary,
            audience=scopes(audience),
            actor_ids=list(actors),
            source_refs=list(refs),
            **details,
        )
        self.events.append(entry)
        return entry["event_id"]

    def migrate(self, *, initial=False):
        beats = self.data.get("narrative_beats", [])
        missing = [
            b
            for b in beats
            if isinstance(b, dict)
            and "party_fact" in b
            and "beat:" + str(b.get("beat_id")) not in self.claims
        ]
        if not missing:
            return
        times = {}
        for key, r in self.data.get("turn_receipts", {}).items():
            for op, res in zip(r.get("operations", ()), r.get("results", ())):
                if op.get("method") == "record_narrative_beat" and isinstance(
                    res, dict
                ):
                    args = op.get("args", [])
                    requested = args[0] if args else op.get("kwargs", {}).get("beat")
                    if (
                        requested == res
                        and res in missing
                        and type(r.get("revision")) is int
                        and 0 < r["revision"] <= self.rev
                    ):
                        times.setdefault(res.get("beat_id"), (r["revision"], key))
        history = []
        for b in beats:
            if not isinstance(b, dict) or "party_fact" not in b:
                continue
            try:
                validate_public(b, history)
            except (KeyError, TypeError, ValueError):
                continue
            history.append(b)
            k = "beat:" + b["beat_id"]
            if k in self.claims:
                continue
            meta = b["party_fact"]
            old = self.rev, self.key
            self.rev, self.key = times.get(
                b["beat_id"],
                (
                    self.data["revision"]
                    if initial and self.key and not self.key.startswith("direct:")
                    else self.rev,
                    self.key or "legacy-import",
                ),
            )
            prior = "beat:" + meta["supersedes"] if "supersedes" in meta else None
            if prior and (
                prior not in self.claims or self.claims[prior].get("superseded_by")
            ):
                self.rev, self.key = old
                continue
            self._claim(
                k,
                dict(
                    kind={"testimony": "belief", "decision": "observation"}.get(
                        meta["kind"], meta["kind"]
                    ),
                    statement=b["description"],
                    truth_status="unknown",
                    source=meta["source"],
                    source_refs=[b["beat_id"]],
                    audience=["party"],
                    sensitivity="party",
                    supersedes=prior,
                    terms=meta["terms"],
                    reveal_conditions=None,
                    reveal_consequences=None,
                    pin=False,
                ),
            )
            self.rev, self.key = old

    def _claim(self, k, r):
        require(k not in self.claims, "Claim already exists")
        prior = r["supersedes"]
        if prior:
            prev = self.claims.get(prior)
            require(
                prev and not prev.get("superseded_by"), "Require a current predecessor"
            )
            prev["superseded_by"] = k
        self.claims[k] = dict(
            r, claim_id=k, created_revision=self.rev, superseded_by=None
        )
        self.event(
            "correction" if prior else "claim_created",
            r["statement"],
            r["audience"],
            refs=[k, *r["source_refs"]],
        )
        return deepcopy(self.claims[k])

    def record_claim(
        self,
        claim_id,
        kind,
        statement,
        *,
        source,
        truth_status="unknown",
        audience="host",
        sensitivity=None,
        source_refs=None,
        supersedes=None,
        reveal_conditions=None,
        reveal_consequences=None,
        pin=False,
        section=None,
    ):
        require(not text(claim_id).startswith("beat:"), "Reserved party fact prefix")
        require(
            kind
            in "objective belief rumor cover promise observation inference correction".split(),
            "Unknown claim kind",
        )
        require(
            truth_status in ["true", "false", "unknown", "disputed"],
            "Use supersedes to retire a claim",
        )
        require(
            section in (None, "glossary", "table_dial", "dm_style", "scene", "thread"),
            "Invalid context section",
        )
        if section == "dm_style":
            require(scopes(audience) == ["host"], "DM notes are private")
        require(type(pin) is bool, "Boolean pin required")
        group = scopes(audience)
        sensitivity = sensitivity or (
            "public"
            if "public" in group
            else "party"
            if "party" in group
            else "private"
        )
        require(
            sensitivity in ("public", "party", "private", "secret")
            and ("public" not in group or sensitivity == "public")
            and ("party" not in group or sensitivity in ("public", "party")),
            "Sensitivity and audience conflict",
        )
        if supersedes is not None:
            text(supersedes, 512)
        if kind == "correction":
            require(supersedes, "Name the corrected claim")
        for field in [reveal_conditions, reveal_consequences]:
            if field is not None:
                text(field, 1000)
        return self._claim(
            claim_id,
            dict(
                kind=kind,
                statement=text(statement, 2000),
                source=text(source, 512),
                source_refs=ids([] if source_refs is None else source_refs),
                truth_status=truth_status,
                audience=group,
                sensitivity=sensitivity,
                supersedes=supersedes,
                reveal_conditions=reveal_conditions,
                reveal_consequences=reveal_consequences,
                pin=pin or bool(section),
                section=section,
            ),
        )

    def record_knowledge(
        self,
        actor_id,
        claim_id,
        state,
        *,
        acquired_via,
        confidence=1,
        cover_claim_id=None,
        source_actor_id=None,
    ):
        require(text(claim_id, 512) in self.claims, "Unknown claim")
        require(
            state in "knows suspects believes_false unaware must_not_learn".split(),
            "Unknown knowledge state",
        )
        require(
            acquired_via
            in "witnessed told_by read inferred roll memory host_grant".split(),
            "Unknown acquisition",
        )
        require(
            type(confidence) in (float, int) and 0 <= confidence <= 1,
            "Confidence must be 0..1",
        )
        if source_actor_id is not None:
            text(source_actor_id)
        if acquired_via == "told_by":
            require(source_actor_id, "Name the speaker")
        if cover_claim_id is not None:
            require(
                text(cover_claim_id) != claim_id
                and self.claims.get(cover_claim_id, {}).get("kind") == "cover",
                "Require a separate cover claim",
            )
        edge = dict(
            actor_id=text(actor_id),
            claim_id=claim_id,
            state=state,
            confidence=confidence,
            acquired_via=acquired_via,
            acquired_revision=self.rev,
            cover_claim_id=cover_claim_id,
            source_actor_id=source_actor_id,
        )
        self.edges.append(edge)
        learned = cover_claim_id is not None or state not in (
            "must_not_learn",
            "unaware",
        )
        self.event(
            "knowledge_changed",
            "Account learned" if learned else "Disclosure restricted",
            "actor:" + actor_id if learned else "host",
            actors=[actor_id],
            refs=[claim_id],
        )
        return deepcopy(edge)

    def at(self, revision):
        if revision is None:
            return self.rev
        require(type(revision) is int and 0 <= revision <= self.rev, "Invalid revision")
        return revision

    def viewer(self, value):
        text(value, 512)
        if value in ("host", "party", "public", "spectator"):
            return value, None
        if value.startswith("player:"):
            return value, self.seats.get(value[7:], {}).get("character_id")
        actor = value.removeprefix("actor:")
        return "actor:" + actor, actor

    def visible(self, audience, group):
        who, actor = self.viewer(audience)
        return (
            who == "host"
            or "public" in group
            or who in group
            or (
                actor is not None
                and (
                    "actor:" + actor in group
                    or actor in self.party
                    and "party" in group
                )
            )
        )

    def latest(self, actor, rev):
        return {
            x["claim_id"]: x
            for x in self.edges
            if x["actor_id"] == actor and x["acquired_revision"] <= rev
        }

    def what_did_actor_know(self, actor_id, revision=None):
        rev = self.at(revision)
        beliefs = []
        for key, x in self.latest(text(actor_id), rev).items():
            perceived = x["cover_claim_id"] or key
            if not x["cover_claim_id"] and x["state"] in ("unaware", "must_not_learn"):
                continue
            beliefs.append(
                dict(
                    statement=self.claims[perceived]["statement"],
                    state="knows" if x["cover_claim_id"] else x["state"],
                    confidence=x["confidence"],
                    acquired_revision=x["acquired_revision"],
                    acquired_via=x["acquired_via"],
                )
            )
        return dict(actor_id=actor_id, revision=rev, beliefs=beliefs)

    def scene_brief(self, cast_ids, revision=None):
        rev = self.at(revision)
        out = {}
        for actor in ids(cast_ids):
            latest = self.latest(actor, rev)
            out[actor] = dict(
                self.what_did_actor_know(actor, rev),
                constraints=[
                    dict(
                        rule="use perceived account only"
                        if x["cover_claim_id"]
                        else "do not disclose",
                        state=x["state"],
                    )
                    for x in latest.values()
                    if x["cover_claim_id"]
                    or x["state"] in ("unaware", "must_not_learn")
                ],
            )
        return out

    def view_as(self, actor_or_player, revision=None):
        return self._view(actor_or_player, revision)

    def _view(self, actor_or_player, revision=None, *, include_terms=False):
        rev = self.at(revision)
        who, actor = self.viewer(actor_or_player)
        latest = self.latest(actor, rev) if actor else {}
        rows = []
        for key, r in self.claims.items():
            if r["created_revision"] > rev or not self.visible(who, r["audience"]):
                continue
            edge = latest.get(key)
            if edge and (
                edge["cover_claim_id"] or edge["state"] in ("unaware", "must_not_learn")
            ):
                continue
            nxt = self.claims.get(r["superseded_by"])
            if (
                nxt
                and nxt["created_revision"] <= rev
                and self.visible(who, nxt["audience"])
            ):
                continue
            if who == "host":
                rows.append(dict(r, superseded_by=None))
            else:
                rows.append(
                    dict(
                        statement=r["statement"],
                        kind="observation" if r["kind"] == "cover" else r["kind"],
                        created_revision=r["created_revision"],
                        pin=r["pin"],
                        section=r.get("section"),
                        **({"terms": r.get("terms", [])} if include_terms else {}),
                    )
                )
        return dict(
            revision=rev,
            claims=rows,
            beliefs=self.what_did_actor_know(actor, rev)["beliefs"] if actor else [],
        )

    def claim_provenance(self, claim_id):
        require(text(claim_id, 512) in self.claims, "Unknown claim")
        key = claim_id
        while self.claims[key]["supersedes"]:
            key = self.claims[key]["supersedes"]
        chain = []
        while key:
            row = self.claims[key]
            chain.append(
                dict(
                    row,
                    truth_status="superseded"
                    if row["superseded_by"]
                    else row["truth_status"],
                    original_status=row["truth_status"],
                )
            )
            key = row["superseded_by"]
        keys = {r["claim_id"] for r in chain}
        linked = {}
        pending = [ref for row in chain for ref in row["source_refs"]]
        while pending:
            ref = pending.pop()
            if ref in keys or ref in linked:
                continue
            related = self.claims.get(ref)
            if related:
                linked[ref] = related
                pending.extend(related["source_refs"])
            elif ref in self.data.get("turn_receipts", {}):
                linked[ref] = dict(
                    receipt_id=ref, revision=self.data["turn_receipts"][ref]["revision"]
                )
            elif ref in self.rolls:
                linked[ref] = self.rolls[ref]
            else:
                linked[ref] = next(
                    (e for e in self.events if e["event_id"] == ref),
                    dict(external_reference=ref),
                )
        return dict(
            chain=chain,
            sources=linked,
            knowledge=[e for e in self.edges if e["claim_id"] in keys],
            events=[e for e in self.events if keys.intersection(e["source_refs"])],
        )

    def changes_since(self, revision, audience):
        rev = self.at(revision)
        out = []
        for e in self.events:
            if e["revision"] <= rev or not self.visible(audience, e["audience"]):
                continue
            if (
                audience != "host"
                and e["kind"] in ("claim_created", "correction")
                and e["source_refs"]
            ):
                actor = self.viewer(audience)[1]
                edge = self.latest(actor, self.rev).get(e["source_refs"][0])
                if edge and (
                    edge["cover_claim_id"]
                    or edge["state"] in ("unaware", "must_not_learn")
                ):
                    continue
            out.append(
                e
                if audience == "host"
                else {k: e[k] for k in ("revision", "kind", "summary")}
            )
        return out

    def open_threads(self, audience):
        rows = [
            r
            for r in self.view_as(audience)["claims"]
            if r["kind"] == "promise" or r.get("section") == "thread"
        ]
        if audience == "host":
            rows.extend(self.data.get("story", {}).get("active_plot_hooks", []))
        return rows

    def open_decision(
        self,
        decision_id,
        kind,
        prompt,
        *,
        eligible_actor_ids=None,
        eligible_seat_ids=None,
        input_mode="do",
        deadline_policy="wait",
        blocks=None,
    ):
        require(text(decision_id, 256) not in self.decisions, "Duplicate decision")
        require(
            kind
            in "exploration combat reaction roll_gate vote level_up creation clarification consent".split()
            and input_mode in MODES,
            "Invalid decision or input mode",
        )
        actors = ids([] if eligible_actor_ids is None else eligible_actor_ids)
        seats = ids([] if eligible_seat_ids is None else eligible_seat_ids)
        require(bool(actors) != bool(seats), "Choose one nonempty electorate")
        blocks = ids(["*"] if blocks is None else blocks)
        require(blocks, "Specify blocked operations")
        row = dict(
            decision_id=decision_id,
            kind=kind,
            prompt=text(prompt, 8000),
            eligible_actor_ids=actors,
            eligible_seat_ids=seats,
            input_mode=input_mode,
            deadline_policy=text(deadline_policy, 512),
            blocks=blocks,
            created_revision=self.rev,
            base_revision=self.rev,
            responses=[],
            sealed_at=None,
            resolved_revision=None,
            resolution_receipt_id=None,
        )
        self.decisions[decision_id] = row
        self.event("decision_opened", prompt, actors=actors, refs=[decision_id])
        return deepcopy(row)

    def pending_decisions(self, audience):
        who, actor = self.viewer(audience)
        out = []
        for d in self.decisions.values():
            if d["resolved_revision"] is not None:
                continue
            if who == "host":
                out.append(deepcopy(d))
                continue
            if (
                actor in d["eligible_actor_ids"]
                or who.startswith("player:")
                and who[7:] in d["eligible_seat_ids"]
            ):
                row = {
                    k: d[k]
                    for k in (
                        "decision_id",
                        "kind",
                        "prompt",
                        "input_mode",
                        "base_revision",
                        "deadline_policy",
                        "sealed_at",
                    )
                }
                row["responded"] = any(
                    (actor and r.get("actor_id") == actor)
                    or who == "player:" + str(r.get("seat_id"))
                    for r in d["responses"]
                )
                out.append(row)
        return out

    def decision(self, decision_id):
        d = self.decisions.get(text(decision_id, 256))
        require(d and not d["resolved_revision"], "No open decision")
        return d

    def respond_decision(
        self,
        decision_id,
        base_revision,
        words,
        *,
        actor_id=None,
        seat_id=None,
        input_mode=None,
    ):
        d = self.decision(decision_id)
        if (
            type(base_revision) is not int
            or base_revision != d["base_revision"]
            or self.log.get("world_revision", 0) > base_revision
        ):
            raise StateConflict("Stale intent. Request clarification.")
        require(
            not d["sealed_at"] and (actor_id is None) != (seat_id is None),
            "Sealed or ambiguous attribution",
        )
        field = "actor_id" if actor_id is not None else "seat_id"
        who = text(actor_id if actor_id is not None else seat_id)
        require(
            who in d["eligible_" + field + "s"]
            and not any(r[field] == who for r in d["responses"]),
            "Ineligible or duplicate response",
        )
        mode = d["input_mode"] if input_mode is None else input_mode
        require(mode in MODES, "Unknown input mode")
        response = {
            field: who,
            "words": text(words, 8000),
            "input_mode": mode,
            "revision": self.rev,
        }
        d["responses"].append(response)
        self.event("state_change", "Response recorded", refs=[decision_id])
        return deepcopy(response)

    def seal_decision(self, decision_id):
        d = self.decision(decision_id)
        require(
            not d["sealed_at"]
            and len(d["responses"])
            == len(d["eligible_actor_ids"] or d["eligible_seat_ids"]),
            "Missing responses or already sealed",
        )
        d["sealed_at"] = now()
        self.event("state_change", "Decision sealed", refs=[decision_id])
        return deepcopy(d)

    def resolve_decision(self, decision_id, *, clarification=None):
        d = self.decision(decision_id)
        if clarification is None:
            require(d["sealed_at"], "Seal the decision before resolution")
            require(
                self.log.get("world_revision", 0) <= d["base_revision"],
                "Stale decision needs clarification",
            )
        else:
            self.clarified = True
            d["clarification"] = text(clarification, 512)
            self.event("ruling", clarification, refs=[decision_id])
        d.update(resolved_revision=self.rev, resolution_receipt_id=self.key)
        self.event("decision_resolved", "Decision closed", refs=[decision_id, self.key])
        return deepcopy(d)

    def guard(self, method):
        require(
            not self.clarified, "Clarification cannot authorize a mechanical action"
        )
        for d in self.decisions.values():
            if d.get("relay") or d["resolved_revision"]:
                continue
            if "*" in d["blocks"] or method in d["blocks"]:
                raise StateConflict("Resolve the blocking decision first")

    def check_disclosure(self, narration, group):
        # Only compare literal account text. Human review remains necessary
        # for paraphrases, implication, and ground truth.
        mentioned = {
            r["statement"].casefold()
            for r in self.claims.values()
            if r["statement"].casefold() in narration.casefold()
        }
        if mentioned:
            for recipient in group:
                if recipient == "host":
                    continue
                view = self.view_as(recipient)
                allowed = {
                    r["statement"].casefold() for r in view["claims"] + view["beliefs"]
                }
                require(
                    mentioned <= allowed, "Narration contains a restricted statement"
                )

    def draft_narration(
        self,
        candidate_id,
        receipt_id,
        narration,
        *,
        audience="party",
        correction_of=None,
    ):
        require(text(candidate_id, 256) not in self.drafts, "Candidate already exists")
        receipt = self.data.get("turn_receipts", {}).get(text(receipt_id, 256))
        require(
            receipt and receipt["revision"] <= self.data["revision"],
            "Require an earlier committed receipt",
        )
        group = scopes(audience)
        if correction_of is not None:
            prior = self.drafts.get(text(correction_of, 256))
            require(
                prior and prior["delivered_at"] and group == prior["audience"],
                "Require a delivery to the same audience",
            )
        text(narration, 16000)
        self.check_disclosure(narration, group)
        row = dict(
            candidate_id=candidate_id,
            roll_ids=list(receipt.get("roll_ids", [])),
            base_revision=receipt["expected_revision"],
            committed_revision=receipt["revision"],
            receipt_id=receipt_id,
            receipt_digest=digest(receipt),
            narration=narration,
            narration_digest=sha256(narration.encode()).hexdigest(),
            audience=group,
            delivered_at=None,
            delivery_channel=None,
            accepted_by=[],
            reviews=[],
            correction_of=correction_of,
            created_revision=self.rev,
        )
        self.drafts[candidate_id] = row
        self.event("state_change", "Narration drafted", refs=[candidate_id, receipt_id])
        return deepcopy(row)

    def deliver_narration(self, candidate_id, delivery_channel, narration_digest):
        row = self.drafts.get(text(candidate_id, 256))
        require(
            row
            and not row["delivered_at"]
            and row["narration_digest"] == narration_digest,
            "Missing, altered or delivered candidate",
        )
        require(
            digest(self.data["turn_receipts"][row["receipt_id"]])
            == row["receipt_digest"],
            "Committed receipt changed",
        )
        if not row["correction_of"]:
            require(
                not any(
                    d["receipt_id"] == row["receipt_id"]
                    and d["audience"] == row["audience"]
                    and d["delivered_at"]
                    for d in self.drafts.values()
                ),
                "Already delivered. Use correction_of",
            )
        row.update(
            delivered_at=now(),
            delivery_channel=text(delivery_channel),
            delivered_revision=self.rev,
        )
        self.event(
            "correction" if row["correction_of"] else "narration_delivered",
            "Correction delivered" if row["correction_of"] else "Narration delivered",
            row["audience"],
            refs=[candidate_id, row["receipt_id"]],
        )
        return deepcopy(row)

    def review_narration(self, candidate_id, reviewer, action, *, note=None):
        row = self.drafts.get(text(candidate_id, 256))
        require(
            row and row["delivered_at"] and self.visible(reviewer, row["audience"]),
            "No matching delivery",
        )
        require(action in ("accept", "dispute", "correction"), "Unknown review")
        if action == "accept":
            require(reviewer not in row["accepted_by"], "Already accepted")
            row["accepted_by"].append(reviewer)
        else:
            text(note, 1000)
        row["reviews"].append(
            dict(reviewer=reviewer, action=action, note=note, revision=self.rev)
        )
        self.event("ruling", action, refs=[candidate_id])
        return deepcopy(row)

    def delivery_history(self, audience, revision_range=None):
        lo, hi = 0, self.rev
        if revision_range is not None:
            require(
                isinstance(revision_range, list) and len(revision_range) == 2,
                "Use [first,last]",
            )
            lo, hi = map(self.at, revision_range)
            require(lo <= hi, "Reversed revisions")
        rows = []
        for r in self.drafts.values():
            if (
                not r["delivered_at"]
                or not lo <= r["delivered_revision"] <= hi
                or not self.visible(audience, r["audience"])
            ):
                continue
            rows.append(
                r
                if audience == "host"
                else {
                    k: r[k]
                    for k in (
                        "narration",
                        "narration_digest",
                        "delivered_revision",
                        "committed_revision",
                        "delivered_at",
                    )
                }
            )
        return sorted(rows, key=lambda r: r["delivered_revision"])

    def context_packet(
        self, audience, purpose, budget, *, cast_ids=None, since_revision=None, query=""
    ):
        require(
            type(budget) is int and budget > 0, "Positive character budget required"
        )
        text(purpose, 256)
        require(isinstance(query, str) and len(query) <= 512, "Bounded query required")
        view = self.view_as(audience)
        host = audience == "host"
        cast = ids([] if cast_ids is None else cast_ids)
        require(host or not cast, "Cast briefs are host-only")
        mandatory = dict(
            revision=self.rev,
            purpose=purpose,
            audience=audience,
            pending=self.pending_decisions(audience),
            beliefs=view["beliefs"],
            pins=[r for r in view["claims"] if r["pin"] or r["kind"] == "promise"],
            scene_tail=[r["narration"] for r in self.delivery_history(audience)[-3:]],
            changes=self.changes_since(since_revision, audience)
            if since_revision is not None
            else [],
        )
        mandatory["scene"] = (
            {"region": self.data.get("game_state", {}).get("current_region")}
            if host or audience == "party" or self.viewer(audience)[1] in self.party
            else {}
        )
        if host:
            mandatory["changes"] = [
                dict(revision=e["revision"], kind=e["kind"])
                for e in mandatory["changes"]
            ]
            gs = self.data.get("game_state", {})
            mandatory["scene"] = dict(
                region=gs.get("current_region"),
                time=gs.get("game_time"),
                brief=self.scene_brief(cast),
            )
            mandatory["open_hooks"] = self.data.get("story", {}).get(
                "active_plot_hooks", []
            )
            # Keep the secret payload out of a routine DM brief.
            mandatory["pins"] = [
                r for r in mandatory["pins"] if r["sensitivity"] != "secret"
            ]
            mandatory["constraints"] = (
                ["Check the cast brief before disclosing private information"]
                if any(r["sensitivity"] == "secret" for r in view["claims"])
                else []
            )
        terms = words(query)
        candidates = [
            r
            for r in view["claims"]
            if r not in mandatory["pins"]
            and not (host and r["sensitivity"] == "secret")
        ]
        candidates.sort(
            key=lambda r: (
                len(terms & words(r["statement"] + " " + " ".join(r.get("terms", [])))),
                r["created_revision"],
            ),
            reverse=True,
        )

        def size(x):
            return len(json.dumps(x, ensure_ascii=False, separators=(",", ":")))

        mandatory["claims"] = []
        needed = size(mandatory)
        if needed > budget:
            return dict(
                overflow=True, mandatory_chars=needed, budget=budget, packet=None
            )
        used = needed
        for r in candidates:
            cost = size(r) + int(bool(mandatory["claims"]))
            if used + cost <= budget:
                mandatory["claims"].append(r)
                used += cost
        return dict(
            packet=mandatory,
            overflow=False,
            mandatory_chars=needed,
            budget=budget,
            used_chars=used,
            omitted=len(candidates) - len(mandatory["claims"]),
        )

    def reveal_roll(self, roll_id, *, audience="public", reason):
        row = self.rolls.get(text(roll_id))
        require(
            row and row["visibility"] == "host_until_reveal" and not row.get("reveal"),
            "Require a sealed roll",
        )
        group = scopes(audience)
        row["reveal"] = dict(
            revision=self.rev,
            audience=group,
            reason=text(reason, 512),
            event_id=self.event(
                "ruling", "Sealed roll revealed", group, refs=[roll_id]
            ),
        )
        return deepcopy(row)

    def receipt_dice(self):
        """Render only the current turn, including any same-turn public reveal."""
        from dm_engine.dice_locks import display

        rows = (self.rolls[uid] for uid in self.new_roll_ids)
        return [
            display(row, False)
            for row in rows
            if "public" in row["audience"]
            or "public" in row.get("reveal", {}).get("audience", ())
        ]

    def roll_history(self, actor_id=None, query="", *, audience="host", revision=None):
        from dm_engine.dice_locks import display

        rev = self.at(revision)
        require(
            isinstance(query, str) and len(query) <= 512, "Bounded roll query required"
        )
        rows = []
        for row in self.rolls.values():
            if (
                row["created_revision"] > rev
                or actor_id
                and row["actor_id"] != actor_id
            ):
                continue
            reveal = row.get("reveal")
            if not self.visible(audience, row["audience"]) and not (
                reveal
                and reveal["revision"] <= rev
                and self.visible(audience, reveal["audience"])
            ):
                continue
            value = display(row, audience == "host")
            if value.get("reveal", {}).get("revision", 0) > rev:
                value.pop("reveal")
            if (
                value.get("replaced_by")
                and self.rolls[value["replaced_by"]]["created_revision"] > rev
            ):
                value["replaced_by"] = None
            if (
                not query
                or query.casefold() in json.dumps(value, ensure_ascii=False).casefold()
            ):
                rows.append(value)
        return rows

    def execute(self, manager, name, args, kwargs, dice, *, _combat_plan_internal=False):
        from dm_engine.dice_locks import capture, check_request, consume, policy
        from inspect import signature

        if name in WRITES:
            if name in ("respond_decision", "seal_decision", "resolve_decision"):
                decision_id = args[0] if args else kwargs.get("decision_id")
                require(
                    not self.decision(decision_id).get("relay"),
                    "Only the relay can seal a hosted window",
                )
            if name in ("record_claim", "record_knowledge", "reveal_roll"):
                self.log["world_revision"] = self.rev
            if name == "open_decision":
                uid = args[0] if args else kwargs.get("decision_id")
                require(not text(uid).startswith("relay:"), "Reserved relay decision")
                blocks = kwargs.get("blocks")
                if blocks is not None:
                    require(
                        set(ids(blocks)) <= manager._TURN_METHODS.union({"*"}),
                        "Unknown blocked method",
                    )
            require(not dice, "Dice policy needs a mechanical operation")
            return getattr(self, name)(*args, **kwargs)
        self.guard(name)
        method = getattr(manager, name)
        bound = signature(method).bind(*args, **kwargs)
        bound.apply_defaults()
        params = bound.arguments
        if name == "encounter_tactic" and params.get("opportunity_policy") is not None and not _combat_plan_internal:
            raise StateConflict("Opportunity choices must come from resolve_pending_reaction")
        from dm_engine.combat_orchestration import (
            guard_host_combat, guard_pending_reaction, execute_plan, resume_reaction,
        )
        guard_pending_reaction(self.data, name)
        guard_host_combat(self.data, name, params)
        policy(dice)
        if name in ("resolve_combat_turn", "resolve_pending_reaction"):
            require(not dice, "Set dice visibility on individual planned operations")
            fn = execute_plan if name == "resolve_combat_turn" else resume_reaction
            return fn(manager, self, **params)
        if name == "resolve_check":
            check_request(self, params)
        with capture() as draws:
            result = method(*args, **kwargs)
        if not isinstance(result, dict) or not result.get("already_applied"):
            actor = (
                params.get("actor_id")
                or params.get("character_id")
                or params.get("caster_id")
            )
            self.event(
                "state_change",
                name,
                actors=[actor] if actor else params.get("actor_ids") or [],
                after_digest=digest(result),
            )
            self.log["world_revision"] = self.rev
            self.new_roll_ids.extend(consume(self, name, params, result, draws, dice))
            self.migrate()
        return result


def continuity_read(fn):
    from functools import wraps

    @wraps(fn)
    def read(manager, *args, **kwargs):
        return deepcopy(
            fn(Continuity(manager.get_campaign_snapshot()), *args, **kwargs)
        )

    return read


def continuity_write(fn):
    from functools import wraps

    @wraps(fn)
    def operation(manager, *args, **kwargs):
        raise ValueError("Continuity writes require apply_turn")

    return operation


class ContinuityAPI:
    """Only explicitly enumerated methods are discoverable by host agents."""


for _name in READS:
    setattr(ContinuityAPI, _name, continuity_read(getattr(Continuity, _name)))
for _name in WRITES:
    setattr(ContinuityAPI, _name, continuity_write(getattr(Continuity, _name)))
