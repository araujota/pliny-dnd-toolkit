"""World pressure feeds existing XP selectors. Only appraisal sees the party."""
from bisect import bisect_left
from dm_engine.rng import damage_terms

from dm_engine.actor_factory import modifier

NAMES = ("mundane", "dangerous", "formidable", "dreaded", "heroic", "mythic", "divine")
BUDGET = (180, 450, 1000, 2200, 4500, 8500, 16000)
LEADER = (2, 4, 6, 9, 13, 16, 20)
# Relative frequencies in ascending tier order. Unusual sites are possible.
WEIGHTS = {
    "house tavern cellar bath": (65, 25, 8, 2, 0, 0, 0),
    "hideout": (40, 45, 15, 0, 0, 0, 0),
    "warehouse quarry workshop caravan villa harbor": (25, 38, 22, 11, 3, 1, 0),
    "road mine cistern cave grove": (22, 31, 23, 13, 7, 3, 1),
    "redoubt fort tower palace archive": (4, 18, 34, 26, 12, 5, 1),
    "temple tomb": (4, 14, 24, 26, 18, 10, 4),
}
SITES = {site: weights for group, weights in WEIGHTS.items() for site in group.split()}
# Minimum automatic scene tier, never a licence to attack protected beings.
FLOORS = {
    "basiliscus": 3, "catoblepas": 4, "grypus": 3, "dragon_elephant_rival": 4,
    "euphrates_lamassu": 4, "han_cloud_dragon": 4, "lotus_rail_yaksha": 5,
    "manticore": 5, "gorgon_of_the_anatolia": 5, "sphinx_of_giza": 5,
    "chimera_of_lycia": 6, "serpent_of_tiamat": 6, "strait_maw": 6,
}


def validate_tier(tier):
    if type(tier) is not int or not 1 <= tier <= 7:
        raise ValueError("danger_tier must be an integer from 1 to 7")
    return tier


def roll(rng, site, override=None, inhabitants=()):
    if override is not None:
        return validate_tier(override)
    weights = list(SITES[site])
    # An attested local marvel adds weight, never guarantees its presence.
    for ident in sorted(set(inhabitants)):
        if ident in FLOORS:
            weights[FLOORS[ident]-1] += 10
    return rng.choices(range(1, 8), weights=weights)[0]


def individual_tier(creature_id, xp):
    return max(min(7, bisect_left(BUDGET, xp)+1), FLOORS.get(creature_id, 1))


def strength(actor):
    return actor.profile.get("xp", actor.profile.get("estimated_xp", 0))


def opening_damage(actor):
    """Largest average single-target turn on hits or failed saves, before defenses."""
    best = 0
    for action in actor.actions.values():
        if action.get("resolution") in ("healing", "temporary_hp") or not action.get("damage_dice"):
            continue
        n, sides, flat = damage_terms(action["damage_dice"])
        if action.get("damage_ability"):
            flat += modifier(getattr(actor.ability_scores, action["damage_ability"]))
        repeats = action.get("source") in {"weapon","creature"} and action["resolution"]=="single_attack_roll"
        hits = actor.attacks_per_turn if repeats else action.get("missiles", 1)
        best = max(best, (n*(sides+1)/2 + flat)*hits)
    return best


def appraisal(players, enemies, capacity):
    live = [a for a in enemies if a.hp_current > 0 and not a.profile.get("surrendered")]
    if not live:
        return None
    ready = [a for a in players if a.hp_current > 0 and not a.profile.get("captured_by")]
    power = sum(capacity([a], "standard") * a.hp_current / a.hp_max for a in ready)
    xp = sum(strength(a) for a in live)
    tier = max(min(7, bisect_left(BUDGET, xp)+1),
               *(FLOORS.get(a.profile.get("creature_id"), 1) for a in live))
    # Wounded foes retain attacks. Discount HP loss by at most half.
    pressure = sum(strength(a) * (.5 + .5*a.hp_current/a.hp_max) for a in live)
    ratio = pressure / max(1, power)
    if len(live) > 2 * len(ready):
        ratio *= 1.25
    band = bisect_left((.2, .65, 1.2, 2, 4), ratio)
    exposed = max(map(opening_damage, live)) >= min((a.hp_current for a in ready), default=0)
    return {"opening_knockout_possible": exposed, "opposition_tier": tier, "opposition": NAMES[tier-1],
            "risk": ("trivial", "favorable", "matched", "dangerous", "overwhelming", "catastrophic")[band],
            "warn_before_commitment": band >= 3 or exposed}


def apex(rng, regional, difficulty, allowed=None):
    """A rare solo manifestation may exceed the normal group budget at tier VII."""
    options = []
    for row in regional:
        cid = row["creature_id"]
        profile = row["definition"]["encounter_profile"]
        if allowed is not None and cid not in allowed:
            continue
        if profile["default_hostile_candidate"] and profile.get("combat_traits", {}).get("part"):
            options.append((cid, profile))
    if not options or rng.randrange(4):
        return None
    cid, profile = rng.choice(options)
    rank = {"easy":"lesser", "standard":"typical", "hard":"greater", "boss":"greater"}[difficulty]
    return cid, rank, profile["variants"][rank]["xp"]
