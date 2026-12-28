"""Authored combat traits. The encounter owns transient counters and field changes."""

INSTINCTS = {"ambush", "pack", "pursuit", "charge", "siege", "retort",
             "execution", "frenzy", "isolate", "vigil", "flank", "pin", "harry"}
RIDERS = {"pull", "push", "scatter", "rush", "withdraw", "drench", "burn",
          "bleed", "chill", "shock", "leech", "shell", "snare", "veil",
          "stagger", "panic", "silence", "poison", "grip", "sunder", "vortex"}


def traits(a):
    return a.profile.get("combat_traits", {})


def broken(e, a):
    return e.get("broken_parts", {}).get(a.id)


def enabled(e, actor, feature):
    return not broken(e, actor) or feature in traits(actor).get("survives", ())


def attacks(e, a):
    rules = traits(a)
    if not rules:
        return a.attacks_per_turn
    base = a.attacks_per_turn if enabled(e, a, "attacks") else 1
    return base + int(rules.get("phase") == "flurry" and enabled(e, a, "phase")
                      and a.hp_current*2 <= a.hp_max)


def offensive_bonus(e, state, actor, target, feet, rolls):
    rule = traits(actor).get("instinct")
    if not rule:
        return 0
    field = e.get("battlefield", {})
    key = f"{state.current_round}:{actor.id}"
    moved = field.get("movement", {}).get(key, 0)
    live = [c for c in state.combatants if not c.is_defeated]
    own = next(c.side for c in live if c.character_id == actor.id)
    allies = [c for c in live if c.side == own and c.character_id != actor.id]
    triggered = {
        "ambush": state.current_round == 1,
        "pack": bool(allies),
        "pursuit": target.hp_current < target.hp_max and feet <= 5,
        "charge": moved >= 10,
        "siege": feet >= 15 and not moved,
        "retort": actor.hp_current < actor.hp_max and not moved,
        "execution": target.hp_current*2 <= target.hp_max,
        "frenzy": actor.hp_current*2 <= actor.hp_max,
        "isolate": sum(c.side != own for c in live) == 1,
        "vigil": not moved and actor.hp_current == actor.hp_max,
        "flank": any(abs(field["positions"][a.character_id]-field["positions"][target.id]) <= 5
                     for a in allies) if field else False,
        "pin": bool({"restrained","prone","grappled"} & target.conditions.keys()),
        "harry": bool(moved),
    }
    if triggered[rule]:
        rolls["instinct"] = rule
        return actor.proficiency_bonus
    return 0


def resist(e, target, failed, info):
    if failed and enabled(e, target, "resolves") and traits(target).get("resolves"):
        used = e.setdefault("legendary_saves", {})
        n = used.get(target.id, 0)
        if n < traits(target)["resolves"]:
            used[target.id] = n + 1
            info["legendary_save"] = {"remaining": traits(target)["resolves"]-n-1}
            return False
    return failed


