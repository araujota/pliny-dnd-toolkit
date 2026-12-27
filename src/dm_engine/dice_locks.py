"""Observe actual named streams within one synchronous campaign mutation."""

from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from random import Random
from dm_engine.continuity import require, text, digest
from dm_engine.campaign_repository import StateConflict

_current = ContextVar("campaign_rolls", default=None)


@contextmanager
def capture():
    draws = []
    token = _current.set(draws)
    try:
        yield draws
    finally:
        _current.reset(token)


class ObservedStream(Random):
    def __init__(self, seed, name):
        self.name = name
        super().__init__(seed)

    def randint(self, a, b):
        value = super().randint(a, b)
        rows = _current.get()
        if rows is not None and a == 1:
            rows.append(
                dict(
                    stream=self.name,
                    faces=[value],
                    dice_expression=f"1d{b}",
                    result=value,
                    modifiers={},
                )
            )
        return value


def group(stream, expression, faces, modifier):
    rows = _current.get()
    if rows is not None and faces:
        rows[-len(faces) :] = [
            dict(
                stream=stream,
                dice_expression=expression,
                faces=list(faces),
                modifiers={"expression": modifier},
                result=sum(faces) + modifier,
            )
        ]


def identity(params):
    # The display key and description are deliberately excluded.
    params = dict(params, opponent_ids=params.get("opponent_ids") or [])
    return digest(
        {
            k: sorted(v) if isinstance(v, list) else v
            for k, v in params.items()
            if k
            in (
                "actor_ids",
                "ability",
                "skill",
                "save",
                "opponent_ids",
                "opposing_ability",
                "opposing_skill",
                "chase_key",
            )
        }
    )


def check_request(c, params):
    key = params["check_key"]
    attempts = c.log.setdefault("attempts", {})
    prior = c.data["game_state"].get("check_receipts", {})
    attempt = params.get("attempt_id")
    reroll = params.get("reroll_of")
    why = params.get("new_attempt_reason")
    if attempt is not None:
        text(attempt)
    if why is not None:
        text(why, 512)
    signature = identity(params)
    # Named chase steps already have their own advancing domain state.
    if params.get("chase_key"):
        require(not reroll, "Chase steps cannot be rerolled")
        return
    if key in prior:
        if key in attempts and (
            attempts[key]["attempt_id"] != attempt
            or attempts[key].get("reroll_of") != reroll
            or attempts[key].get("reason") != why
        ):
            raise StateConflict("Check identity changed")
        return
    if reroll is not None:
        old = c.rolls.get(text(reroll))
        require(
            old
            and old.get("check_key") in prior
            and not old.get("replaced_by")
            and why,
            "Require a live check roll and explicit correction reason",
        )
        original = prior[old["check_key"]]["request"]
        require(
            signature == identity(original)
            and len(params["actor_ids"]) == 1
            and not params.get("opponent_ids")
            and not any(
                p.get(k)
                for p in (original, params)
                for k in ("impact", "consequences", "chase_key")
            ),
            "Correct consequential state separately. Only a single unawarded check can be rerolled",
        )
        c.event("ruling", why, refs=[reroll])
    elif attempt is not None:
        require(
            why and not any(r["attempt_id"] == attempt for r in attempts.values()),
            "A distinct attempt needs new stakes and a fresh ID",
        )
        c.event("ruling", why, refs=[attempt])
    elif any(identity(v["request"]) == signature for v in prior.values()):
        raise StateConflict(
            "Check already locked. Recover the prior result or identify a distinct attempt with new stakes."
        )
    attempts[key] = dict(
        attempt_id=attempt, identity=signature, reroll_of=reroll, reason=why
    )


def policy(options):
    require(
        isinstance(options, dict)
        and not set(options) - {"visibility", "hidden_reason", "hide_dc"},
        "Invalid dice policy",
    )
    value = options.get("visibility", "public")
    require(
        value in ("public", "party", "owner", "host_until_reveal")
        and type(options.get("hide_dc", False)) is bool,
        "Invalid roll visibility",
    )
    if value == "host_until_reveal" or options.get("hide_dc"):
        text(options.get("hidden_reason"), 512)
    return value


def mark(
    actor,
    *,
    count=1,
    offset=0,
    total,
    modifiers,
    dc=None,
    outcome=None,
    advantage=None,
    purpose=None,
    effective_faces=None,
):
    """Annotate the exact draw(s) that the rule just consumed, even on tied faces."""
    rows = _current.get()
    if rows is None:
        return
    end = len(rows) - offset
    if count < 1 or end < count:
        return
    batch = rows[end - count : end]
    row = batch[0]
    row.update(
        actor_id=actor,
        faces=[face for item in batch for face in item["faces"]],
        modifiers=modifiers,
        dc=dc,
        result=total,
        advantage_state=advantage or "normal",
    )
    if effective_faces is not None and row["faces"] != list(effective_faces):
        row["effective_faces"] = list(effective_faces)
    if outcome is not None:
        row["outcome"] = getattr(outcome, "value", outcome)
    if purpose:
        row["purpose"] = purpose
    rows[end - count : end] = [row]


