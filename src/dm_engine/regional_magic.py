"""Regional scene rules. Inputs describe the DM's public scene, never a save search."""

from copy import deepcopy

from dm_engine.actor_effects import change_slot, damage
from dm_engine.campaign_checks import participant, roll_check
from dm_engine.campaign_repository import same_json
from dm_engine.player_spells import options
from dm_engine.rng import RNGService


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    require(
        isinstance(value, str) and value.strip() and len(value) <= 240,
        "Short public label required",
    )
    return value


def group(scene, name, maximum, minimum=1):
    values = scene.get(name)
    require(
        isinstance(values, list) and minimum <= len(values) <= maximum,
        f"Check {name} count",
    )
    require(len(set(map(label, values))) == len(values), f"Duplicate {name}")
    return values


def elapse(gs, rounds, resting=()):
    for key, wound in list(gs.get("weapon_wounds", {}).items()):
        wound["rounds"] -= rounds
        if wound["rounds"] <= 0:
            del gs["weapon_wounds"][key]
    for key, entry in list(gs.get("regional_effects", {}).items()):
        if rounds:
            entry.pop("borrowed_senses", None)
            if entry["spell"] == "counterpress" and (
                rounds > 1 or not entry.pop("braced", False)
            ):
                entry["rounds"] = 0
        entry["rounds"] -= rounds
        if entry["rounds"] <= 0 or (
            entry["concentration"] and entry["caster"] in resting
        ):
            del gs["regional_effects"][key]


def release(gs, caster):
    effects = gs.get("regional_effects", {})
    for key, effect in list(effects.items()):
        if effect["caster"] == caster and effect["concentration"]:
            del effects[key]


def status(d, caster_id):
    actor = d.actor(caster_id)
    valid = options(d.factory, actor.class_id, actor.subclass_id, actor.level)[
        "eligible"
    ]
    choices = {}
    for sid in actor.known_spells:
        if sid not in valid:
            continue
        spell = d.factory.world.lookup("spell", sid)
        if "regional" in spell:
            tier = spell["level"]
            choices[sid] = dict(
                spell["regional"],
                level=tier,
                available_tiers=[n for n,(left,_) in actor.spell_slots.items() if tier and n>=tier and left],
                effect=spell["effect"],
                casting_time=spell["casting_time"],
                slots=actor.spell_slots.get(tier, (None,))[0],
            )
    return dict(
        spells=choices,
        active={
            k: deepcopy(v)
            for k, v in d.gs.get("regional_effects", {}).items()
            if v["caster"] == caster_id
        },
    )


def economy(d, actor, encounter_key, spell):
    active = [k for k, e in d.encounters.items() if e["state"]["status"] == "active"]
    require(
        active == ([] if encounter_key is None else [encounter_key]),
        "Supply current encounter",
    )
    if not active:
        return None, None, None
    e = d.encounters[encounter_key]
    engine = d._engine(e)
    state = engine.load_encounter(e["state"]["id"])
    require(
        any(c.character_id == actor.id and not c.is_defeated for c in state.combatants),
        "Absent caster",
    )
    field = e.get("battlefield") or {}
    require(actor.id not in field.get("surprised", []), "Surprised caster")
    if spell["casting_time"] == "1 reaction":
        reactions = (
            field["reactions"] if field else e.setdefault("regional_reactions", {})
        )
        require(reactions.get(actor.id) != state.current_round, "Reaction spent")
        reactions[actor.id] = state.current_round
    else:
        key = f"{state.current_round}:{actor.id}"
        require(
            spell["casting_time"] == "1 action"
            and state.current_combatant.character_id == actor.id
            and not e["turn_usage"].get(key, {}).get("count"),
            "Free action required",
        )
        e["turn_usage"][key] = dict(count=1, mode="single")
    return e, engine, state


