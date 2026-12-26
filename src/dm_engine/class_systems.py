"""PC techniques. Numbers and timing are Pliny table rules."""

from copy import deepcopy

from dm_engine.actor_effects import change_slot
from dm_engine.battlefield import defenses
from dm_engine.campaign_checks import participant
from dm_engine.campaign_repository import same_json
from dm_engine.planetary_hour import GameTime, resolve_planetary_hour
from dm_engine.regional_magic import spend_action
from dm_engine.rng import RNGService

# Pool, refresh, capacity (zero scales with proficiency).
POOLS = {
    "miles": ("discipline", "short", 0),
    "rerum_investigator": ("study", "long", 0),
    "pontifex": ("channel", "short", 0),
    "sagittarius": ("fieldcraft", "long", 0),
    "custos": ("cunning", "short", 0),
    "augeo": ("circle", "long", 0),
    "monachus": ("ki", "short", "level"),
    "auctor": ("rage", "long", 0),
    "auctor_bardus": ("inspiration", "long", 0),
    "mercator": ("contacts", "long", 0),
    "colonus": ("labor", "long", 0),
    "augur": ("omens", "long", 0),
    "artifex": ("engineering", "long", 0),
    "alchemist": ("reagents", "long", 0),
}


def rule(
    effect,
    die="1d6",
    target="self",
    *,
    level=1,
    skills=(),
    cost=1,
    rounds=100,
    action="bonus",
):
    return dict(
        effect=effect,
        die=die,
        target=target,
        minimum_level=level,
        skills=list(skills),
        cost=cost,
        rounds=rounds,
        action=action,
    )


def training(*skills):
    return rule("check", "1d8", skills=skills, rounds=600)


