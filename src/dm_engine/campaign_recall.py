"""Bounded party knowledge. Never search raw saves or authority-only fields."""
import hashlib
import json
import re
import unicodedata


_ASCII_WORDS = re.compile("[a-z0-9]+")


def words(text):
    if text.isascii():
        return set(_ASCII_WORDS.findall(text.lower()))
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return set(re.findall(r"[^\W_]+", "".join(c for c in normalized if not unicodedata.combining(c))))


def validate_public(beat, history):
    if "party_fact" not in beat:
        return
    meta = beat["party_fact"]
    if not isinstance(meta, dict) or set(meta) - {"kind", "source", "terms", "supersedes"}:
        raise ValueError("Specify party_fact kind, source, terms and optional supersedes")
    if meta.get("kind") not in ("observation", "testimony", "promise", "decision"):
        raise ValueError("Choose observation, testimony, promise or decision")
    terms = meta.get("terms")
    if not isinstance(terms, list) or not 1 <= len(terms) <= 8:
        raise ValueError("Supply one to eight useful search terms")
    for field, size in [(beat["beat_id"], 96), (beat["description"], 320),
                        (meta.get("source"), 100), *((term, 64) for term in terms)]:
        if not isinstance(field, str) or not field.strip() or len(field) > size or not field.isprintable():
            raise ValueError(f"Expected nonempty, single-line fact text of at most {size} characters")
    if "supersedes" in meta:
        prior = meta["supersedes"]
        if not isinstance(prior, str) or prior == beat["beat_id"]:
            raise ValueError("Supply a different prior party fact ID")
        rows = [b for b in history if isinstance(b.get("party_fact"), dict)]
        previous = next((b for b in rows if b["beat_id"] == prior), None)
        if not previous or previous["party_fact"]["source"] != meta["source"]:
            raise ValueError("Corrections require a prior fact from the same source")
        if any(b["party_fact"].get("supersedes") == prior for b in rows):
            raise ValueError("That account was already superseded")


def _attach_revisions(campaign, beats, facts):
    """Expose evidence of recording without returning private batch contents."""
    if not facts:
        return
    selected = {row["beat_id"]: row for row in facts}
    saved = {beat["beat_id"]: beat for beat in beats if beat.get("beat_id") in selected}
    for receipt in campaign.get("turn_receipts", {}).values():
        revision = receipt.get("revision")
        if type(revision) is not int or not 0 < revision <= campaign.get("revision", 0):
            continue
        for op, result in zip(receipt.get("operations", ()), receipt.get("results", ())):
            if op.get("method") != "record_narrative_beat" or not isinstance(result, dict):
                continue
            key = result.get("beat_id")
            if not isinstance(key, str) or key not in selected or saved.get(key) != result:
                continue
            args = op.get("args", [])
            requested = args[0] if args else op.get("kwargs", {}).get("beat")
            if requested == result:
                row = selected[key]
                row["committed_revision"] = min(revision, row.get("committed_revision", revision))


def _continuation(campaign, terms, offset):
    """Bind a position to a search. This is a consistency check, never authorization."""
    data = [campaign.get("campaign_id"), campaign.get("revision"), sorted(terms), offset]
    stamp = hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()[:20]
    return f"{offset}.{stamp}"


def _position(campaign, terms, cursor):
    if cursor is None:
        return 0
    if isinstance(cursor, str) and re.fullmatch(r"[1-9][0-9]{0,17}\.[a-f0-9]{20}", cursor):
        offset = int(cursor.partition(".")[0])
        if cursor == _continuation(campaign, terms, offset):
            return offset
    raise ValueError("Invalid or stale recall cursor. Restart with the original query and no cursor.")


def recall(campaign, query="", limit=4, *, cursor=None):
    if not isinstance(query, str) or len(query) > 512 or type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("Use a query of at most 512 characters and a limit from 1 to 10")
    terms = words(query)
    if query and not terms:
        raise ValueError("Use a name or search term")
    offset = _position(campaign, terms, cursor)
    beats = campaign.get("narrative_beats", [])
    current = {}
    for beat in beats:
        meta = beat.get("party_fact")
        if not isinstance(meta, dict):
            continue
        try:
            if "supersedes" in meta:
                validate_public({**beat, "party_fact": {k:v for k,v in meta.items() if k != "supersedes"}}, [])
            else:
                validate_public(beat, ())
            prior = meta.get("supersedes")
            if prior is not None and not isinstance(prior, str):
                continue
        except (KeyError, ValueError):
            continue
        key = beat["beat_id"]
        inherited = set()
        if "supersedes" in meta:
            previous = current.get(prior)
            if not previous or previous["source"] != meta["source"] or prior == key:
                continue
            inherited.update(previous["matched"])
            inherited.update(previous.get("prior_matches", ()))
            del current[prior]
        haystack = " ".join([key, meta["kind"], meta["source"], beat["description"], *meta["terms"]])
        hits = sorted(terms & words(haystack)) if terms else []
        row = dict(beat_id=key, kind=meta["kind"], source=meta["source"],
                   description=beat["description"], matched=hits)
        if inherited.difference(hits):
            row["prior_matches"] = sorted(inherited.difference(hits))
        current[key] = row
    matches = [row for row in reversed(current.values())
               if not terms or row["matched"] or row.get("prior_matches")]
    matches.sort(key=lambda row: (-(len(row["matched"]) + len(row.get("prior_matches", ()))),
                                  -len(row["matched"])))
    people = []
    if terms:
        for key, row in sorted(campaign.get("npc_registry", {}).items()):
            name = row.get("name")
            if isinstance(name, str) and terms.intersection(words(name + " " + key)):
                people.append(dict(entity_id=key[:96], name=name[:100]))
    end = offset + limit
    output = dict(facts=matches[offset:end], people=people[offset:end],
                  more=len(matches) > end or len(people) > end)
    if output["more"]:
        # A kind like "observation" can fill many pages with unrelated accounts.
        # Cover all searchable public facts, including matches through corrections.
        if terms:
            output["fact_terms"] = sorted({term for row in matches
                                           for field in ("matched", "prior_matches")
                                           for term in row.get(field, ())})
        output["next_cursor"] = _continuation(campaign, terms, end)
    _attach_revisions(campaign, beats, output["facts"])
    if terms.intersection({"rest", "rested", "resting", "recovery", "recovered", "sleep", "slept"}):
        recent = latest_rest(campaign)
        if recent:
            output["latest_rest"] = recent
    return output


def latest_rest(campaign):
    """Use the active PC's last committed rest, never a replay or another PC's sheet."""
    pc = campaign["characters"].get("active_character_id")
    if not pc:
        return None
    latest = None
    for turn in campaign.get("turn_receipts", {}).values():
        if latest and turn["revision"] < latest["revision"]:
            continue
        for op, result in zip(turn["operations"], turn["results"]):
            if op["method"] != "rest_party" or result.get("already_applied"):
                continue
            change = result.get("changes", {}).get(pc)
            if not change:
                continue
            allowed = ("hp_before", "hp_after", "skip_reason", "hit_dice_before", "hit_dice_after",
                       "shape_uses_spent_before", "shape_uses_spent_after", "slots_after")
            latest = dict(character_id=pc, revision=turn["revision"], hours=result["hours"],
                          kind=result["request"]["kind"], **{k:change[k] for k in allowed if k in change})
    return latest