def prepare(sid, scene, result):
    """Validate signature-specific constraints and project only the requested observation."""
    if sid == "witness_of_clay":
        require(scene.get("sealed_by") == result["caster"], "Own seal required")
        result["changed"] = label(scene.get("original_seal")) != label(
            scene.get("current_seal")
        )
    elif sid == "consultation_at_avernus":
        require(scene.get("reviewed_threshold") is True, "Reviewed threshold required")
        label(scene.get("question"))
        result["memory"] = (
            label(scene.get("public_memory")) if scene.get("willing") is True else None
        )
    elif sid == "hall_of_three_invocations":
        supports = group(scene, "supports", 3, 3)
        result.update(
            supports=supports, tablets=dict.fromkeys(supports, 15), absorption=30
        )
        require(
            type(scene.get("width")) is int and 0 < scene["width"] <= 60,
            "Hall exceeds span",
        )
    elif sid == "lake_of_answering_fins":
        require(scene.get("connected") is True, "Fish must share water")
        result["fish"] = group(scene, "willing_fish", 12)
    elif sid == "chain_of_the_western_queen":
        message = label(scene.get("message"))
        require(len(message.split()) <= 25, "Message exceeds 25 words")
        bearers = group(scene, "willing_token_holders", 32)
        result.update(
            bearers=bearers, message=message, received=[bearers[0]], forwarded=[]
        )
    elif sid == "divided_current":
        swimmers = group(scene, "willing_swimmers", 2)
        result["banks"] = dict(
            zip(swimmers, group(scene, "banks", len(swimmers), len(swimmers)))
        )
    elif sid == "counterpress":
        result["braced"] = True
        require(
            scene.get("collapsing") is True
            and type(scene.get("span")) is int
            and 0 < scene["span"] <= 15,
            "Requires visible collapsing span of up to 15 feet",
        )
    elif sid == "throat_of_the_strait":
        require(scene.get("connected") is True, "Connected surface required")
        result.update(radius=40, calm_lane=label(scene.get("lane")), lane_width=10)
    elif sid == "heart_on_the_scale":
        group(scene, "voluntary_statements", 2, 2)
        result["observation"] = label(scene.get("public_observation"))
    elif result["family"] == "read":
        result["observation"] = label(scene.get("public_observation"))
    elif result["family"] == "signal" and "message" in scene:
        result["message"] = label(scene["message"])