def resolution(actor, rule, *, count=1, advantage=False, source="saving throw"):
    mark(
        actor,
        count=count,
        total=rule.total,
        dc=rule.dc,
        outcome=rule.outcome,
        modifiers={source: rule.modifier},
        purpose=source,
        advantage=("advantage" if advantage else "disadvantage")
        if count > 1
        else "normal",
    )


def annotate(draws, result, params):
    # Opposing thresholds are determined only after the other side rolls.
    if isinstance(result, dict):
        for check in result.get("opposition", []) or []:
            if isinstance(check, dict):
                for row in draws:
                    if row["stream"] == check.get("stream"):
                        row.update(
                            dc=check["dc"],
                            outcome="success" if check["success"] else "failure",
                        )


def consume(c, method, params, result, draws, options):
    if not draws or isinstance(result, dict) and result.get("already_applied"):
        return []
    visibility = policy(options)
    annotate(draws, result, params)
    ids = []
    for draw in draws:
        owner = (
            draw.get("actor_id")
            or params.get("actor_id")
            or params.get("character_id")
            or params.get("caster_id")
        )
        if not owner and len(params.get("actor_ids") or []) == 1:
            owner = params["actor_ids"][0]
        require(
            visibility != "owner" or owner, "Owner visibility needs an identified actor"
        )
        roll_id = f"roll-{len(c.rolls) + 1}"
        group = {"host_until_reveal": "host", "owner": "actor:" + str(owner)}.get(
            visibility, visibility
        )
        # Generated content and hidden map construction have no public dice contract.
        if not options and method in (
            "start_named_boss_encounter",
            "start_regional_encounter",
            "start_dungeon_encounter",
            "generate_dungeon",
            "discover_dungeon",
            "create_regional_dungeon",
            "generate_named_npc",
            "create_character",
            "confirm_character",
            "claim_enemy_loot",
            "claim_dungeon_loot",
            "claim_container_loot",
        ):
            group = "host"
        if draw["stream"] == "initiative" and not options:
            group = "public"
        entry = dict(
            draw,
            roll_id=roll_id,
            check_key=params.get("check_key", params.get("action_key", c.key)),
            actor_id=owner,
            purpose=params.get("reason")
            or draw.get("purpose")
            or params.get("action_id")
            or method,
            visibility="host_until_reveal" if group == "host" else visibility,
            audience=[group],
            created_revision=c.rev,
            turn_key=c.key,
            dc=draw.get("dc"),
            hide_dc=options.get("hide_dc", False),
            hidden_reason=options.get("hidden_reason")
            or ("Unrevealed generated content" if group == "host" else None),
            advantage_state=draw.get("advantage_state", "normal"),
            reroll_of=params.get("reroll_of"),
            replaced_by=None,
        )
        if entry["reroll_of"]:
            old = c.rolls[entry["reroll_of"]]
            require(
                old["visibility"] == entry["visibility"], "Preserve roll visibility"
            )
            require(
                not old["hide_dc"] or entry["hide_dc"], "Preserve the sealed target"
            )
            old["replaced_by"] = roll_id
            c.event(
                "correction",
                "Check rerolled by explicit ruling",
                group,
                refs=[entry["reroll_of"], roll_id],
            )
        entry["consumed_by_event_id"] = c.event(
            "dice_locked",
            "Dice locked",
            group,
            refs=[roll_id],
            actors=[owner] if owner else [],
        )
        c.rolls[roll_id] = entry
        ids.append(roll_id)
    return ids


def display(row, host):
    value = (
        deepcopy(row)
        if host
        else {
            k: row[k]
            for k in (
                "roll_id",
                "faces",
                "effective_faces",
                "dice_expression",
                "modifiers",
                "result",
                "advantage_state",
                "created_revision",
                "outcome",
            )
            if k in row
        }
    )
    if not row["hide_dc"] or host:
        value["dc"] = row["dc"]
    bonus = sum(row["modifiers"].values())
    faces = str(row["faces"])
    if "effective_faces" in row:
        faces += f" → {row['effective_faces']}"
    value["text"] = (
        f"{faces} {bonus:+d} = {row['result']} ({row['dice_expression']}, {row['advantage_state']})"
    )
    if value.get("dc") is not None:
        value["text"] += f" vs {value['dc']}"
    if value.get("outcome"):
        value["text"] += " " + str(value["outcome"])
    return value