def intercept(e, target, raw, info):
    """A vulnerable structure can absorb damage until destroyed or bypassed."""
    rules = traits(target)
    if not raw or not rules:
        return raw
    if rules.get("phase") == "carapace" and enabled(e,target,"phase") and target.hp_current*2 <= target.hp_max:
        info["carapace"] = min(raw, target.proficiency_bonus)
        raw -= info["carapace"]
    if rules.get("part") and raw and not broken(e,target):
        hp = e.setdefault("part_hp", {})
        remaining = hp.get(target.id, target.hp_max//5)
        share = min(remaining, raw//2)
        hp[target.id] = remaining-share
        info["part"] = dict(name=rules["part"], absorbed=share, remaining=hp[target.id])
        if not hp[target.id]:
            e.setdefault("broken_parts", {})[target.id] = rules["part"]
        raw -= share
    return raw


def shift(e, actor, target, style, info):
    field = e.get("battlefield")
    if not field:
        info["movement"] = "requires deployed positions"
        return
    positions = field["positions"]
    mover, anchor = (actor, target) if style in {"rush","withdraw"} else (target, actor)
    start, other = positions[mover.id], positions[anchor.id]
    delta = 1 if start >= other else -1
    step = min(15, abs(start-other)) * -1 if style in {"pull","rush","vortex"} else 10
    positions[mover.id] = end = max(0, min(120, start + delta*step))
    info["movement"] = dict(actor=mover.id, start=start, end=end)


def afflict(target, condition, state, source, rounds=1):
    prior = target.conditions.get(condition)
    expiry = state.current_round + rounds + 1
    if condition in target.immunities or prior and (
            prior.get("encounter_id") != state.id or prior.get("expiry_round", expiry) >= expiry):
        return False
    target.conditions[condition] = dict(encounter_id=state.id, expiry_round=expiry, source=source)
    return True


def apply(e, state, actor, target, spec, info, dealt):
    rules = traits(actor)
    if (not rules and not spec.get("prize_impact")) or not target.hp_current:
        return
    rider = spec.get("prize_impact") or spec.get("impact")
    if spec.get("resolution") and enabled(e, actor, "phase") and actor.hp_current*2 <= actor.hp_max:
        phase = rules.get("phase")
        if phase in RIDERS:
            rider = phase
            info["phase"] = phase
    if not rider:
        return
    info["impact"] = rider
    power = actor.proficiency_bonus
    if rider in {"push","pull","scatter","rush","withdraw","vortex"}:
        shift(e, actor, target, rider, info)
    if rider in {"scatter", "snare", "vortex"} and e.get("battlefield"):
        field = e["battlefield"]
        pos = field["positions"][target.id]
        cells = set(range(max(0,pos-5), min(120,pos+5)+1, 5))
        field["difficult"] = sorted(set(field["difficult"]) | cells)
        info["difficult"] = sorted(cells)
    ongoing = {"drench":"cold","burn":"fire","bleed":"slashing","shock":"lightning",
               "vortex":"bludgeoning","chill":"cold"}
    if rider in ongoing:
        key = f"impact:{actor.id}:{target.id}:{rider}"
        e.setdefault("ongoing", {})[key] = dict(target=target.id, caster=None,
            amount=power, remaining=2 if rider in {"burn","bleed","vortex"} else 1,
            damage_type=ongoing[rider], boundary="target_turn_end", kind="impact", owner=actor.id)
        info["ongoing_key"] = key
    conditions = {"grip":"restrained","veil":"blinded","stagger":"prone",
                  "panic":"frightened","poison":"poisoned","snare":"restrained",
                  "chill":"prone","silence":"silenced","drench":"prone"}
    if rider in conditions and afflict(target, conditions[rider], state, actor.id):
        info["imposed"] = conditions[rider]
    if rider == "leech":
        info["drained"] = min(power, max(0,dealt), actor.hp_max-actor.hp_current)
        actor.hp_current += info["drained"]
    if rider == "shell":
        actor.temp_hp = max(actor.temp_hp, power*2)
        info["guard"] = actor.temp_hp
    if rider == "sunder":
        info["shattered"] = min(target.temp_hp, power*2)
        target.temp_hp -= info["shattered"]
        if not target.temp_hp:
            target.profile.pop("temp_hp_effect", None)
        if afflict(target, "prone", state, actor.id):
            info["imposed"] = "prone"


def interrupt(d, e, state, actor, option, kind, index):
    """Resolve typed options in the same timing window as legacy text options."""
    code = traits(actor).get("interrupts", {}).get(kind, [])
    if index >= len(code):
        return None
    style = code[index]
    info = {"effect": style}
    if style == "ward":
        actor.temp_hp = max(actor.temp_hp, actor.proficiency_bonus*3)
        info["temp_hp"] = actor.temp_hp
        d._save_actor(actor)
        return info
    live = [c.character_id for c in state.combatants if not c.is_defeated and c.side=="pc"]
    if kind == "legendary":
        previous = option["window"]["after"]
        if previous not in live:
            raise ValueError("Interrupt needs a living departing opponent")
        live = [previous]
    for uid in live:
        victim = d.actor(uid)
        apply(e, state, actor, victim, {"impact":style}, info.setdefault("targets",{}).setdefault(uid,{}), 0)
        d._save_actor(victim)
    d._save_actor(actor)
    return info