def cast(d, event_key, caster_id, spell_id, scene, encounter_key=None):
    label(event_key)
    require(isinstance(scene, dict), "Describe the scene")
    request = dict(
        caster=caster_id, spell=spell_id, scene=scene, encounter=encounter_key
    )
    receipts = d.gs.setdefault("regional_casts", {})
    if event_key in receipts:
        require(same_json(receipts[event_key]["request"], request), "Cast key conflict")
        return dict(deepcopy(receipts[event_key]["result"]), already_applied=True)
    actor = participant(d, caster_id)
    require(
        actor.character_type == "pc" and not actor.profile.get("wild_shape"),
        "Available player caster required",
    )
    spec = status(d, caster_id)["spells"].get(spell_id)
    require(spec is not None, "Unknown or ineligible spell")
    feet = scene.get("distance_ft")
    require(
        type(feet) is int
        and 0 <= feet <= spec["range_ft"]
        and scene.get("visible") is True
        and scene.get("kind") == spec["target"],
        "Wrong target, blocked sight or out of range",
    )
    target = label(scene.get("id"))
    require(spec["target"] != "caster" or target == caster_id, "Self only")
    if spec["target"] in {"patient", "caster"} or spell_id == "rust_of_the_same_spear":
        participant(d, target)
        if encounter_key:
            from dm_engine.battlefield import defenses

            encounter = d.encounters[encounter_key]
            require(
                any(
                    c["character_id"] == target and not c["is_defeated"]
                    for c in encounter["state"]["combatants"]
                ),
                "Absent target",
            )
            defenses(encounter, caster_id, target, feet, False)
    if spell_id == "rust_of_the_same_spear":
        patient = actor if target == caster_id else participant(d, target)
        wound = d.gs.get("weapon_wounds", {}).get(label(scene.get("strike")))
        require(
            wound
            and wound["target"] == target
            and wound["weapon"] == scene.get("weapon")
            and wound["remaining"] > 0
            and scene.get("willing") is True
            and patient.hp_current < patient.hp_max
            and not patient.profile.get("wild_shape"),
            "Unverified or spent wound",
        )
    if spec["material"]:
        require(scene.get("material") == spec["material"], "Require specified material")
    result = dict(
        cast_id=event_key,
        caster=caster_id,
        spell=spell_id,
        target=target,
        family=spec["family"],
        rule=spec["effect"],
        operation=spec["operation"],
        magnitude=spec["magnitude"],
        counter=spec["counter"],
        rounds=spec.get("rounds", spec["minutes"] * 10),
        concentration=spec["concentration"],
        already_applied=False,
    )
    if spell_id == "indignant_earth":
        require(
            encounter_key
            and type(scene.get("direction")) is int
            and scene["direction"] in (-1, 1),
            "Require a combat line and direction",
        )
        result["direction"] = scene["direction"]
    if not (scene.get("interrupted") is True and "minute" in spec["casting_time"]):
        prepare(spell_id, scene, result)
    if spell_id == "reverse_the_plaque" or spell_id == "round_of_the_unnamed":
        result["exchange"] = group(scene, "willing_partners", 2, 2)
    if spec["operation"] == "relay" and spell_id == "table_of_neighbours":
        require(len(label(scene.get("message")).split()) <= 25, "Use up to 25 words")
    tier = scene.get("slot_tier",spec["level"])
    require(type(tier) is int and (tier==spec["level"] or
            (spec["level"]>0 and tier>spec["level"] and tier in spec["available_tiers"])),
            "Choose an available tier at or above the formula's native tier")
    e, engine, state = economy(d, actor, encounter_key, spec)
    if spec["casting_time"].endswith("minute") or spec["casting_time"].endswith(
        "minutes"
    ):
        minutes = int(spec["casting_time"].split()[0])
        if scene.get("interrupted") is True:
            result.update(interrupted=True, rounds=0)
            receipts[event_key] = dict(
                request=deepcopy(request), result=deepcopy(result)
            )
            return result
        from dm_engine.routes import advance
        from dm_engine.wild_shape import tick

        tick(d.campaign, minutes * 10)
        hours, d.gs["ritual_minutes"] = divmod(
            d.gs.get("ritual_minutes", 0) + minutes, 60
        )
        result["elapsed_minutes"] = minutes
        result["deadlines"] = advance(d.gs, hours) if hours else []
    if tier:
        change_slot(actor, tier, -1)
        result["slot_tier"] = tier
        result["slots_left"] = actor.spell_slots[tier][0]
    if spell_id in ("rust_of_the_same_spear", "consultation_at_avernus"):
        token = label(scene.get("component_id"))
        used = d.gs.setdefault("spent_regional_components", [])
        require(token not in used, "Component spent")
        used.append(token)
        result["spent"] = token
    ability = d.factory.build_config(actor.class_id, actor.subclass_id)[
        "spellcasting_ability"
    ]
    mod = (getattr(actor.ability_scores, ability) - 10) // 2
    result["dc"] = 8 + actor.proficiency_bonus + mod
    rng = RNGService(d.seed)
    d._save_actor(actor)
    if spell_id == "indignant_earth":
        require(
            any(
                c.character_id == target and not c.is_defeated for c in state.combatants
            ),
            "Live line origin required",
        )
        if e.get("battlefield"):
            from dm_engine.battlefield import defenses

            defenses(e, actor.id, target, feet, False)
            result["origin"] = e["battlefield"]["positions"][target]
    effects = d.gs.setdefault("regional_effects", {})
    if spec["concentration"]:
        release(d.gs, caster_id)
        if e:
            for k, old in list(e.get("ongoing", {}).items()):
                if old["caster"] == caster_id:
                    del e["ongoing"][k]
    if spell_id == "hall_of_three_invocations":
        for key, old in list(effects.items()):
            if old["caster"] == caster_id and old["spell"] == spell_id:
                del effects[key]
    if spell_id == "rust_of_the_same_spear":
        amount = min(
            max(0, rng.roll("rust:" + event_key, "5d8").total + mod),
            patient.hp_max - patient.hp_current,
            wound["remaining"],
        )
        patient.hp_current += amount
        # Attribute this healing to the matched strike only.
        result["healed"] = amount
        d._save_actor(patient, account_healing=False)
        wound["remaining"] = 0
    if spell_id in (
        "bolt_from_below",
        "pepper_veil",
        "numbing_contact",
        "appeal_of_the_fugitive",
    ):
        require(state is not None, "Active encounter required")
        resolve_area(d, e, engine, state, result, scene, rng)
    if spell_id == "white_cloth_catch":
        result["caught"] = points(scene) <= spec["magnitude"]
    if spell_id == "towpath_lever":
        result["feet"] = (
            0 if scene.get("blocked") else min(points(scene), spec["magnitude"])
        )
    if spell_id == "brick_of_the_moon_house":
        require(
            scene.get("matching_fragments") is True, "Matching wall fragments required"
        )
        result["restored_ft"] = min(points(scene), spec["magnitude"])
    if spell_id == "heard_at_cirta":
        result["vow"] = label(scene.get("public_vow"))
    if result["rounds"] and spell_id not in (
        "pepper_veil",
        "numbing_contact",
        "appeal_of_the_fugitive",
    ):
        effects[event_key] = deepcopy(result)
    if spell_id in ("ascent_of_the_sick", "water_of_the_hot_spring"):
        patient = participant(d, target)
        condition = "prone" if spell_id == "ascent_of_the_sick" else "chilled"
        result["removed"] = (
            condition if patient.conditions.pop(condition, None) is not None else None
        )
        d._save_actor(patient)
    if state:
        d.settle(e, state, result)
    receipts[event_key] = dict(request=deepcopy(request), result=deepcopy(result))
    return result


