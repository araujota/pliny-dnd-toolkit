"""Optional monster interrupts. Text effects require explicit DM adjudication."""
from copy import deepcopy
import re


def initialize(profile, miles):
    rules = deepcopy(profile)
    rules["recharge_abilities"] = {k.replace(" ", "_"): v for k, v in profile["recharge_abilities"].items()}
    return dict(rules=rules, points=3, spent=[], rolls={}, in_lair=miles == 0,
                regional_effect=profile["regional_effects"] if miles is not None and miles <= 6 else "",
                lair_round=0)


def boundary(state, rng, previous=None, old_round=None):
    """Offer interrupts before the incoming actor acts, including a count-20 tie."""
    current = state.current_combatant
    below = current.initiative + current.dex_modifier < 20
    for owner, p in state.profiles.items():
        p["legendary_window"] = p["lair_window"] = None
        if any(c.is_defeated and c.character_id == owner for c in state.combatants):
            continue
        if previous and owner != previous and p["rules"]["legendary_actions"]:
            p["legendary_window"] = dict(after=previous, available=p["points"])
        # When everyone rolled at least 20, count 20 falls just before wrap.
        due = state.current_round if below else old_round if old_round != state.current_round else None
        if due and p["in_lair"] and p["rules"]["lair_actions"] and due > p["lair_round"]:
            p["lair_window"] = p["lair_round"] = due
        if owner == current.character_id:
            p["points"] = 3
            for name in list(p["spent"]):
                if p["rules"]["recharge_abilities"][name] == "5-6":
                    roll = rng.get_stream(f"recharge:{state.id}:{owner}:{state.current_round}:{name}").randint(1, 6)
                    from dm_engine.dice_locks import mark
                    mark(owner,total=roll,modifiers={},dc=5,outcome="success" if roll>=5 else "failure",purpose="recharge")
                    p["rolls"][name] = dict(round=state.current_round, roll=roll)
                    if roll >= 5:
                        p["spent"].remove(name)


def close_windows(state):
    for p in state.profiles.values():
        p["legendary_window"] = p["lair_window"] = None


def expend(p, name):
    if p and name in p["rules"]["recharge_abilities"]:
        if name in p["spent"]:
            raise ValueError("Ability has not recharged")
        p["spent"].append(name)


def select(state, owner, kind, index):
    p = state.profiles.get(owner)
    if not p or kind not in ("legendary", "lair", "recharge") or type(index) is not int or index < 0:
        raise ValueError("Invalid profile option")
    if kind == "recharge":
        options = sorted(p["rules"]["recharge_abilities"])
        if owner != state.current_combatant.character_id or index >= len(options):
            raise ValueError("Unavailable recharge ability")
        name = options[index]
        expend(p, name)
        close_windows(state)
        return dict(ability=name, recharge=p["rules"]["recharge_abilities"][name])
    window = p[kind + "_window"]
    options = p["rules"][kind + "_actions"]
    if not window or index >= len(options):
        raise ValueError("Option outside available window")
    effect = options[index]
    cost = 0
    if kind == "legendary":
        match = re.match(r"Costs (\d+) action", effect, re.I)
        cost = int(match[1]) if match else 1
        if cost > window["available"]:
            raise ValueError("Insufficient legendary points")
        if owner != state.current_combatant.character_id:
            p["points"] -= cost
    else:
        for other in state.profiles.values():
            other["legendary_window"] = None
    p[kind + "_window"] = None
    return dict(effect=effect, cost=cost, window=window)
