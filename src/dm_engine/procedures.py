"""Rank stable procedure IDs without fetching the underlying Markdown until requested."""

from functools import lru_cache
from pathlib import Path
from collections import Counter
from math import log
import re
from dm_engine.continuity import require, text
from dm_engine.procedure_index import INDEX
from dm_engine.tool_delivery import terms, tokens
from dm_engine.tool_vocabulary import VOCAB


def package_root(root):
    for layout in (".agents/skills", ".claude/skills", "skills"):
        package = root / layout / "pliny-dm"
        if (package / "SKILL.md").is_file():
            return package / "references"
    raise ValueError("Install a complete Pliny DM skill package")


MODES = ("solo", "host", "guest")
UNIVERSAL = ("voice", "footer")
STATE = {
    "encounter": "combat",
    "pending_decisions": "decision",
    "resolve_travel_encounter": "travel",
    "dungeon_room": "dungeon",
    "advancement": "levels",
    "scene_brief": "belief",
}


def registry():
    rows = {}
    for line in INDEX.strip().splitlines():
        uid, file, heading, keywords, ops, needs, related = line.split("|")
        require(
            uid not in rows and set(ops.split()) <= VOCAB.keys(),
            f"Invalid procedure {uid}",
        )
        modes = (
            ("host",)
            if file == "host"
            else ("guest",)
            if file == "guest"
            else MODES
            if file in ("narration", "muse", "feedback")
            else ("solo", "host")
        )
        if uid == "cards":
            modes = ("solo", "host")
        if uid == "journal":
            modes = ("solo",)
        rows[uid] = dict(
            id=uid,
            file=file,
            heading=heading,
            keywords=keywords,
            operations=ops.split(),
            requires=needs.split(),
            related=related.split(),
            modes=modes,
            priority="always"
            if uid in UNIVERSAL
            else "conditional"
            if uid in (*STATE.values(), "host", "guest", "muse")
            else "reference",
        )
    for row in rows.values():
        require(
            set(row["requires"] + row["related"]) <= rows.keys(),
            "Missing procedure link",
        )
    return rows


ROWS = registry()
SIGNALS = {k: terms(row["keywords"]) for k, row in ROWS.items()}
COUNTS = Counter(w for signals in SIGNALS.values() for w in signals)
OWNERS = Counter(name for row in ROWS.values() for name in row["operations"])
PHRASES = {
    "shape": ("turns into", "change into", "turn into", "wild shape", "change form"),
    "survival": ("first aid", "death save"),
    "monster": ("natural attack", "breakable part", "monster weakness", "counter marvel", "monster turn"),
    "boss": ("lair action", "legendary action"),
    "resume": ("sealed multiplayer", "resume a sealed"),
    "preview": (
        "before saving",
        "final build",
        "would look",
        "before committing",
        "before i decide",
        "try out",
    ),
    "pursuit": ("chase", "fleeing", "cut off"),
    "muse": ("group status", "shared status", "public card"),
    "transfer": ("another campaign", "bring my", "into this one"),
    "end": ("end turn", "end my turn", "who s up", "next combatant"),
    "travel": ("how long until", "mountain pass", "can we reach", "by noon"),
    "merchant": ("seller swears", "merchant says", "worth buying"),
    "belief": ("who knows", "cover story", "false identity"),
    "battle-magic": ("friendly fire", "area of effect", "combat magic"),
    "ritual": ("outside combat", "outside battle"),
    "levels": ("level up", "next level"),
    "recall": ("who told", "last time"),
    "setup": ("first time", "set up multiplayer"),
    "host": ("waiting on", "waiting for", "sealed window"),
    "options": ("which classes", "point buy", "standard array"),
    "world": ("short rest", "long rest"),
    "commit": ("go through", "cut out", "try again"),
    "trigger": ("ward drop", "drop concentration"),
    "setbacks": ("turned away", "other ways", "what else"),
    "comparison": ("first character", "one choice"),
    "class": ("class feature", "my field"),
    "effect": ("fire damage", "fall damage"),
    "sources": ("79 ce", "really there"),
}


@lru_cache(maxsize=32)
def sections(file):
    root = package_root(Path(__file__).resolve().parents[2])
    path = root / (file + ".md")
    require(
        file in {r["file"] for r in ROWS.values()}
        and not path.is_symlink()
        and path.resolve().is_relative_to(root.resolve()),
        "Invalid reference",
    )
    result = {}
    fence = False
    for line in path.read_text(encoding="utf8").splitlines():
        if line.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^#{1,3} (.+)", line)
        if m:
            heading = m.group(1)
            require(heading not in result, "Duplicate section")
            result[heading] = []
        if result:
            result[heading].append(line)
    require(not fence, "Unclosed example")
    return result