def resolve_area(d, e, engine, state, result, scene, rng):
    from dm_engine.battlefield import defenses, distance
    from dm_engine.ongoing import check

    sid = result["spell"]
    ability, condition = {
        "indignant_earth": ("dexterity", None),
        "bolt_from_below": ("dexterity", None),
        "pepper_veil": ("constitution", "blinded"),
        "numbing_contact": ("constitution", "stunned"),
        "appeal_of_the_fugitive": ("wisdom", "charmed"),
    }[sid]
    live = {c.character_id for c in state.combatants if not c.is_defeated}
    field = e.get("battlefield")
    centre = result["target"]
    require(sid == "indignant_earth" or centre in live, "Target must be present")
    radius = {"bolt_from_below": 10, "pepper_veil": 5}.get(sid, 0)
    if sid == "indignant_earth":
        if field:
            positions = field["positions"]
            ids = sorted(
                i
                for i in live
                if 0 <= (positions[i] - result["origin"]) * result["direction"] <= 30
            )
        else:
            ids = group(scene, "exposed", len(live), 0)
            require(set(ids) <= live, "Unknown participant")
    elif field:
        defenses(e, result["caster"], centre, scene["distance_ft"], False)
        ids = (
            sorted(i for i in live if distance(field, centre, i) <= radius)
            if radius
            else [centre]
        )
    else:
        ids = group(scene, "exposed", len(live)) if radius else [centre]
        require(centre in ids and set(ids) <= live, "Include all exposed participants")
    result["saves"] = {}
    for uid in ids:
        target = d.actor(uid)
        if sid == "appeal_of_the_fugitive":
            require(
                target.profile.get("creature_type") == "beast",
                "Listening beast required",
            )
        key = "regional:" + result["cast_id"] + ":" + uid
        save = roll_check(
            d, rng, key, target, ability, None, True, False, False, result["dc"]
        )
        result["saves"][uid] = save
        if condition:
            if (
                not save["success"]
                and condition not in target.immunities
                and condition not in target.conditions
            ):
                target.conditions[condition] = dict(
                    encounter_id=state.id,
                    expiry_round=state.current_round + 1,
                    source=result["cast_id"],
                )
        else:
            dice, kind = (
                ("8d6", "bludgeoning")
                if sid == "indignant_earth"
                else ("6d6", "lightning")
            )
            amount = rng.roll(key + ":damage", dice).total
            save["damage"] = damage(
                target, amount // 2 if save["success"] else amount, kind
            )
            check(d, e, target, save["damage"], key)
            d.resolve_defeat(target, engine, state)
        d._save_actor(target)


