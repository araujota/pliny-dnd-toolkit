"""Bounded advisory discovery. Never execute the methods selected by a query."""

from collections import Counter
from functools import lru_cache
from math import log
import re
import unicodedata

from dm_engine.agent_operations import INTENT_TERMS, describe
from dm_engine.continuity import Continuity, ids, require, text
from dm_engine.tool_vocabulary import VOCAB

STOP = set(
    "a an the i me my we our us you this these that it and or to for by is are was were how can could do does did what which with in at of on please as from before after about into another now have has show who when where why whose would should if but again ll ve s d m re want his her she he their they him them any those there here still left also really let try".split()
)


def tokens(value):
    raw = unicodedata.normalize("NFKD", value.casefold())
    return re.findall(
        r"[^\W_]+", "".join(c for c in raw if not unicodedata.combining(c))
    )


def terms(value):
    return {
        w[:-2]
        if w.endswith(("sses", "ches", "shes", "xes", "oes"))
        else w[:-1]
        if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us"))
        else w
        for w in tokens(value)
        if w not in STOP
    }


@lru_cache(maxsize=1)
def index():
    rows = {}
    counts = Counter()
    for name, (purpose, extra) in VOCAB.items():
        aliases = (*INTENT_TERMS.get(name, ()), *extra)
        phrases = {" ".join(tokens(x)) for x in aliases}
        primary = terms(name)
        all_words = primary | terms(purpose + " " + " ".join(aliases))
        counts.update(all_words)
        # Match intent phrases even when all their words are stop words.
        filler_phrases = tuple(f" {a} " for a in phrases if " " in a and not terms(a))
        rows[name] = (primary, all_words, phrases, filler_phrases)
    return rows, {word: log(1 + len(rows) / n) for word, n in counts.items()}


def search_tools(manager, reads, query, *, mode=None, limit=5, offset=0):
    """Only inspect static vocabulary. Full parameter reflection is deferred."""
    text(query, 1024)
    require(mode in (None, "read", "turn"), "Use read or turn")
    require(
        type(limit) is int and 1 <= limit <= 10 and type(offset) is int and offset >= 0,
        "Use limit 1..10 and nonnegative offset",
    )
    rows, weight = index()
    wanted = terms(query)
    parts = tokens(query)
    phrase = " ".join(parts)
    # Conversation openers can resemble commands ("give me the initiative").
    # Keep them in phrase matching, but suppress their unrelated tool matches.
    if phrase.startswith(("give me ", "tell me ", "show me ", "read me ")):
        wanted.discard(phrase.split()[0])
    lead = next((w for w in parts if w not in STOP), "")
    informational = phrase.startswith(
        ("give me ", "tell me ", "show me ", "remind me ", "read me ")
    ) or phrase.startswith(
        (
            "who ",
            "whose ",
            "which ",
            "what ",
            "where ",
            "how long ",
            "are we ",
            "can i see ",
            "did ",
            "have we ",
        )
    )
    results = []
    padded = f" {phrase} "
    for name, (primary, all_words, aliases, filler_phrases) in rows.items():
        kind = "read" if name in reads else "turn"
        if (kind == "turn" and name not in manager._TURN_METHODS) or (
            mode and kind != mode
        ):
            continue
        exact = query.strip().casefold() == name
        hits = wanted & all_words
        if (
            not exact
            and not hits
            and phrase not in aliases
            and not (filler_phrases and any(a in padded for a in filler_phrases))
        ):
            continue
        score = sum(weight[w] * (1.35 if w in primary else 1) for w in sorted(hits))
        # Preserve multiword phrases even when filler words would be discarded.
        bonus = max(
            (len(a.split()) for a in aliases if " " in a and f" {a} " in padded),
            default=0,
        )
        # A leading verb such as "sell" should outweigh a coincidental object.
        if lead in primary or lead in aliases:
            score += 3
        if lead == VOCAB[name][0].split()[0].casefold() and lead in hits:
            score += 1
        if informational and kind == "read":
            score += 2
        rank = (
            exact,
            phrase == name.replace("_", " "),
            phrase in aliases,
            score + 5 * bonus,
        )
        results.append((rank, name, kind))
    results.sort(key=lambda row: row[1])
    results.sort(key=lambda row: row[0], reverse=True)
    page = results[offset : offset + limit]
    return dict(
        tools=[dict(method=n, mode=k, purpose=VOCAB[n][0]) for _, n, k in page],
        total=len(results),
        next_offset=offset + limit if offset + limit < len(results) else None,
        next="describe_tool"
        if page
        else "Clarify intent or try other terms. Never invent mechanics.",
    )


def describe_tool(manager, reads, name):
    text(name)
    if name in reads:
        return describe(name, reads[name], "read")
    require(name in manager._TURN_METHODS, "Unknown public operation")
    return describe(name, getattr(manager, name), "turn")


