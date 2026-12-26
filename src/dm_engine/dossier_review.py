"""Keep editorial review attached to the exact prose and evidence examined."""
import hashlib
import json

PLAY_CLASSES = frozenset({"material evidence", "reported tradition", "attributed report"})
COMPARISONS = frozenset({"later comparison", "undated comparison"})
FIELDS = ("historical_baseline", "daily_life", "religion_and_myth")


def fingerprint(text, claims, limit):
    payload = json.dumps([text, claims, limit], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def verified_fields(dossier, evidence, review):
    """Omit stale or unscoped endorsements. Never infer approval from a region ID."""
    by_id = {r["id"]: r for r in evidence if r["region_id"] == dossier["id"]
             and r["as_of_year"] == dossier["as_of_year"]}
    result = {}
    for field in FIELDS:
        item = review.get(field, {})
        ids = item.get("claims", [])
        limit = item.get("limit", "")
        if not ids or not limit.strip() or not all(key in by_id for key in ids):
            continue
        digest = fingerprint(dossier[field], [by_id[key] for key in ids], limit)
        if item.get("sha256") == digest:
            result[field] = dict(claims=list(ids), limit=limit)
    return result