def use(d, event_key, cast_id, action, scene):
    label(event_key)
    require(isinstance(scene, dict), "Scene required")
    request = dict(cast=cast_id, action=action, scene=scene)
    history = d.gs.setdefault("regional_triggers", {})
    if event_key in history:
        require(
            same_json(request, history[event_key]["request"]), "Trigger key conflict"
        )
        return dict(deepcopy(history[event_key]["result"]), already_applied=True)
    effects = d.gs.get("regional_effects", {})
    require(cast_id in effects, "Expired or unknown effect")
    effect = effects[cast_id]
    sid = effect["spell"]
    result = dict(cast_id=cast_id, action=action, already_applied=False)
    if action == "advance_round":
        require(
            not any(e["state"]["status"] == "active" for e in d.encounters.values()),
            "Use combat turns to advance time",
        )
        from dm_engine.wild_shape import tick

        tick(d.campaign, 1)
        result["rounds_left"] = max(0, effect["rounds"])
        history[event_key] = dict(request=deepcopy(request), result=deepcopy(result))
        return result
    if sid == "indignant_earth" and action == "rupture":
        require(effect["rounds"] < 10, "Wait through the warning round")
        e = d.encounters[d.gs["regional_casts"][cast_id]["request"]["encounter"]]
        require(e["state"]["status"] == "active", "Encounter ended")
        engine = d._engine(e)
        state = engine.load_encounter(e["state"]["id"])
        result.update(effect)
        resolve_area(d, e, engine, state, result, scene, RNGService(d.seed))
        d.settle(e, state, result)
        effects.pop(cast_id, None)
    elif action == "counter":
        require(scene.get("cause") == effect["counter"], "Counter does not apply")
        result["ended_by"] = effect["counter"]
        del effects[cast_id]
    elif action == "apply" and effect["operation"] in FIELD:
        if sid in ("challenge_of_amycus", "pulse_of_pessinus", "twin_courts_of_naqa"):
            beneficiary = label(scene.get("beneficiary"))
            beneficiaries = effect.setdefault("beneficiaries", [])
            require(
                beneficiary not in beneficiaries
                and len(beneficiaries) < (4 if sid == "pulse_of_pessinus" else 2),
                "Beneficiary already used or limit reached",
            )
            beneficiaries.append(beneficiary)
        apply_field(effect, scene, result)
        if sid in (
            "strength_of_the_offering",
            "knot_of_red_glass",
            "bronze_asylum",
            "refuge_of_leto",
        ) or effect["operation"] in {
            "share",
            "reduce",
            "deflect",
            "alarm",
            "catch",
            "advantage",
            "disadvantage",
        }:
            del effects[cast_id]
    elif action == "end":
        del effects[cast_id]
    elif sid == "hall_of_three_invocations":
        tablets = effect["tablets"]
        names = effect["supports"]
        if action == "damage_tablet":
            support = scene.get("support")
            require(support in tablets, "Unknown support")
            tablets[support] = max(0, tablets[support] - points(scene))
            result["remaining_hp"] = tablets[support]
        elif action == "absorb":
            amount = points(scene)
            blocked = min(effect["absorption"], amount) if tablets[names[2]] else 0
            effect["absorption"] -= blocked
            result.update(absorbed=blocked, remaining_damage=amount - blocked)
        else:
            require(action in ("fear", "forced_teleport"), "Unknown hall trigger")
            result["blocked"] = bool(tablets[names[int(action == "fear")]])
    elif sid == "chain_of_the_western_queen" and action == "forward":
        who = scene.get("from")
        require(
            who in effect["received"] and who not in effect["forwarded"],
            "Unavailable sender",
        )
        links = scene.get("links")
        require(
            isinstance(links, list) and 1 <= len(links) <= 32,
            "Supply adjacent token holders",
        )
        result["edges"] = []
        for edge in links:
            uid = edge["to"]
            require(uid in effect["bearers"], "Unknown bearer")
            sent = (
                edge.get("intact") is True
                and edge.get("accept") is True
                and type(edge.get("feet")) is int
                and 0 <= edge["feet"] <= 52800
                and uid not in effect["received"]
            )
            if sent:
                effect["received"].append(uid)
            result["edges"].append(dict(to=uid, delivered=sent))
        effect["forwarded"].append(who)
        result["message"] = effect["message"]
    elif sid == "counterpress" and action == "maintain":
        require(not effect.get("braced"), "Already braced this round")
        spend_action(d, effect, False)
        effect["braced"] = True
        result["supported"] = True
    elif sid == "lake_of_answering_fins" and action == "perceive":
        require(
            scene.get("fish") in effect["fish"]
            and scene.get("connected") is True
            and scene.get("willing") is True
            and type(scene.get("feet")) is int
            and 0 <= scene["feet"] <= 5280,
            "Fish unavailable",
        )
        spend_action(d, effect, True)
        once(effect, effect["caster"])
        effect["borrowed_senses"] = scene["fish"]
        result.update(
            senses="fish only until next turn",
            observation=label(scene.get("public_observation")),
        )
    elif sid == "divided_current" and action == "drift":
        swimmer = scene.get("swimmer")
        require(swimmer in effect["banks"], "Wrong swimmer")
        once(effect, swimmer)
        result.update(
            bank=effect["banks"][swimmer], feet=0 if scene.get("blocked") else 10
        )
        if scene.get("blocked"):
            del effect["banks"][swimmer]
    elif sid == "throat_of_the_strait" and action == "pulse":
        uid = label(scene.get("subject"))
        once(effect, uid)
        radius = scene.get("radius")
        require(type(radius) is int and 0 <= radius <= 40, "Outside vortex")
        stopped = any(scene.get(k) is True for k in ("secured", "lane", "ground"))
        require(
            type(scene.get("save_total")) is int, "Strength or pilot total required"
        )
        failed = not stopped and scene["save_total"] < effect["dc"]
        result.update(
            pull_ft=min(radius, 20) if failed else 0,
            bludgeoning=RNGService(d.seed).roll("pulse:" + event_key, "6d8").total
            if failed and radius <= 10
            else 0,
        )
    else:
        raise ValueError("Unsupported trigger for spell")
    history[event_key] = dict(request=deepcopy(request), result=deepcopy(result))
    return result


