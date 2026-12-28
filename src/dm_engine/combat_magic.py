"""Combat rites use the director's action, reaction and concentration ledgers."""

from dataclasses import asdict, replace

from dm_engine.actor_effects import change_slot, damage
from dm_engine.actor_factory import modifier
from dm_engine.battlefield import defenses
from dm_engine.class_systems import adjust
from dm_engine.ongoing import check
from dm_engine.treasure_magic import defend
from dm_engine.rules import Outcome, resolve_saving_throw


def reaction(e, state, target, incoming, resolution, choice, attack, rolls):
    """A declared defense only spends resources on an incoming hit."""
    from dm_engine.encounter_director import STOP_CONDITIONS

    missiles = incoming == "ictus_invisibilia"
    active = e.get("aegis", {}).get(target.id) == state.current_round
    if choice is not None:
        rule = target.actions.get(choice) if isinstance(choice, str) else None
        field = e.get("battlefield") or {}
        ledger = field["reactions"] if field else e.setdefault("regional_reactions", {})
        if (
            not rule
            or rule["resolution"] != "reaction"
            or resolution != "single_attack_roll"
            and not (missiles and rule.get("ac_bonus"))
            or target.id in field.get("surprised", [])
            or STOP_CONDITIONS.intersection(target.conditions)
            or ledger.get(target.id) == state.current_round
            or target.spell_slots.get(rule["slot_level"], (0,))[0] <= 0
        ):
            raise ValueError("Unavailable defensive reaction")
        if missiles or attack.outcome in (Outcome.HIT, Outcome.CRITICAL_SUCCESS):
            change_slot(target, rule["slot_level"], -1)
            ledger[target.id] = state.current_round
            rolls["reaction"] = choice
            if rule.get("ac_bonus"):
                active = True
                e.setdefault("aegis", {})[target.id] = state.current_round
            else:
                rolls["reduction"] = rule["reduction"]
    if active and (attack or missiles):
        rolls["aegis"] = True
        if attack:
            dc = attack.dc + 5
            if attack.outcome == Outcome.HIT and attack.total < dc:
                attack = replace(
                    attack, outcome=Outcome.MISS, narrative_hooks=("aegis",)
                )
            attack = replace(attack, dc=dc)
    return attack


def cleanse(e, target, spec, rolls):
    removed = []
    for condition in spec["cleanse"]:
        if target.conditions.pop(condition, None) is not None:
            removed.append(condition)
    if e.get("ongoing", {}).pop("venom:" + target.id, None):
        removed.append("venom")
    rolls["cleared"] = removed


def summon(d, e, caster, target, sid, spec, rolls):
    from dm_engine.regional_magic import release

    release(d.gs, caster.id)
    effects = e.setdefault("ongoing", {})
    for key, effect in list(effects.items()):
        if effect["caster"] == caster.id:
            del effects[key]
    if target.hp_current:
        effect = dict(
            caster=caster.id,
            target=target.id,
            remaining=3,
            amount=spec["spirit_damage"],
            damage_type=spec["damage_type"],
            boundary="target_turn_end",
            kind="manifestation",
            spell=sid,
        )
        effects["manifestation:" + caster.id] = effect
        rolls["summon"] = effect.copy()


def additional_targets(
    d, e, state, participants, actor, primary, primary_feet, spec, targets
):
    """Validate all targets before any cost or health mutation."""
    if not isinstance(targets, dict) or len(targets) >= spec.get("target_count", 1):
        raise ValueError("Too many targets for action")
    result = []
    for uid, feet in targets.items():
        if (
            uid == primary
            or uid not in participants
            or participants[uid].is_defeated
            or participants[uid].side == participants[actor.id].side
            or type(feet) is not int
            or not 0 <= feet <= spec["range_ft"]
        ):
            raise ValueError("Invalid additional target or distance")
        if "radius_ft" in spec:
            field = e.get("battlefield")
            separation = (
                abs(field["positions"][primary] - field["positions"][uid])
                if field
                else abs(primary_feet - feet)
            )
            if separation > spec["radius_ft"]:
                raise ValueError("Outside the spell radius")
        if (spec.get("source") == "treasure" or spec.get("cone")) and e.get("battlefield"):
            positions = e["battlefield"]["positions"]
            if (positions[primary] - positions[actor.id]) * (
                positions[uid] - positions[actor.id]
            ) < 0:
                raise ValueError("Breath must travel in one direction")
        victim = d.actor(uid)
        if victim.hp_current <= 0:
            raise ValueError("Defeated additional target")
        d._condition_cleanup(victim, state.current_round, state.id)
        cover, dodge, _ = defenses(e, actor.id, uid, feet, False)
        result.append((victim, feet, cover, dodge))
    return result


