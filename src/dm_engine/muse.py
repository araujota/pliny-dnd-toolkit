"""Audience-specific presentation for a trusted DM. No network or save writes."""

from copy import deepcopy
from html import escape
from dm_engine.actor_factory import modifier
from dm_engine.campaign_progression import initialize_xp
from dm_engine.class_systems import POOLS
from dm_engine.encounter_director import EncounterDirector
from dm_engine.mastery import decisions


def title(value):
    return value.replace("_", " ").title()


def label(world, kind, key):
    try:
        entry = world.lookup(kind, key)
    except KeyError:
        return "Uncatalogued item"
    return entry.get("display_name") or entry.get("name") or title(key)


def inventory(world, entry):
    key = entry.get("item_id")
    kind = "magic_item" if key in world.ids("magic_item") or str(key).startswith("gift1__") else "item"
    item = label(world, kind, key)
    if entry.get("quantity", 1) != 1:
        item += f" ×{entry['quantity']}"
    if entry.get("attuned"):
        item += " · attuned"
    if "charges" in entry:
        item += f" · {entry['charges']} charges"
    if entry.get("owner_id"):
        item += " · held for another"
    return item


def sections(d, a, row):
    world = d.world
    gs = d.gs
    shape = a.profile.get("wild_shape")
    state = gs.get("techniques", {}).get(a.id, {})
    stats = a.ability_scores.to_dict()
    cls = a.class_id
    path = a.subclass_id
    identity = [label(world, "class", cls)]
    if path:
        identity.append(world.lookup("subclass", cls)[path]["display_name"])
    identity.append(f"Level {a.level}")
    conditions = [title(k) for k in a.conditions]
    if a.is_dead:
        conditions.append("Dead")
    elif not a.hp_current:
        conditions.append(
            "Stable"
            if a.is_stable
            else f"Death saves {a.death_save_successes} passed · {a.death_save_failures} failed"
        )
    if a.profile.get("captured_by"):
        conditions.append("Captured")
    if shape:
        conditions.extend(
            [
                label(world, "creature", shape["creature_id"]),
                f"Base HP {a.profile['base_hp']}/{a.profile['base_max']}",
                f"{shape['remaining_rounds']} rounds left",
            ]
        )
        if shape.get("aspect"):
            conditions.append(title(shape["aspect"]))
    resources = []
    if cls in POOLS:
        pool, rest, n = POOLS[cls]
        cap = a.level if n == "level" else n or a.proficiency_bonus
        if cls == "auctor_bardus" and a.level >= 5:
            rest = "short"
        resources.append(
            f"{title(pool)} {cap - state.get('spent', {}).get(pool, 0)}/{cap} · {rest} rest"
        )
    if cls == "miles" and a.level >= 2:
        cap = 1 + int(a.level >= 17)
        resources.append(f"Surge {cap - state.get('surges', 0)}/{cap}")
    if cls == "augeo" and a.level >= 2 or path == "fm" and a.level >= 7:
        from dm_engine.wild_shape import policy

        total = policy(d.factory)["uses"]
        resources.append(f"Wild Shape {total - row.get('shape_uses_spent', 0)}/{total}")
    if state.get("stun_cooldown"):
        resources.append(f"Stunning Strike in {state['stun_cooldown']} rounds")
    if state.get("companion"):
        species = state["companion"]["species"]
        resources.append(
            "Companion · "
            + (
                "Steel Defender"
                if species == "steel_defender"
                else label(world, "creature", species)
            )
        )
    for x in state.get("effects", {}).values():
        resources.append(f"{title(x['name'])} · {x['rounds']} rounds")
    for e in d.encounters.values():
        s = e["state"]
        if s["status"] != "active" or a.id not in e["party_ids"]:
            continue
        turn = f"{s['current_round']}:{a.id}"
        usage = e["turn_usage"].get(turn, {})
        count = usage.get("count", 0)
        main = (
            "unused"
            if not count
            else f"{count}/{a.attacks_per_turn} attacks used"
            if usage["mode"] == "weapon"
            else "spent"
        )
        bonus = (
            "spent" if e.get("bonus_usage", {}).get(turn, {}).get("count") else "unused"
        )
        current = s["combatants"][s["current_turn_index"]]["character_id"] == a.id
        resources.insert(
            0,
            f"Round {s['current_round']} · "
            + ("your turn" if current else "await initiative")
            + f" · action {main} · bonus {bonus}",
        )
        for key, spec in a.actions.items():
            if spec.get("uses_per_encounter"):
                cap = spec["uses_per_encounter"]
                remaining = cap - e["action_uses"].get(f"{a.id}:{key}", 0)
                resources.append(f"{spec['name']} {remaining}/{cap}")
    equipment = [inventory(world, dict(item_id=k)) for k in a.equipment]
    pack = [inventory(world, i) for i in a.inventory if i.get("quantity", 1) > 0]
    purse = [f"{n} {title(k)}" for k, n in a.wealth.get("coins", {}).items() if n]
    for category in ("gems", "trade_goods"):
        for parcel in a.wealth.get(category, []):
            purse.append(
                f"{title(category)} ×{parcel.get('quantity', 1)} · {parcel.get('value_cp', 0)} cp each"
            )
    slots = [
        f"Tier {tier} · {left}/{cap}"
        for tier, (left, cap) in sorted(a.spell_slots.items())
    ]
    spells = []
    for key in a.known_spells:
        entry = world.lookup("spell", key)
        tier = entry["level"]
        spells.append(
            label(world, "spell", key)
            + (" · cantrip" if not tier else f" · tier {tier}")
        )
    xp = initialize_xp(row)
    progress = [f"{xp['xp_total']:,} XP"]
    if xp["level"] > a.level:
        progress.append(f"Level {a.level + 1} ready")
        if (
            a.level + 1
            in d.factory.progression["leveling_rules"]["stat_increase_levels"]
        ):
            progress.append("2 ability points to assign")
    training = row.get("training", {})
    pending = [
        title(k)
        for k in decisions(d.factory, cls, path, a.level)
        if k not in training and (k != "second_style" or "style" in training)
    ]
    if pending:
        progress.append("Choose " + " / ".join(pending))
    for k, v in training.items():
        progress.append(f"{title(k)} · {title(v)}")
    return (
        identity,
        conditions,
        [
            (
                "Abilities",
                [f"{k[:3].upper()} {n} ({modifier(n):+})" for k, n in stats.items()]
                + [f"Proficiency +{a.proficiency_bonus}"],
            ),
            ("Uses", resources),
            ("Equipped", equipment or (["Set aside in beast form"] if shape else [])),
            ("Inventory", pack),
            ("Wealth", purse),
            ("Spell slots", slots),
            ("Known spells", (["Unavailable in beast form"] if shape else []) + spells),
            ("Advancement", progress),
        ],
    )