# Conditions describe branches to consider, never a list of writes to submit.
ROUTES = (
    (
        "sneak stealth persuasion deceive disguise disguised",
        "Check uncertainty and witnesses",
        "scene_brief resolve_check",
    ),
    (
        "attack hit stab shoot strike knock fight combat",
        "Verify encounter, actor, range and legal action",
        "encounter actor resolve_combat_action",
    ),
    (
        "steal loot confiscate keys corpse",
        "Verify possession, access and defeat before taking anything",
        "inspect_custody custody claim_enemy_loot",
    ),
    (
        "enter door warehouse gate alias disguise disguised",
        "Verify identity, access and location",
        "scene_brief local_inquiry record_location",
    ),
    (
        "dungeon ruins tomb",
        "Check known entrances and current room",
        "dungeon_map dungeon_room enter_dungeon move_dungeon",
    ),
    (
        "cast spell ritual",
        "Check spell rules and select combat or regional casting",
        "spell_rule resolve_combat_action cast_regional_spell",
    ),
    (
        "buy sell shop price",
        "Check stock, price and purse before trade",
        "regional_workshop character_sheet buy_item sell_item",
    ),
    (
        "travel sail ride journey",
        "Check route and pending interruption before continuing",
        "travel_status resolve_travel_encounter travel",
    ),
    (
        "level subclass advancement",
        "Check advancement and available choices",
        "advancement class_options apply_level_up",
    ),
    (
        "create build hero",
        "Preview a build before confirmation",
        "player_options preview_character confirm_character",
    ),
    (
        "inventory backpack gear wear wield equip",
        "Check ownership, slots and equipment rules",
        "character_sheet item_rule equip_item",
    ),
    (
        "forge craft brew",
        "Check workshop, ingredients and inventory",
        "regional_workshop character_sheet craft_item",
    ),
    (
        "pending reply vote",
        "Check eligibility and base revision before collecting intent",
        "pending_decisions respond_decision seal_decision resolve_decision",
    ),
    (
        "secret rumor promise tell",
        "Check previous accounts and actual witnesses",
        "campaign_recall scene_brief record_claim record_knowledge",
    ),
)


def cues(data):
    gs = data["game_state"]
    log = data.get("continuity", {})
    result = []
    if any(not d["resolved_revision"] for d in log.get("decisions", {}).values()):
        result.append("pending_decisions")
    if any(
        e["state"]["status"] == "active"
        for e in gs.get("mechanical_encounters", {}).values()
    ):
        result.append("encounter")
    if ((gs.get("journey") or {}).get("encounter") or {}).get("state") == "pending":
        result.append("resolve_travel_encounter")
    if gs.get("active_dungeon"):
        result.append("dungeon_room")
    if any(
        r.get("xp_tracker", {}).get("pending_level_up")
        for r in data.get("characters", {}).get("roster", [])
    ):
        result.append("advancement")
    return result


def turn_guide(
    manager,
    reads,
    query,
    *,
    audience="party",
    cast_ids=None,
    surface="chat",
    procedure_budget=None,
    section=None,
):
    """DM-only advice with a separately scoped fact list."""
    tools = search_tools(manager, reads, query)
    cast = ids([] if cast_ids is None else cast_ids)
    require(len(cast) <= 12, "Use at most twelve cast IDs")
    data = manager.get_campaign_snapshot()
    journal = Continuity(data)
    view = journal._view(audience, include_terms=True)
    gs = data["game_state"]
    region = gs.get("current_region") or data["settings"].get("starting_region", "")
    wanted = terms(query)
    context = terms(" ".join([region or "", *cast]))
    if audience == "host":
        for uid in cast:
            npc = gs.get("mechanical_npcs", {}).get(uid) or data.get(
                "npc_registry", {}
            ).get(uid, {})
            context.update(terms(str(npc.get("name", ""))))
        for pc in data.get("characters", {}).get("roster", []):
            if pc.get("character_id") in cast:
                context.update(terms(pc.get("character_name", "")))
        for hook in data.get("story", {}).get("active_plot_hooks", []):
            if isinstance(hook, dict):
                context.update(terms(str(hook.get("title", ""))))
    ranked = []
    for row in view["claims"] + view["beliefs"]:
        if row.get("sensitivity") == "secret":
            continue
        label = row["statement"]
        keys = terms(label + " " + " ".join(row.get("terms", ())))
        score = (
            4 * len(keys & wanted)
            + 2 * len(keys & context)
            + int(
                bool(row.get("pin") or row.get("kind") == "promise" or row.get("state"))
            )
        )
        if score:
            ranked.append(
                (
                    score,
                    row.get("created_revision", row.get("acquired_revision", 0)),
                    label,
                    row.get("state", row.get("kind")),
                )
            )
    ranked.sort(key=lambda x: x[:2], reverse=True)
    facts = []
    remaining = 900
    for _, _, label, kind in ranked:
        if len(facts) < 5 and len(label) <= remaining:
            facts.append(dict(account=kind, statement=label))
            remaining -= len(label)
    # Also route synonyms such as bluff and swing through the highest ranked method.
    best = tools["tools"][0]["method"] if tools["tools"] else None
    routes = [
        dict(condition=condition, consider=names.split())
        for triggers, condition, names in ROUTES
        if terms(triggers) & wanted or best == names.split()[-1]
    ]
    from dm_engine.procedures import route, procedures

    checks = cues(data) + (["scene_brief"] if cast else [])
    params = dict(
        mode="host" if data.get("multiplayer", {}).get("enabled") else "solo",
        surface=surface,
        state=checks,
        methods=[t["method"] for t in tools["tools"]],
    )
    if section is not None:
        plan = procedures(
            section=section,
            budget=3500 if procedure_budget is None else procedure_budget,
            **params,
        )
    elif procedure_budget is not None:
        plan = procedures(query, budget=procedure_budget, **params)
    else:
        plan = route(query, **params)
    return dict(
        revision=data["revision"],
        procedures=plan,
        check_first=checks,
        discovery=tools,
        guidance=routes[:5],
        more_guidance=len(routes) > 5,
        audience=audience,
        facts=facts,
        omitted=len(ranked) - len(facts),
        next="Use scene_brief for each witness and context_packet for full recall. Verify each prerequisite and stop at unresolved choices.",
    )