def fetch(uid):
    row = ROWS[uid]
    matches = [
        (k, v) for k, v in sections(row["file"]).items() if k.startswith(row["heading"])
    ]
    require(len(matches) == 1, f"Missing or ambiguous section {uid}")
    title, lines = matches[0]
    body = "\n".join(lines).strip()
    require(len(body.splitlines()) > 1, "Empty procedure")
    return dict(row, title=title, body=body, chars=len(body), words=len(body.split()))


def route(query, *, mode="solo", surface="chat", state=(), methods=()):
    text(query, 1024)
    require(
        mode in MODES and surface in ("chat", "muse", "telegram"),
        "Specify play mode and surface",
    )
    required = list(UNIVERSAL)
    if mode != "solo":
        required.append(mode)
    if surface == "muse":
        required.append("muse")
    if mode != "guest":
        required.extend(STATE[x] for x in state if x in STATE)
    wanted = terms(query)
    phrase = " ".join(tokens(query))
    scored = []
    for uid, row in ROWS.items():
        if mode not in row["modes"]:
            continue
        score = sum(
            log(1 + len(ROWS) / COUNTS[w]) for w in sorted(wanted & SIGNALS[uid])
        )
        if any(f" {p} " in f" {phrase} " for p in PHRASES.get(uid, ())):
            score += 6
        score += max(
            (
                # A uniquely documented first choice has a strong direct route.
                # Shared operations need the query to distinguish their procedures.
                (6 if i == 0 and OWNERS[name] == 1 else (6 - i) / 3)
                for i, name in enumerate(methods[:5])
                if name in row["operations"]
            ),
            default=0,
        )
        if (
            (surface == "muse" or "muse" in wanted)
            and uid in ("comparison", "targets")
            and score
        ):
            score += 4
        if phrase == uid.replace("-", " "):
            score += 20
        if score:
            scored.append((-score, uid))
    return dict(
        required=list(dict.fromkeys(required)),
        ranked=[uid for _, uid in sorted(scored)[:5]],
    )


def directory(mode=None):
    """A one-time terse heading list for a trusted DM. No procedure bodies."""
    require(mode in (*MODES, None), "Unknown play mode")
    return {
        uid: f"{row['file']}.md · {fetch(uid)['title']}"
        for uid, row in ROWS.items()
        if mode is None or mode in row["modes"]
    }


def procedures(
    query=None,
    *,
    section=None,
    mode="solo",
    surface="chat",
    budget=3500,
    state=(),
    methods=(),
):
    require(
        type(budget) is int and 0 < budget <= 48000,
        "Use a character budget from 1 to 48000",
    )
    require(
        (section is None) != (query is None), "Specify a query or one exact section"
    )
    if section is not None:
        require(
            text(section) in ROWS and mode in ROWS[section]["modes"],
            "Unknown or out-of-mode section",
        )
        query = section
    plan = route(query, mode=mode, surface=surface, state=state, methods=methods)
    if section:
        plan["ranked"] = [section]
        plan["required"] = list(dict.fromkeys([*plan["required"], section]))

    def expand(keys):
        ordered = []

        def visit(uid, path):
            require(
                uid not in path and mode in ROWS[uid]["modes"],
                "Invalid procedure dependency",
            )
            if uid in ordered:
                return
            for other in ROWS[uid]["requires"]:
                visit(other, path | {uid})
            ordered.append(uid)

        for key in keys:
            visit(key, set())
        return ordered

    required = expand(plan["required"])
    plan["required"] = required
    items = {uid: fetch(uid) for uid in required}
    needed = sum(row["chars"] for row in items.values())
    out = dict(
        plan,
        budget=budget,
        mandatory_chars=needed,
        overflow=needed > budget,
        sections=[],
        used_chars=0,
    )
    if out["overflow"]:
        return out
    used = needed
    omitted = []
    for uid in plan["ranked"]:
        extra = {k: fetch(k) for k in expand([uid]) if k not in items}
        cost = sum(row["chars"] for row in extra.values())
        if used + cost > budget:
            omitted.append(uid)
            continue
        items.update(extra)
        used += cost
    return dict(out, used_chars=used, sections=list(items.values()), omitted=omitted)