BASE = {
    "miles": {
        "indomitable": rule("save", "1d10", level=5),
        "rally": rule("guard", "1d6", "ally"),
        "action_surge": rule("surge", None, level=2, cost=2),
    },
    "rerum_investigator": {
        "arcane_recovery": rule("slot", None, action="quiet"),
        "research": training("arcana", "investigation"),
    },
    "pontifex": {"channel_sanctuary": rule("guard", "1d8", "ally", level=2)},
    "sagittarius": {"track": training("survival", "perception")},
    "custos": {
        "cunning_hide": training("stealth"),
        "sneak_attack": rule("ambush", "1d6", "enemy"),
    },
    "augeo": {"herbal_aid": rule("heal", "1d6", "ally", action="action")},
    "monachus": {
        "stunning_strike": rule("stun", None, level=5, rounds=2),
        "flurry": rule("unarmed", "2d4"),
        "patient_defense": rule("guard"),
    },
    "auctor": {"rage": rule("rage", None, rounds=10)},
    "auctor_bardus": {"inspire": rule("check", "1d6", "ally")},
    "mercator": {
        "broker": rule("sale", "1d6", action="quiet", rounds=600),
        "appraise": training("investigation", "insight"),
    },
    "colonus": {
        "lay_plot": rule("plant", None, action="quiet"),
        "gather_yield": rule("harvest", None, action="quiet"),
        "forage": training("nature", "survival"),
    },
    "augur": {
        "read_sky": rule(
            "check", "1d6", "ally", skills=("religion", "insight", "perception")
        )
    },
}
PATHS = {
    "champion": {"remarkable_athlete": training("athletics", "acrobatics")},
    "battle_master": {
        "precision_attack": rule("accuracy", "1d8"),
        "riposte_drill": rule("weapon", "1d8"),
    },
    "eldritch_knight": {"weapon_bond": rule("bond", "1d6")},
    "school_of_evocation": {"focus_evocation": rule("spell", "1d8")},
    "school_of_divination": {"portent": rule("portent", "1d20", "ally")},
    "school_of_abjuration": {
        "arcane_ward": rule("guard", "2d6"),
        "projected_ward": rule("guard", "2d6", "ally", level=6),
    },
    "life_domain": {"disciple_of_life": rule("heal", "2d6", "ally", action="action")},
    "light_domain": {
        "flare": rule("penalty", "1d8", "enemy"),
        "radiance": rule("spell", "2d8", level=6),
    },
    "trickery_domain": {
        "blessing": rule("check", "1d8", "ally", skills=("stealth",)),
        "duplicity": rule("accuracy", "1d8"),
    },
    "hunter": {"hunters_mark": rule("mark", "1d6", "enemy")},
    "beast_master": {
        "bond_beast": rule("beast", None, action="quiet"),
        "command_bite": rule("companion", "1d8", "enemy"),
        "command_guard": rule("protect", "1d8", "ally"),
    },
    "fm": {"primal_awareness": training("perception", "animal_handling")},
    "thief": {"fast_hands": training("sleight_of_hand", "acrobatics")},
    "assassin": {
        "assassinate": rule("opening", "2d6", "enemy"),
        "infiltrate": rule("check", "1d10", skills=("deception", "stealth"), level=9),
    },
    "arcane_trickster": {
        "legerdemain": training("sleight_of_hand", "arcana"),
        "magical_ambush": rule("spell", "2d6", level=9),
    },
    "circle_of_the_lands": {
        "land_lore": training("nature", "survival"),
        "natural_recovery": rule("slot", None, action="quiet"),
    },
    "circle_of_the_moon": {"lunar_mending": rule("shape_heal", "2d8")},
    "circle_of_the_sea": {
        "sea_form": rule(
            "check", "1d10", skills=("athletics", "animal_handling"), rounds=600
        )
    },
    "path_of_the_four_elements": {
        "elemental_strike": rule("unarmed", "2d8", level=6, cost=2),
        "attune": training("nature", "arcana"),
    },
    "path_of_the_open_hand": {
        "wholeness": rule("heal", "2d6", cost=2, action="action")
    },
    "path_of_the_drunken_master": {
        "stagger": rule("penalty", "1d8", "enemy"),
        "weave": training("acrobatics"),
    },
    "berserker": {"frenzy": rule("weapon", "2d6")},
    "totem_warrior": {
        "totem_spirit": rule("guard", "2d8", "ally"),
        "spirit_seeker": training("animal_handling", "survival"),
    },
    "elemental_warrior": {
        "elemental_rage": rule("rage", None, rounds=10),
        "elemental_shield": rule("guard", "2d8", level=10),
    },
    "college_of_lore": {"cutting_words": rule("penalty", "1d8", "enemy")},
    "college_of_valor": {"combat_inspiration": rule("weapon", "1d8", "ally")},
    "college_of_glory": {"heroic_song": rule("guard", "1d10", "ally")},
    "merchant": {"negotiate": training("persuasion", "insight")},
    "explorer": {"survey_route": training("survival", "perception")},
    "scholar": {"consult_records": training("history", "investigation")},
    "farmer": {"cultivate": training("nature", "survival")},
    "settler": {
        "secure_camp": rule("guard", "1d8", "ally", rounds=600),
        "survey_site": training("investigation", "survival"),
    },
    "veteran": {"drill": rule("accuracy", "1d8", "ally")},
    "egyptian_decan": {
        "decan": rule(
            "check", "1d10", "ally", skills=("medicine", "religion", "nature")
        )
    },
    "greek_hellenistic": {"horoscope": rule("accuracy", "1d8", "ally")},
    "chaldean_omen": {"foretell": rule("portent", "1d20", "ally")},
    "battle_smith": {
        "build_defender": rule("steel", None, action="quiet"),
        "defender_strike": rule("companion", "1d8", "enemy"),
        "defender_interpose": rule("protect", "1d10", "ally"),
    },
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def options(d, uid):
    a = participant(d, uid)
    require(a.character_type == "pc", "PC required")
    cls, sub = a.class_id, a.subclass_id
    state = d.gs.get("techniques", {}).get(uid, {})
    out = dict(
        character_id=uid, techniques={}, effects=deepcopy(state.get("effects", {}))
    )
    if cls in ("artifex", "alchemist"):
        out["workshop"] = "regional_workshop"
    if cls == "augeo" or sub == "fm":
        out["forms"] = "wild_shape_forms"
    if cls == "colonus":
        out["local_plot"] = deepcopy(state.get("plots", {}).get(d.region))
    if cls not in POOLS:
        return out
    pool, refresh, n = POOLS[cls]
    capacity = a.level if n == "level" else n or a.proficiency_bonus
    if cls == "auctor_bardus" and a.level >= 5:
        refresh = "short"
    out.update(
        pool=pool,
        refresh=refresh,
        capacity=capacity,
        remaining=capacity - state.get("spent", {}).get(pool, 0),
    )
    gt = d.gs.get("game_time", {})
    if (
        cls == "augur"
        and gt.get("day_of_week")
        and type(gt.get("hour")) is int
        and 1 <= gt["hour"] <= 24
    ):
        out["planet"] = resolve_planetary_hour(
            GameTime(day_of_week=gt["day_of_week"], hour=gt["hour"])
        )
    choices = deepcopy(BASE.get(cls, {}))
    if sub and a.level >= d.factory.subclass_unlock(cls, sub):
        choices.update(deepcopy(PATHS.get(sub, {})))
    from dm_engine.mastery import catalog

    catalog(d, a, out, choices)
    if a.level >= 3:
        trained = out["training"].get("discipline")
        choices["exercitatio"] = rule(
            "check",
            "1d" + str(4 + 2 * sum(a.level >= n for n in (7, 11, 15, 18))),
            level=3,
            skills=[trained] if trained else [],
            rounds=600,
        )
    if "weapon_bond" in choices:
        out["weapons"] = [
            k
            for k, v in a.actions.items()
            if k != "unarmed" and v.get("source") == "weapon"
        ]
    if "bond_beast" in choices:
        from dm_engine.wild_shape import policy

        ordinary = policy(d.factory)["ordinary"]
        out["beasts"] = [
            x["creature_id"]
            for x in d.world.region_creatures(d.region, include_speculative=False)
            if x["creature_id"] in ordinary
        ]
    if state.get("companion"):
        out["companion"] = deepcopy(state["companion"])
    current = next(
        ((k, e) for k, e in d.encounters.items() if e["state"]["status"] == "active"),
        None,
    )
    if current:
        key, encounter = current
        live = encounter["state"]
        turn = f"{live['current_round']}:{uid}"
        out["encounter_key"] = key
        out["on_turn"] = (
            live["combatants"][live["current_turn_index"]]["character_id"] == uid
        )
    for name, r in choices.items():
        if a.level < r["minimum_level"]:
            continue
        if r.get("rule") == "escort":
            r["die"] = "4d6" if a.level >= 18 else "3d6" if a.level >= 15 else "2d6"
        if r["effect"] == "companion" and a.level >= 7:
            r["die"] = "2d8"
        if name == "sneak_attack":
            r["die"] = f"{(a.level + 1) // 2}d6"
        if name == "inspire":
            r["die"] = "1d" + str(
                6 + 2 * sum(a.level >= threshold for threshold in (5, 10, 15))
            )
        if r["effect"] == "rage" and sub == "berserker" and a.level >= 15:
            r["rounds"] = 20
        if r["effect"] == "slot":
            r["tiers"] = [
                k
                for k, (left, total) in a.spell_slots.items()
                if left < total and k <= min(5, (a.level + 1) // 2, out["remaining"])
            ]
        op = r["effect"]
        blocks = []
        if name == "exercitatio" and not r["skills"]:
            blocks.append("choose discipline")
        if op == "surge":
            r["uses_left"] = max(0, 1 + int(a.level >= 17) - state.get("surges", 0))
            if not r["uses_left"]:
                blocks.append("surges spent")
        if op == "stun" and state.get("stun_cooldown", 0):
            blocks.append("stun recovering")
        if op == "cleanse":
            r["choices"] = ["poisoned", "frightened", "blinded", "charmed"]
        if op == "escape":
            r["choices"] = ["grappled", "restrained", "prone"]
        if op == "steal":
            r["tiers"] = [
                k for k, (left, cap) in a.spell_slots.items() if k <= 3 and left < cap
            ]
        if r["cost"] > out["remaining"]:
            blocks.append("pool exhausted")
        if a.profile.get("wild_shape") and op != "shape_heal":
            blocks.append("revert first")
        if op == "shape_heal" and not a.profile.get("wild_shape"):
            blocks.append("requires Wild Shape")
        if op in ("companion", "protect") and not state.get("companion"):
            blocks.append("bind companion first")
        if op == "slot" and not r["tiers"]:
            blocks.append("no recoverable tier")
        if op == "plant" and out["local_plot"]:
            blocks.append("existing local plot")
        if op == "harvest" and (
            not out["local_plot"]
            or d.gs.get("elapsed_hours", 0) < out["local_plot"]["ready_hour"]
        ):
            blocks.append("no mature local plot")
        if r["action"] == "quiet" and (
            current or d.gs.get("active_dungeon") or d.gs.get("journey")
        ):
            blocks.append("requires quiet location")
        if not current and (r["target"] == "enemy" or op in ("rage", "surge")):
            blocks.append("requires combat")
        if current:
            if not out["on_turn"]:
                blocks.append("wait for turn")
            ledger = "bonus_usage" if r["action"] == "bonus" else "turn_usage"
            if encounter.get(ledger, {}).get(turn, {}).get("count"):
                blocks.append("action spent")
            if op == "surge" and not encounter["turn_usage"].get(turn, {}).get("count"):
                blocks.append("spend action first")
            if op == "opening" and live["current_round"] != 1:
                blocks.append("opening round only")
        r["blocks"] = blocks
        r["range_ft"] = 0 if r["target"] == "self" else 5 if op == "companion" else 30
        if op == "slot":
            r["cost_per_tier"] = True
        if r.get("rule") == "spellward":
            r["damage_filter"] = "spell"
        out["techniques"][name] = r
    return out


def effects(gs, uid):
    return gs.get("techniques", {}).get(uid, {}).get("effects", {})


def use(
    d,
    event_key,
    character_id,
    technique,
    *,
    target_id=None,
    encounter_key=None,
    distance_ft=0,
    choice=None,
):
    uid = character_id
    require(isinstance(event_key, str) and event_key.strip(), "Stable key required")
    request = [uid, technique, target_id, encounter_key, distance_ft, choice]
    prior = d.gs.get("technique_receipts", {}).get(event_key)
    if prior:
        require(same_json(prior["request"], request), "Technique key conflict")
        return dict(deepcopy(prior["result"]), already_applied=True)
    info = options(d, uid)
    require(isinstance(technique, str), "Technique ID required")
    if technique == "train":
        from dm_engine.mastery import train

        require(
            isinstance(choice, dict)
            and len(choice) == 1
            and target_id is None
            and encounter_key is None
            and distance_ft == 0,
            "Specify one training choice",
        )
        require(
            not info.get("encounter_key")
            and not d.actor(uid).profile.get("wild_shape")
            and not d.gs.get("journey")
            and not d.gs.get("active_dungeon"),
            "Train outside combat, journeys and dungeons",
        )
        result = train(d, uid, *next(iter(choice.items())))
        d.gs.setdefault("technique_receipts", {})[event_key] = dict(
            request=deepcopy(request), result=deepcopy(result)
        )
        return result
    r = info["techniques"].get(technique)
    require(r, "Unknown or locked technique")
    if technique == "exercitatio":
        require(r["skills"], "Choose discipline first")
    if r["effect"] == "surge":
        require(r["uses_left"], "Surges spent")
    if r["effect"] == "stun":
        require("stun recovering" not in r["blocks"], "Stun recovering")
    a = d.actor(uid)
    op = r["effect"]
    require(not a.profile.get("wild_shape") or op == "shape_heal", "Revert first")
    tid = uid if target_id is None else target_id
    t = a if tid == uid else participant(d, tid)
    require(
        type(distance_ft) is int
        and 0 <= distance_ft <= 30
        and (tid != uid or distance_ft == 0),
        "Range 30 feet",
    )
    enemy = r["target"] == "enemy"
    require(r["target"] != "self" or tid == uid, "Self only")
    active = [k for k, e in d.encounters.items() if e["state"]["status"] == "active"]
    require(
        active == ([] if encounter_key is None else [encounter_key]),
        "Specify active encounter",
    )
    e = d.encounters.get(encounter_key)
    if e:
        require(r["action"] != "quiet", "Quiet scene required")
        state = d._engine(e).load_encounter(e["state"]["id"])
        sides = {c.character_id: c.side for c in state.combatants if not c.is_defeated}
        require(
            uid in sides and tid in sides and (sides[uid] != sides[tid]) == enemy,
            "Wrong side or absent",
        )
        defenses(e, uid, tid, distance_ft, False)
        turn = f"{state.current_round}:{uid}"
        if op == "opening":
            require(state.current_round == 1, "Opening round only")
        if op == "surge":
            require(e["turn_usage"].get(turn, {}).get("count"), "Spend an action first")
    else:
        require(
            not enemy and t.character_type == "pc" and op not in ("rage", "surge"),
            "Encounter required or invalid ally",
        )
    cost = r["cost"]
    if op in ("cleanse", "escape"):
        allowed = {
            "cleanse": {"poisoned", "frightened", "blinded", "charmed"},
            "escape": {"grappled", "restrained", "prone"},
        }[op]
        require(
            isinstance(choice, str) and choice in allowed and choice in t.conditions,
            "Choose an eligible active condition",
        )
    elif op == "steal":
        require(
            type(choice) is int
            and choice in a.spell_slots
            and choice <= 3
            and a.spell_slots[choice][0] < a.spell_slots[choice][1]
            and t.spell_slots.get(choice, (0, 0))[0] > 0,
            "Choose a depleted tier held by the enemy",
        )
    elif op == "slot":
        require(
            type(choice) is int and choice in r["tiers"],
            "Choose depleted eligible tier",
        )
        cost = choice
    elif op == "beast":
        require(choice in info["beasts"], "Choose local ordinary beast")
    elif op == "bond":
        require(choice in info["weapons"], "Choose equipped weapon action")
    else:
        require(choice is None, "Unexpected choice")
    require(info["remaining"] >= cost, "Pool exhausted")
    if op == "companion":
        require(distance_ft <= 5, "Companion stays beside owner")
    if op in ("companion", "protect"):
        require(
            info.get("companion", {}).get("kind")
            == ("steel" if a.class_id == "artifex" else "beast"),
            "Companion required",
        )
    if op in ("heal", "shape_heal"):
        require(
            t.hp_current < t.hp_max
            and bool(t.profile.get("wild_shape")) == (op == "shape_heal"),
            "Require injured matching form",
        )
    if r["action"] == "quiet":
        require(
            not d.gs.get("journey") and not d.gs.get("active_dungeon"),
            "Finish travel or leave dungeon first",
        )
    if op == "plant":
        require(not info["local_plot"], "Existing plot")
    if op == "harvest":
        require(
            info["local_plot"]
            and d.gs.get("elapsed_hours", 0) >= info["local_plot"]["ready_hour"],
            "Local plot not ripe",
        )
    if e:
        spend_action(d, {"caster": uid}, r["action"] == "bonus")
    ledger = d.gs.setdefault("techniques", {})
    src = ledger.setdefault(uid, {})
    src["refresh"] = info["refresh"]
    spent = src.setdefault("spent", {})
    spent[info["pool"]] = spent.get(info["pool"], 0) + cost
    value = (
        RNGService(d.seed).roll("technique:" + event_key, r["die"]).total
        if r["die"] and op not in ("companion", "blast")
        else 0
    )
    result = dict(
        character_id=uid,
        target_id=tid,
        technique=technique,
        pool=info["pool"],
        remaining=info["remaining"] - cost,
        roll=value,
    )
    if op == "blast":
        code = r["rule"]
        kind = {
            "acid": "acid",
            "thunder": "thunder",
            "fire": "fire",
            "seal": "force",
            "elemental": "lightning",
        }[code]
        strike = dict(
            source="technique",
            resolution="saving_throw",
            range_ft=30,
            save_ability="constitution",
            save_dc=8 + a.proficiency_bonus + min(5, 2 + a.level // 6),
            damage_type=kind,
            damage_dice=r["die"],
            half_on_save=True,
        )
        if code == "seal":
            strike.update(condition_on_failure="restrained", condition_rounds=1)
        result.pop("roll")
        result["attack"] = d.action(
            encounter_key,
            "companion:" + event_key,
            uid,
            tid,
            technique,
            distance_ft=distance_ft,
            _companion=strike,
        )
    elif op in ("cleanse", "escape"):
        result["removed"] = choice
        del t.conditions[choice]
        d._save_actor(t)
    elif op == "steal":
        change_slot(t, choice, -1)
        change_slot(a, choice, 1)
        d._save_actor(t)
        d._save_actor(a)
        result["tier"] = choice
    elif op == "companion":
        pet = src["companion"]
        pet["commands"] += 1
        steel = pet["kind"] == "steel"
        ability = "intelligence" if steel else "wisdom"
        strike = dict(
            source="companion",
            resolution="single_attack_roll",
            range_ft=5,
            attack_ability=ability,
            damage_ability=ability,
            damage_dice=r["die"],
            damage_type="force" if steel else "piercing",
        )
        result.pop("roll")
        result["attack"] = d.action(
            encounter_key,
            "companion:" + event_key,
            uid,
            tid,
            technique,
            distance_ft=distance_ft,
            _companion=strike,
        )
    elif op in ("plant", "harvest"):
        from dm_engine.routes import advance
        from dm_engine.wild_shape import tick

        plots = src.setdefault("plots", {})
        if op == "plant":
            plots[d.region] = dict(
                ready_hour=d.gs.get("elapsed_hours", 0)
                + 24 * (75 if a.subclass_id == "farmer" and a.level >= 7 else 90),
                region=d.region,
            )
            result["plot"] = deepcopy(plots[d.region])
        else:
            plots.pop(d.region)
            result["rations"] = a.proficiency_bonus * (
                2 if a.subclass_id == "farmer" and a.level >= 3 else 1
            )
            result["rations"] += int(a.level >= 10) + int(
                a.subclass_id == "farmer" and a.level >= 15
            )
            row = d._pc(uid)
            row.setdefault("inventory", []).append(
                dict(item_id="rations", quantity=result["rations"], origin=d.region)
            )
        tick(d.campaign, 1200)
        result["deadlines"] = advance(d.gs, 2)
    elif op == "surge":
        src["surges"] = src.get("surges", 0) + 1
        e["turn_usage"].pop(turn)
        e.setdefault("surges", []).append(turn)
    elif op in ("steel", "beast"):
        src["companion"] = dict(kind=op, species=choice or "steel_defender", commands=0)
        result["companion"] = deepcopy(src["companion"])
    elif op == "slot":
        change_slot(a, choice, 1)
        d._save_actor(a)
        result["tier"] = choice
    elif op in ("heal", "shape_heal"):
        if r.get("rule") == "supreme":
            value = int(r["die"].split("d")[0]) * 6
        if r.get("rule") == "harmony":
            for condition in ("frightened", "poisoned"):
                if condition in t.conditions:
                    del t.conditions[condition]
                    result["removed"] = condition
                    break
        result["healed"] = min(value + a.proficiency_bonus, t.hp_max - t.hp_current)
        t.hp_current += result["healed"]
        d._save_actor(t)
    else:
        if op == "protect":
            src["companion"]["commands"] += 1
            op = "guard"
        if op == "sale":
            value += 5 * int(a.level >= 14) + 5 * int(
                a.subclass_id == "merchant" and a.level >= 15
            )
            value += 10 if a.subclass_id == "merchant" and a.level >= 3 else 5
        if op == "portent" and r.get("rule") == "oracle":
            value = max(value, 16 if r["minimum_level"] == 20 else 12)
        if op == "guard":
            value += a.proficiency_bonus
        if technique == "elemental_rage":
            element = d.world.lookup("region", d.region)["elemental_affinity"][
                "dominant"
            ]
            choice = {
                "fire": "fire",
                "earth": "acid",
                "water": "cold",
                "air": "lightning",
            }.get(element, "thunder")
        if op == "rage":
            value = (
                2
                + int(a.level >= 9)
                + int(a.level >= 16)
                + int(d.region in ("germania_magna", "sarmatia", "britannia"))
            )
        if (
            a.class_id == "augur"
            and info.get("planet")
            == {"decan": "Moon", "horoscope": "Mars", "read_sky": "Sun"}.get(
                technique, "unknown"
            )
            and op != "portent"
        ):
            value += 1
        owner = uid if op in ("mark", "ambush", "opening") else tid
        pending = ledger.setdefault(owner, {}).setdefault("effects", {})
        effect = dict(
            source=uid,
            name="quivering_palm" if op == "palm" else technique,
            value=value,
            rounds=r["rounds"],
            skills=r["skills"],
            target=tid,
            choice=choice,
            rule=r.get("rule"),
            level=r["minimum_level"],
            encounter=encounter_key,
        )
        if op == "reckless":
            pending["exposed"] = dict(effect, value=a.proficiency_bonus, name="exposed")
        if op == "stun":
            src["stun_cooldown"] = 3
        # Only one prepared finisher may ride the next hit.
        finishers = (
            "weapon",
            "unarmed",
            "palm",
            "stun",
            "opening",
            "ambush",
            "reckless",
            "bond",
        )
        if op in finishers:
            for other in finishers:
                pending.pop(other, None)
        pending[op] = effect
        result["effect"] = deepcopy(effect)
    d.gs.setdefault("technique_receipts", {})[event_key] = dict(
        request=deepcopy(request), result=deepcopy(result)
    )
    return result


def elapse(gs, rounds, rested):
    for uid, state in gs.get("techniques", {}).items():
        if uid in rested and (rounds >= 4800 or state.get("refresh") == "short"):
            state.pop("spent", None)
            state.pop("surges", None)
        if "stun_cooldown" in state:
            state["stun_cooldown"] = max(0, state["stun_cooldown"] - rounds)
        pending = state.get("effects", {})
        for key, x in list(pending.items()):
            x["rounds"] -= rounds
            if x["rounds"] <= 0 or uid in rested:
                del pending[key]


def check_bonus(gs, uid, skill, save, rolls):
    pending = effects(gs, uid)
    used = {}
    if save and "save" in pending:
        saved = pending.pop("save")
        used[saved["name"]] = saved["value"]
    if "portent" in pending:
        used["portent"] = pending.pop("portent")["value"]
        rolls = (used["portent"],)
    x = pending.get("check")
    if x and not save and (not x["skills"] or skill in x["skills"]):
        used[x["name"]] = pending.pop("check")["value"]
        if x.get("rule") == "reliable":
            rolls = tuple(max(13 if x.get("level") == 20 else 10, v) for v in rolls)
    return rolls, sum(v for k, v in used.items() if k != "portent"), used


def adjust(gs, key, uid, tid, action, spec, phase, info, feet, kind=None, amount=0):
    pending = effects(gs, uid)

    def get(op, consume=True):
        x = pending.get(op)
        if not x or x["encounter"] not in (None, key):
            return 0
        if consume:
            del pending[op]
        info.setdefault("techniques", {})[x["name"]] = x["value"]
        return x["value"]

    if phase == "save":
        return get("save")
    if phase == "attack":
        return (
            0 if spec.get("source") == "companion" else get("accuracy") - get("penalty")
        )
    if phase == "defend":
        if amount:
            amount += get("exposed")
        physical = kind in ("slashing", "piercing", "bludgeoning")
        element = kind and pending.get("rage", {}).get("choice") == kind
        if amount and (physical or element) and get("rage", False):
            amount //= 2
        guard = pending.get("guard")
        if (
            guard
            and amount
            and guard["encounter"] in (None, key)
            and (guard.get("rule") != "spellward" or spec.get("source") == "spell")
        ):
            blocked = min(amount, guard["value"])
            guard["value"] -= blocked
            if not guard["value"]:
                del pending["guard"]
            info.setdefault("techniques", {})["absorbed"] = blocked
            amount -= blocked
        return amount
    if spec.get("source") == "spell":
        return get("spell")
    if spec.get("source") != "weapon":
        return 0
    bonus = get("weapon") + spec.get("style_damage", 0)
    if action == "unarmed":
        bonus += get("unarmed")
        get("palm")
    if pending.get("bond", {}).get("choice") == action:
        bonus += get("bond")
    if feet <= 5:
        bonus += get("rage", False) + get("reckless")
        get("stun")
    for op in ("mark", "opening", "ambush"):
        if pending.get(op, {}).get("target") == tid:
            bonus += get(op, op != "mark")
    return bonus