def render(a, identity, conditions, groups, format):
    hp = f"HP {a.hp_current}/{a.hp_max}"
    if a.temp_hp:
        hp += f" +{a.temp_hp} temporary"
    metrics = [hp, f"AC {a.ac}"]
    if groups:
        metrics.extend(
            [
                f"{a.speed} ft",
                f"Hit dice {a.hit_dice_current}/{a.hit_dice_max} d{a.hit_dice_size}",
            ]
        )
    lines = [" · ".join([a.name, *identity]), "   ·   ".join(metrics)]
    if conditions:
        lines.append(" · ".join(conditions))
    rows = [(k, " · ".join(values) or "None") for k, values in groups]
    if format == "text":
        return "\n".join(
            ["Character Status", *lines, *[k + " — " + v for k, v in rows]]
        )
    bar = min(100, max(0, round(a.hp_current * 100 / a.hp_max)))
    color = "#a0392b" if bar <= 30 else "#227362"
    details = "".join(
        f'<div style="padding:7px 0;border-top:1px solid #dad1b9"><b>{escape(k)}</b><br>{escape(v)}</div>'
        for k, v in rows
    )
    header = '<div style="color:#8b432b;font:700 11px system-ui;letter-spacing:.14em;text-transform:uppercase">Character Status</div>'
    return (
        '<section aria-label="Character status" style="box-sizing:border-box;width:100%;max-width:44rem;margin:12px auto 0;padding:13px 16px;background:#fff9e9;color:#282f29;border:1px solid #d8c9a7;border-left:4px solid #99602f;border-radius:9px;font:14px/1.5 system-ui;overflow-wrap:anywhere">'
        + header
        + f'<div style="font:700 19px/1.35 Georgia,serif;margin:4px 0">{escape(lines[0])}</div>'
        + f'<strong>{escape(lines[1])}</strong><div aria-hidden="true" style="background:#e6ddc5;height:6px;border-radius:6px;margin:7px 0;overflow:hidden"><div style="width:{bar}%;background:{color};height:100%"></div></div>'
        + (f"<div>{escape(lines[2])}</div>" if conditions else "")
        + (
            '<details><summary style="color:#205b50;cursor:pointer;padding:7px 0;font-weight:650">Abilities, gear, spells &amp; advancement</summary>'
            + details
            + "</details>"
            if details
            else ""
        )
        + "</section>"
    )


def status_card(manager, character_id, *, audience, format="html"):
    """Explicit audience is a presentation choice. Verify ownership at delivery."""
    if audience not in ("owner", "party") or format not in ("html", "text"):
        raise ValueError("Specify owner or party and html or text")
    if not isinstance(character_id, str) or not character_id.strip():
        raise ValueError("Explicit PC required")
    manager._refresh()
    d = EncounterDirector(
        deepcopy(manager.active_campaign), manager.dm_engine_dir / "data"
    )
    row = d._pc(character_id)
    a = d.actor(character_id)
    data = sections(d, a, row) if audience == "owner" else ([], [], [])
    return render(a, *data, format)
