"""Player-facing output boundary. The trusted host verifies the audience and meaning."""

from html import escape
import re

from dm_engine.continuity import Continuity, ids, require, text
from dm_engine.muse import status_card

PANELS = {
    "draft": ("Draft", "Character creation in progress"),
    "private": ("Private sheet", "Details visible only to the player"),
    "waiting": ("Awaiting host update", "Current health and gear are unconfirmed"),
}

# Only high-confidence presentation failures. Dice and ordinary game terms are welcome.
TECH = re.compile(
    r"\b(?:[a-z0-9]+_[a-z0-9_]+|json|traceback|stateconflict|schema|api key|"
    r"revision\s*[:=#]?\s*\d+|campaign id|event id|tool call|"
    r"calling the resolver|updating the database|saving state|validation error)\b"
    r"|\b(?:scripts|src|campaigns)/|\.venv/|\x60{3}|[{}]|<[/!a-z]|\bcharacter status\b",
    re.I,
)


def check_prose(body):
    text(body, 16000)
    require(
        not TECH.search(body),
        "Rewrite the player text without technical traces, markup or embedded cards",
    )
    return body.strip()


def panel(audience, fmt, draft=None):
    title, detail = PANELS[audience]
    if draft is not None:
        require(audience == "draft", "Draft fields require draft mode")
        detail = check_prose(text(draft, 360))
    header = "Character Status · " + title
    if fmt == "text":
        return header + "\n" + detail
    return (
        '<section aria-label="Character status" style="padding:12px 16px;background:#fff9e9;'
        'color:#282f29;border-left:4px solid #99602f;border-radius:8px">'
        f"<strong>{escape(header)}</strong><div>{escape(detail)}</div></section>"
    )


def compose(
    manager,
    body,
    *,
    audience,
    format="text",
    character_ids=None,
    revision=None,
    draft=None,
):
    body = check_prose(body)
    require(format in ("html", "text"), "Use html or text")
    require(audience in (*PANELS, "owner", "party"), "Select an explicit audience")
    if audience in PANELS:
        require(
            character_ids is None and revision is None,
            "Fallback cards cannot include a sheet",
        )
        cards = [panel(audience, format, draft)]
    else:
        require(
            manager is not None and type(revision) is int and draft is None,
            "Verify a campaign and revision",
        )
        pcs = ids(character_ids)
        require(
            1 <= len(pcs) <= 6 and (audience == "party" or len(pcs) == 1),
            "Verify the addressees",
        )
        cards = []
        for pc in pcs:
            card = status_card(manager, pc, audience=audience, format=format)
            require(
                manager.active_campaign["revision"] == revision,
                "Refresh before presenting the sheet",
            )
            cards.append(card)
    if manager is not None:
        data = manager.get_campaign_snapshot()
        if revision is not None:
            require(data["revision"] == revision, "Refresh before sending")
        recipient = "actor:" + pcs[0] if audience == "owner" else "party"
        Continuity(data).check_disclosure(body + "\n" + (draft or ""), [recipient])
    if format == "html":
        return "<p>" + escape(body).replace("\n", "<br>") + "</p>" + "".join(cards)
    return body + "\n\n" + "\n\n".join(cards)


def public_text(host, window_id, field, value):
    """Finish new Telegram DM posts. Leave exact saved retries untouched."""
    data = host.snapshot()
    mp = data["multiplayer"]
    previous = mp.get("current") or {}
    if previous.get("id") == window_id and previous.get(field) == value and value:
        return value
    text(value, 16000)
    parts = value.split("\n\nCharacter Status")
    check_prose(parts[0])
    Continuity(data).check_disclosure(parts[0], ["party"])
    if len(parts) == 1:
        return compose(None, value, audience="private")
    cards = ["Character Status" + p for p in parts[1:]]
    if len(cards) == 1 and cards[0] in (
        panel("private", "text"),
        panel("waiting", "text"),
    ):
        return value
    allowed = set()
    for seat in mp["seats"].values():
        allowed.add(
            status_card(host.m, seat["character_id"], audience="party", format="text")
        )
        require(
            host.m.active_campaign["revision"] == data["revision"],
            "Refresh before posting",
        )
    require(
        len(set(cards)) == len(cards) and set(cards) <= allowed,
        "Use current approved shared cards or the private panel",
    )
    return value