def volley(
    d,
    e,
    engine,
    state,
    actor,
    spec,
    action_id,
    action_key,
    targets,
    dc,
    rng,
    stream,
    world_damage,
):
    results = {}
    ability = spec["save_ability"]
    for victim, feet, cover, dodge in targets:
        uid = victim.id
        prefix = stream + ":volley:" + uid
        info = results[uid] = dict(
            hp_before=victim.hp_current, temp_before=victim.temp_hp
        )
        bonus = adjust(
            d.gs, e["key"], uid, actor.id, action_id, spec, "save", info, feet
        )
        if (
            ability == "constitution"
            and victim.profile.get("training", {}).get("specialty") == "endurance"
        ):
            bonus += 2
        advantage = defend(actor, victim, spec) or (ability == "dexterity" and dodge)
        if ability == "dexterity":
            bonus += cover
        dice = (rng.roll_d20(prefix + ":save"),)
        if advantage:
            dice += (rng.roll_d20(prefix + ":dodge"),)
        save = resolve_saving_throw(
            dice,
            bonus + modifier(getattr(victim.ability_scores, ability)),
            dc,
            advantage=advantage,
        )
        from dm_engine.dice_locks import resolution
        resolution(uid,save,count=len(dice),advantage=advantage)
        info["save"] = asdict(save)
        die = d._roll_dice(rng, prefix + ":damage", spec["damage_dice"])
        info["damage"] = asdict(die)
        raw = world_damage(die.total)
        from dm_engine import creature_combat
        failed = creature_combat.resist(e,victim,save.outcome == Outcome.FAILURE,info)
        if not failed:
            raw = raw//2 if spec.get("half_on_save",True) else 0
        else:
            raw += creature_combat.offensive_bonus(e,state,actor,victim,feet,info)
        raw = adjust(
            d.gs,
            e["key"],
            uid,
            actor.id,
            action_id,
            spec,
            "defend",
            info,
            feet,
            spec["damage_type"],
            raw,
        )
        raw = creature_combat.intercept(e,victim,raw,info)
        info["applied"] = damage(victim, raw, spec["damage_type"])
        if failed and victim.hp_current and spec.get("source")=="creature":
            if info["applied"]:
                creature_combat.apply(e,state,actor,victim,spec,info,min(info["hp_before"],info["applied"]))
            if spec.get("condition_on_failure"):
                creature_combat.afflict(victim,spec["condition_on_failure"],state,action_id,spec.get("condition_rounds",1))
        info["concentration"] = check(
            d, e, victim, info["applied"], prefix + action_key
        )
        info["reborn"] = d.resolve_defeat(victim, engine, state)
        info.update(hp_after=victim.hp_current, temp_after=victim.temp_hp)
        d._save_actor(victim)
    return results


def rider(gs, key, actor, target, spec, rolls):
    """Share one non-stacking technique slot and the normal round clock."""
    kind = spec["rider"]
    pending = (
        gs.setdefault("techniques", {})
        .setdefault(target.id, {})
        .setdefault("effects", {})
    )
    amount = 3 if kind == "guard" else 2
    if (
        kind in pending
        and pending[kind]["value"] >= amount
        and pending[kind]["encounter"] in (None, key)
    ):
        rolls["retained"] = kind
        return
    pending[kind] = dict(
        source=actor.id,
        combat_rite=True,
        name=spec["name"],
        value=amount,
        rounds=2,
        skills=[],
        target=target.id,
        choice=None,
        rule=None,
        level=spec["slot_level"],
        encounter=key,
    )
    rolls["rider"] = dict(kind=kind, value=amount, rounds=2)


def expire_rites(gs, encounter):
    """Remove only this encounter's unspent spell bonuses on exit."""
    encounter.pop("aegis", None)
    for entry in gs.get("techniques", {}).values():
        effects = entry.get("effects", {})
        for kind, effect in list(effects.items()):
            if effect.get("combat_rite") and effect["encounter"] == encounter["key"]:
                del effects[kind]