def spend_action(d, effect, bonus):
    uid = effect["caster"]
    participant(d, uid)
    for e in d.encounters.values():
        if e["state"]["status"] != "active":
            continue
        state = d._engine(e).load_encounter(e["state"]["id"])
        ledger = e.setdefault("bonus_usage", {}) if bonus else e["turn_usage"]
        key = f"{state.current_round}:{uid}"
        require(
            state.current_combatant.character_id == uid
            and not ledger.get(key, {}).get("count"),
            "Requires caster turn and unused action",
        )
        ledger[key] = dict(count=1, mode="single")


def once(effect, subject):
    used = effect.setdefault("last_trigger", {})
    require(used.get(subject) != effect["rounds"], "Already used this round")
    used[subject] = effect["rounds"]


def points(scene):
    amount = scene.get("amount")
    require(type(amount) is int and 0 < amount <= 10000, "Positive damage required")
    return amount


def recover(gs, uid, amount):
    """Ordinary healing closes the oldest recorded wounds first."""
    for wound in sorted(
        gs.get("weapon_wounds", {}).values(), key=lambda w: w["rounds"]
    ):
        if amount > 0 and wound["target"] == uid:
            restored = min(amount, wound["remaining"])
            wound["remaining"] -= restored
            amount -= restored


FIELD = {
    "bonus",
    "armor",
    "terrain",
    "reduce",
    "share",
    "multiply",
    "prevent",
    "deflect",
    "support",
    "advantage",
    "disadvantage",
    "shelter",
    "catch",
    "stop",
    "alarm",
    "move",
    "pull",
    "reverse",
    "buffer",
    "bar",
    "obscure",
}


def apply_field(effect, scene, result):
    n = effect["magnitude"]
    op = effect["operation"]
    if op in {"bonus", "armor"}:
        result["total"] = points(scene) + n
    elif op in {"multiply", "terrain"}:
        result["feet"] = points(scene) * 2
    elif op in {"reduce", "share"}:
        amount = points(scene)
        result["damage"] = amount // 2 if op == "reduce" else amount - amount // 2
        result["partner_damage"] = amount // 2 if op == "share" else 0
    elif op in {"advantage", "disadvantage", "obscure"}:
        rolls = scene.get("rolls")
        require(
            isinstance(rolls, list)
            and len(rolls) == 2
            and all(type(v) is int and 1 <= v <= 20 for v in rolls),
            "Two d20s required",
        )
        result["die"] = (max if op == "advantage" else min)(rolls)
    elif op in {"move", "pull", "reverse"}:
        result["feet"] = min(n, points(scene))
        if op == "pull" and scene.get("held"):
            require(type(scene.get("strength_save")) is int, "Strength save required")
            if scene["strength_save"] >= effect["dc"]:
                result["feet"] = 0
    elif op == "buffer":
        amount = points(scene)
        blocked = min(effect.setdefault("pool", n), amount)
        effect["pool"] -= blocked
        result.update(absorbed=blocked, damage=amount - blocked)
    elif op in {"support", "catch", "shelter"}:
        result["supported"] = points(scene) <= n
    else:
        result[op] = True
