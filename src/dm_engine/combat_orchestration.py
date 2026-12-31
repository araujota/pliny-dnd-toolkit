"""Bounded, explicit combat plans on the existing campaign transaction boundary.

No model code is evaluated. Every executed child is a normal mechanical operation
and produces the same continuity events/dice as a primitive turn. An expected
game boundary is not a failed transaction; unexpected errors still roll back.
"""
from copy import deepcopy
from hashlib import sha256
from inspect import signature

from dm_engine.campaign_repository import StateConflict, same_json
from dm_engine.encounter_director import EncounterDirector, STOP_CONDITIONS
from dm_engine.dice_locks import policy
from dm_engine.agent_operations import compact

PLAN_METHODS = frozenset({
    "resolve_combat_action", "encounter_tactic", "wild_shape", "revert_shape",
    "use_class_feature", "survival", "cast_regional_spell", "use_profile_option",
})
TACTICS = frozenset({
    "move", "dash", "dodge", "disengage", "help", "grapple", "escape", "shove",
    "counter_marvel", "treat_venom", "morale", "surrender", "retreat", "disarm_relic",
})
BOUNDARY_METHODS = PLAN_METHODS | {
    "advance_combat_turn", "adjudicate_effect", "use_regional_effect",
    "finish_mechanical_encounter", "resolve_hazard", "resolve_combat_turn", "resolve_pending_reaction",
}
START_METHODS = {"start_regional_encounter", "start_named_boss_encounter", "start_dungeon_encounter"}


def live_encounter(data):
    return next(((k, e) for k, e in data["game_state"].get("mechanical_encounters", {}).items()
                 if e["state"]["status"] == "active"), (None, None))


def current(e):
    state = e["state"]
    return state["combatants"][state["current_turn_index"]] if state["status"] == "active" else None


def host_combat_scope(data):
    key, e = live_encounter(data)
    if e is None:
        return None
    member = current(e)
    return dict(encounter_key=key, actor_id=member["character_id"], round_no=e["state"]["current_round"])


def guard_host_combat(data, name, params):
    """New sealed windows authorize a particular PC turn, not indefinite control.

    Legacy resolving windows without the new field can recover old receipts.
    New exploration windows explicitly have None, hence may start a fight but
    cannot consume the first PC action without opening a combat window.
    """
    mp = data.get("multiplayer", {})
    w = mp.get("current") or {}
    if not mp.get("enabled") or w.get("state") != "resolving" or "combat_scope" not in w:
        return
    key, e = live_encounter(data)
    scope = w["combat_scope"]
    if name in START_METHODS and scope is not None:
        raise StateConflict("Open a new player decision before starting another fight")
    if name not in BOUNDARY_METHODS or e is None:
        return
    if name == "resolve_pending_reaction":
        if (not scope or scope.get("reaction_key") != params.get("pending_key")
                or scope.get("defender_id") != params.get("defender_id")):
            raise StateConflict("Pending reaction needs the defender's sealed decision")
    if scope is not None and key != scope["encounter_key"]:
        raise StateConflict("Decision belongs to a different encounter")
    member = current(e)
    actor = member["character_id"]
    round_no = e["state"]["current_round"]
    # An NPC interrupt deliberately resolves at a boundary before a PC acts;
    # normal actor actions still require the next PC's own sealed turn.
    if name == "use_profile_option" and params.get("kind") in ("legendary", "lair"):
        owners = {x["character_id"] for x in e["state"]["combatants"] if x["side"] == "npc"}
        if params.get("actor_id") in owners:
            return
    # Deployment and environmental scene setup are permitted at encounter
    # creation, but ordinary PC decisions in an exploration window are not.
    if name == "encounter_tactic" and params.get("action") == "deploy":
        return
    if member["side"] == "pc":
        if not scope or scope.get("reaction_key") or (actor, round_no) != (scope["actor_id"], scope["round_no"]):
            raise StateConflict("Next player turn requires a new sealed decision")


def _director(manager):
    return EncounterDirector(deepcopy(manager.active_campaign), manager.dm_engine_dir / "data")


def _interrupts(e):
    return {uid: {k: deepcopy(p[k]) for k in ("legendary_window", "lair_window") if p.get(k)}
            for uid, p in e["state"].get("profiles", {}).items()
            if p.get("lair_window") or p.get("legendary_window")}


def combat_context(manager, *, encounter_key=None, include_forms=False):
    """Private, revision-coherent context. Candidate targets are not a legality guarantee."""
    if type(include_forms) is not bool:
        raise ValueError("include_forms must be boolean")
    # Caller has already selected/pinned the campaign; no independent refreshes.
    d = _director(manager)
    key = encounter_key or live_encounter(manager.active_campaign)[0]
    if key is None or key not in d.encounters:
        raise ValueError("Specify an existing encounter")
    e = d.encounters[key]
    state = e["state"]
    out = compact(manager, encounter_key=key)
    field = e.get("battlefield") or {}
    members = state["combatants"]
    actors = {m["character_id"]: d.actor(m["character_id"]) for m in members}
    sides = {m["character_id"]: m["side"] for m in members}
    out["initiative"] = [{k: m[k] for k in ("character_id", "side", "is_defeated")} for m in members]
    out["battlefield"] = deepcopy(field)
    out["interrupts"] = _interrupts(e)
    out["pending_reaction"] = deepcopy(manager.active_campaign["game_state"].get("combat_pending_reaction"))
    out["profiles"] = {uid: {k: deepcopy(p[k]) for k in ("points", "spent", "rolls", "rules", "in_lair")
                             if k in p} for uid, p in state.get("profiles", {}).items()}
    out["action_specs"] = {}
    for member in members:
        uid = member["character_id"]
        a = actors[uid]
        if member["is_defeated"] or a.hp_current <= 0:
            continue
        result = {}
        for aid, spec in a.actions.items():
            row = deepcopy(spec)
            if row.get("resolution") == "reaction":
                result[aid] = row
                continue
            heal = row.get("resolution") in ("healing", "temporary_hp")
            candidates = []
            for target in members:
                tid = target["character_id"]
                t = actors[tid]
                if (sides[tid] == sides[uid]) != heal:
                    continue
                if target["is_defeated"] or t.hp_current <= 0:
                    if not (heal and row.get("resolution") == "healing" and t.character_type == "pc"
                            and not t.is_dead and not t.profile.get("captured_by")):
                        continue
                if row.get("target_filter") == "beast" and t.profile.get("creature_type") != "beast":
                    continue
                if uid == tid and not heal or row.get("range_ft") == 0 and uid != tid:
                    continue
                feet = None
                if field:
                    feet = abs(field["positions"][uid] - field["positions"][tid])
                    if feet > row.get("range_ft", 0) or (feet and field["cover"].get(str(field["positions"][tid])) == "total"):
                        continue
                candidates.append(dict(actor_id=tid, distance_ft=feet))
            row["candidate_targets"] = candidates
            row["blocked_by_slot"] = bool(row.get("slot_level") and a.spell_slots.get(row["slot_level"], (0, 0))[0] <= 0)
            uses = e.get("action_uses", {}).get(f"{uid}:{aid}", 0)
            row["uses_spent"] = uses
            result[aid] = row
        out["action_specs"][uid] = result
    if include_forms and out["current_actor"] in e["party_ids"]:
        from dm_engine.wild_shape import forms
        uid = out["current_actor"]
        view = forms(d.factory, actors[uid], d._pc(uid), d.region)
        for form in view.get("forms", []):
            if not form.get("reasons"):
                rule = d.world.lookup("creature", form["creature_id"])
                form["action_specs"] = {aid: deepcopy(rule["actions"][aid]) for aid in form.get("actions", [])
                                        if aid in rule.get("actions", {})}
        out["wild_shape_forms"] = view
    out["candidate_notice"] = "Check turn economy, conditions, ammunition, permissions and live rules before commitment. Null distance requires established scene distance."
    return out


def _bind_op(manager, op, encounter_key, actor):
    if not isinstance(op, dict) or set(op) - {"method", "args", "kwargs", "dice"}:
        raise ValueError("Invalid combat operation envelope")
    name = op.get("method")
    if name not in PLAN_METHODS:
        raise ValueError("Only approved actor-turn primitives may appear in a combat plan")
    args, kwargs = op.get("args", []), op.get("kwargs", {})
    if not isinstance(args, list) or not isinstance(kwargs, dict):
        raise ValueError("Combat operation args/kwargs must be arrays/objects")
    bound = signature(getattr(manager, name)).bind(*args, **kwargs)
    bound.apply_defaults()
    p = bound.arguments
    if p.get("encounter_key") != encounter_key:
        raise ValueError("Every planned operation must name this encounter")
    who = p.get("actor_id") or p.get("character_id") or p.get("caster_id") or p.get("helper_id")
    if who != actor:
        raise ValueError("Planned action cannot operate another actor")
    if name == "encounter_tactic" and (p.get("action") not in TACTICS or p.get("opportunity_policy") is not None):
        raise ValueError("Not an actor-turn tactic or contains an unauthorized reaction policy")
    if name == "survival" and p["action"] not in ("stabilize", "heal", "rescue"):
        raise ValueError("Use explicit survival decisions outside the combat plan")
    if name == "use_profile_option" and p["kind"] not in ("legendary", "lair", "recharge"):
        raise ValueError("Unknown profile option")
    policy(op.get("dice", {}))
    return name, args, kwargs, p, op.get("dice", {})


def validate_plan(manager, encounter_key, plan_key, actor_id, round_no, operations,
                  *, end_turn=True, npc_turns=None, defense_policy=None, skip_interrupts=False):
    if not isinstance(plan_key, str) or not plan_key.strip() or len(plan_key) > 120:
        raise ValueError("Stable combat plan key required")
    if type(round_no) is not int or round_no < 1:
        raise ValueError("Positive integer round required")
    e = manager.active_campaign["game_state"].get("mechanical_encounters", {}).get(encounter_key)
    if not e:
        raise ValueError("Unknown encounter")
    members = {m["character_id"]: m for m in e["state"]["combatants"]}
    if actor_id not in members:
        raise ValueError("Unknown acting participant")
    if defense_policy is not None and (not isinstance(defense_policy, dict)
            or set(defense_policy) - {actor_id} or members[actor_id]["side"] != "pc"
            or any(not isinstance(v, str) or not v.strip() for v in defense_policy.values())):
        raise ValueError("Defensive policy may authorize only the declaring PC")
    if defense_policy and defense_policy.get(actor_id) not in (None, "decline"):
        selected = _director(manager).actor(actor_id).actions.get(defense_policy[actor_id], {})
        if selected.get("resolution") != "reaction":
            raise ValueError("Defensive policy must name a learned reaction")
    if npc_turns is None:
        npc_turns = []
    if not isinstance(npc_turns, list) or len(npc_turns) > 12:
        raise ValueError("At most 12 following NPC turns")
    plans = [dict(actor_id=actor_id, round_no=round_no, operations=operations,
                  end_turn=end_turn, skip_interrupts=skip_interrupts), *npc_turns]
    normalized = []
    total = 0
    for i, entry in enumerate(plans):
        if (not isinstance(entry, dict) or set(entry) - {"actor_id", "round_no", "operations", "end_turn", "skip_interrupts"}
                or not {"actor_id", "round_no", "operations"} <= set(entry)):
            raise ValueError("Invalid planned turn")
        actor = entry["actor_id"]
        rd = entry["round_no"]
        ops = entry["operations"]
        end = entry.get("end_turn", True)
        skip = entry.get("skip_interrupts", False)
        if (actor not in members or i and members[actor]["side"] != "npc"
                or type(rd) is not int or rd < 1 or not isinstance(ops, list) or len(ops) > 16
                or type(end) is not bool or type(skip) is not bool or not ops and not end):
            raise ValueError("Provide a bounded declared actor turn; following turns must be NPCs")
        total += len(ops) + int(end)
        if total > 64:
            raise ValueError("At most 64 primitive operations in a combat plan")
        normalized.append((actor, rd, [_bind_op(manager, o, encounter_key, actor) for o in ops], end, skip))
    return normalized


def _reaction_options(d, e, actor_id, target_id, action_id):
    actor, target = d.actor(actor_id), d.actor(target_id)
    spec = actor.actions.get(action_id, {})
    if target.character_type != "pc" or target.hp_current <= 0 or STOP_CONDITIONS.intersection(target.conditions):
        return []
    f = e.get("battlefield") or {}
    ledger = f.get("reactions", e.get("regional_reactions", {}))
    if target_id in f.get("surprised", []) or ledger.get(target_id) == e["state"]["current_round"]:
        return []
    valid = []
    for uid, rule in target.actions.items():
        if rule.get("resolution") != "reaction":
            continue
        if spec.get("resolution") != "single_attack_roll" and not (action_id == "ictus_invisibilia" and rule.get("ac_bonus")):
            continue
        if target.spell_slots.get(rule.get("slot_level"), (0, 0))[0] > 0:
            valid.append(uid)
    return sorted(valid)


def _movement_candidate(d, e, params, decisions):
    from dm_engine.battlefield import opportunity_candidates
    from dm_engine.combat import EncounterState
    field = e.get("battlefield")
    if not field or params["action"] not in ("move", "retreat"):
        return None
    uid = params["actor_id"]
    dest = params["destination"] if params["action"] == "move" else (-10 if field["positions"][uid] == 0 else 130)
    if type(dest) is not int:
        return None  # Native validation owns errors.
    for candidate in opportunity_candidates(d, e, EncounterState.from_dict(e["state"]), d.actor(uid), dest):
        guard = candidate["actor_id"]
        if candidate["side"] != "pc" or decisions.get(guard) is True:
            return None  # Native engine handles the first accepted opportunity.
        if guard not in decisions:
            return candidate
    return None


def _preflight_movement(manager, params):
    # Validate on a private copy before persisting a decision; an invalid move
    # must never trap a campaign in a pending window. No live RNG/state changes.
    from dm_engine.encounter_tactics import tactic
    d = _director(manager)
    p = dict(params)
    key = p.pop("encounter_key")
    p["opportunity_policy"] = {uid: False for uid in d.encounters[key]["party_ids"]}
    if tactic(d, key, **p).get("already_applied"):
        raise StateConflict("Movement key belongs to an earlier operation")


def execute_plan(manager, journal, encounter_key, plan_key, actor_id, round_no, operations,
                 *, end_turn=True, npc_turns=None, defense_policy=None, skip_interrupts=False):
    data = manager.active_campaign
    if not isinstance(plan_key, str) or not plan_key.strip():
        raise ValueError("Stable combat plan key required")
    request = dict(encounter_key=encounter_key, actor_id=actor_id, round_no=round_no, operations=operations,
                   end_turn=end_turn, npc_turns=npc_turns, defense_policy=defense_policy, skip_interrupts=skip_interrupts)
    ledger = data["game_state"].setdefault("combat_plan_receipts", {})
    if plan_key in ledger:
        prior = ledger[plan_key]
        if not same_json(prior["request"], request):
            raise StateConflict("Combat plan key reused with changed intent")
        return dict(deepcopy(prior["result"]), already_applied=True)
    plans = validate_plan(manager, encounter_key, plan_key, actor_id, round_no, operations,
                          end_turn=end_turn, npc_turns=npc_turns,
                          defense_policy=defense_policy, skip_interrupts=skip_interrupts)
    policy_by_actor = defense_policy or {}
    receipts = []
    stop = None
    def live():
        return data["game_state"]["mechanical_encounters"][encounter_key]
    def execute(name, args, kwargs, dice):
        result = journal.execute(manager, name, args, kwargs, dice, _combat_plan_internal=True)
        if result.get("already_applied"):
            raise StateConflict("A child operation key is already committed; recover the original plan or use new intent keys")
        receipts.append(dict(method=name, result=deepcopy(result)))
        return result
    director = EncounterDirector(data, manager.dm_engine_dir / "data")
    initial = live()
    member = current(initial)
    if not member or member["character_id"] != actor_id or initial["state"]["current_round"] != round_no:
        raise StateConflict("Combat plan begins at a stale or invalid actor turn")
    for index, (actor, rd, ops, end, skip) in enumerate(plans):
        e = live()
        cur = current(e)
        if not cur:
            stop = "encounter_ended"
            break
        if cur["character_id"] != actor or e["state"]["current_round"] != rd:
            stop = "turn_changed"
            break
        if index and cur["side"] != "npc":
            stop = "player_choice"
            break
        # Interrupt decisions remain at the exact boundary. The DM can
        # intentionally decline options, or use that actor's legal first option.
        if _interrupts(e) and not skip and (not ops or ops[0][0] != "use_profile_option"):
            stop = "interrupt_choice"
            break
        for name, args, kwargs, params, dice in ops:
            e = live()
            cur = current(e)
            if not cur:
                stop = "encounter_ended"
                break
            if cur["character_id"] != actor or e["state"]["current_round"] != rd:
                stop = "turn_changed"
                break
            if _interrupts(e) and not skip and name != "use_profile_option":
                stop = "interrupt_choice"
                break
            d = director
            acting = d.actor(actor)
            if acting.hp_current <= 0 or STOP_CONDITIONS.intersection(acting.conditions):
                if not receipts:
                    raise ValueError("Actor cannot take the initial planned action")
                stop = "actor_unable"
                break
            # An expected prior hit may defeat an explicitly designated victim.
            if name == "resolve_combat_action":
                target = params["target_id"]
                victim = d.actor(target)
                spec = acting.actions.get(params["action_id"], {})
                if victim.hp_current <= 0 and not (spec.get("resolution") == "healing" and victim.character_type == "pc" and not victim.is_dead):
                    if not receipts:
                        raise ValueError("Initial target already defeated")
                    stop = "target_defeated"
                    break
                if any(d.actor(t).hp_current <= 0 for t in (params.get("additional_targets") or {})):
                    if not receipts:
                        raise ValueError("Initial additional target defeated")
                    stop = "target_defeated"
                    break
                if victim.character_type == "pc":
                    if params.get("defense") is not None:
                        raise ValueError("Use declaring PC's defense_policy, not an unconditional PC reaction")
                    options = _reaction_options(d, e, actor, target, params["action_id"])
                    permission = policy_by_actor.get(target)
                    if options and permission is None:
                        # Preserve the exact attack, not an agent's guess at its outcome.
                        # No attack die or resource is consumed before the rightful player responds.
                        # Validate the attack before persisting a choice. The copy's
                        # deterministic result is never exposed or committed.
                        probe = dict(params)
                        probe_key = probe.pop("encounter_key")
                        if _director(manager).action(probe_key, **probe).get("already_applied"):
                            raise StateConflict("Attack key belongs to an earlier operation")
                        pending_key = "reaction:" + sha256(f"{plan_key}:{index}:{len(receipts)}:{target}".encode()).hexdigest()[:32]
                        data["game_state"]["combat_pending_reaction"] = dict(
                            key=pending_key, encounter_key=encounter_key,
                            actor_id=actor, round_no=rd, defender_id=target,
                            kind="defense", choices=options, operation=dict(method=name, args=deepcopy(args), kwargs=deepcopy(kwargs), dice=deepcopy(dice)),
                        )
                        journal.event("state_change", "Combat reaction decision pending", actors=[target])
                        journal.log["world_revision"] = journal.rev
                        stop = "reaction_choice"
                        break
                    if permission not in (None, "decline") and permission in options:
                        kwargs = dict(kwargs, defense=permission)
            if name == "encounter_tactic" and params["action"] in ("move", "retreat") and e.get("battlefield"):
                candidate = _movement_candidate(d, e, params, {})
                if candidate:
                    _preflight_movement(manager, params)
                    target = candidate["actor_id"]
                    pending_key = "reaction:" + sha256(f"{plan_key}:{index}:{len(receipts)}:{target}:opportunity".encode()).hexdigest()[:32]
                    data["game_state"]["combat_pending_reaction"] = dict(
                        key=pending_key, encounter_key=encounter_key, actor_id=actor, round_no=rd,
                        defender_id=target, kind="opportunity", choices=["take_opportunity"],
                        opportunity_action=candidate["action_id"], opportunity_decisions={},
                        operation=dict(method=name, args=deepcopy(args), kwargs=deepcopy(kwargs), dice=deepcopy(dice)),
                    )
                    journal.event("state_change", "Opportunity attack decision pending", actors=[target])
                    journal.log["world_revision"] = journal.rev
                    stop = "reaction_choice"
                    break
                # Empty decisions explicitly forbid implicit player reactions.
                kwargs = dict(kwargs, opportunity_policy={})
            result = execute(name, args, kwargs, dice)
            if result.get("interrupted"):
                stop = "movement_interrupted"
                break
            if result.get("requires_dm_adjudication"):
                stop = "dm_adjudication"
                break
            if live()["state"]["status"] != "active":
                stop = "encounter_ended"
                break
        if stop:
            break
        if end:
            e = live()
            cur = current(e)
            if not cur:
                stop = "encounter_ended"
                break
            if cur["character_id"] != actor or e["state"]["current_round"] != rd:
                stop = "turn_changed"
                break
            if _interrupts(e) and not skip:
                stop = "interrupt_choice"
                break
            # End key is stable across exact retries; no caller-created random key.
            end_key = "plan-end:" + sha256(f"{plan_key}:{index}:{actor}:{rd}".encode()).hexdigest()[:32]
            execute("advance_combat_turn", [encounter_key, end_key], {"actor_id": actor, "round_no": rd}, {})
            e = live()
            if e["state"]["status"] != "active":
                stop = "encounter_ended"
                break
            if _interrupts(e) and index + 1 == len(plans):
                stop = "interrupt_choice"
                break
            if current(e)["side"] == "pc":
                stop = "player_choice"
                break
        else:
            stop = "intent_complete"
            break
    if not stop:
        stop = "plan_complete"
    if not receipts and stop != "reaction_choice":
        raise StateConflict(f"No operation committed: {stop}; obtain the missing decision")
    # Expose the exact draft that is about to commit. The outer repository
    # publishes it atomically; this predicted revision is the committed one.
    summary = compact(manager, encounter_key=encounter_key)
    summary["revision"] = journal.rev
    result = dict(plan_key=plan_key, operations_executed=receipts, stop_reason=stop,
                  committed_operations=len(receipts), remaining_operations=sum(len(p[2])+int(p[3]) for p in plans)-len(receipts),
                  pending_reaction=deepcopy(data["game_state"].get("combat_pending_reaction")),
                  after=summary, already_applied=False)
    ledger[plan_key] = dict(request=deepcopy(request), result=deepcopy(result))
    return result


def guard_pending_reaction(data, name):
    if data["game_state"].get("combat_pending_reaction") and name not in {
        "resolve_pending_reaction", "record_narrative_beat",
    }:
        raise StateConflict("Resolve the pending player reaction before continuing mechanics")


def resume_reaction(manager, journal, pending_key, defender_id, choice):
    gs = manager.active_campaign["game_state"]
    p = gs.get("combat_pending_reaction")
    if (not p or p["key"] != pending_key or p["defender_id"] != defender_id
            or choice not in ["decline", *p["choices"]]):
        raise StateConflict("Choose a valid response to the exact pending reaction")
    e = gs["mechanical_encounters"][p["encounter_key"]]
    member = current(e)
    if (not member or member["character_id"] != p["actor_id"]
            or e["state"]["current_round"] != p["round_no"]):
        raise StateConflict("Pending attack no longer matches the live turn")
    kwargs = deepcopy(p["operation"]["kwargs"])
    args = deepcopy(p["operation"]["args"])
    method = p["operation"].get("method", "resolve_combat_action")
    if p.get("kind") == "opportunity":
        decisions = dict(p["opportunity_decisions"], **{defender_id: choice == "take_opportunity"})
        _, _, _, params, _ = _bind_op(manager, p["operation"], p["encounter_key"], p["actor_id"])
        candidate = _movement_candidate(_director(manager), e, params, decisions)
        if candidate:
            target = candidate["actor_id"]
            new_key = "reaction:" + sha256(f"{pending_key}:{target}".encode()).hexdigest()[:32]
            gs["combat_pending_reaction"] = dict(p, key=new_key, defender_id=target,
                opportunity_action=candidate["action_id"], opportunity_decisions=decisions)
            journal.event("state_change", "Next opportunity decision pending", actors=[target])
            journal.log["world_revision"] = journal.rev
            summary = compact(manager, encounter_key=p["encounter_key"])
            summary["revision"] = journal.rev
            return dict(pending_key=pending_key, result=None, after=summary,
                        pending_reaction=deepcopy(gs["combat_pending_reaction"]))
        kwargs["opportunity_policy"] = decisions
    elif choice != "decline":
        kwargs["defense"] = choice
    gs.pop("combat_pending_reaction")
    result = journal.execute(manager, method, args, kwargs, p["operation"]["dice"], _combat_plan_internal=True)
    if result.get("already_applied"):
        raise StateConflict("Pending operation was previously committed; recover its exact receipt")
    journal.event("state_change", "Pending combat reaction resolved", actors=[defender_id])
    summary = compact(manager, encounter_key=p["encounter_key"])
    summary["revision"] = journal.rev
    return dict(pending_key=pending_key, result=result, after=summary)


def group_hazard(d, key, event_key, target_ids, ability, *, dc, damage_type, reason,
                 amount=0, damage_dice=None, half_on_save=False, condition=None, rounds=1):
    """An established simultaneous hazard; each target gets its own real save."""
    from dm_engine.actor_effects import DAMAGE_TYPES, damage
    from dm_engine.campaign_checks import roll_check
    from dm_engine.rules_data import RulesData
    from dm_engine.ongoing import check
    from dm_engine.rng import RNGService
    from dm_engine.campaign_repository import same_json
    from dm_engine.actor_factory import ABILITIES
    if (not isinstance(event_key, str) or not event_key.strip() or len(event_key)>150
            or not isinstance(reason, str) or not reason.strip()
            or not isinstance(target_ids, list) or not 1 <= len(target_ids) <= 24
            or not all(isinstance(x, str) and x for x in target_ids)
            or len(set(target_ids)) != len(target_ids) or ability not in ABILITIES
            or type(dc) is not int or not 1 <= dc <= 40 or type(amount) is not int or not 0 <= amount <= 400
            or damage_type not in DAMAGE_TYPES or type(half_on_save) is not bool
            or not amount and damage_dice is None and condition is None or type(rounds) is not int or not 1 <= rounds <= 10):
        raise ValueError("Specify a bounded hazard, unique participants, ability/DC, and real effect")
    if damage_dice is not None:
        import re
        match = re.fullmatch(r"(\d{1,2})d(4|6|8|10|12|20)([+-]\d{1,3})?", damage_dice) if isinstance(damage_dice, str) else None
        if amount or not match or not 1 <= int(match[1]) <= 40 or int(match[1])*int(match[2])+int(match[3] or 0) > 400 or int(match[1])+int(match[3] or 0) < 0:
            raise ValueError("Use a bounded dice expression or fixed amount, not both")
    if condition is not None and (not isinstance(condition, str)
            or not RulesData(d.factory.data/"rules", rules_version="2.0.0-pliny").get_condition(condition)):
        raise ValueError("Unknown hazard condition")
    req = dict(encounter_key=key, target_ids=target_ids, ability=ability, dc=dc, damage_type=damage_type,
               reason=reason, amount=amount, damage_dice=damage_dice, half_on_save=half_on_save, condition=condition, rounds=rounds)
    ledger = d.gs.setdefault("group_hazard_receipts", {})
    if event_key in ledger:
        prior = ledger[event_key]
        if not same_json(prior["request"], req):
            raise StateConflict("Hazard key already used for a different event")
        return dict(deepcopy(prior), already_applied=True)
    e = d.encounters[key]
    if e["state"]["status"] != "active" or e["region_id"] != d.region:
        raise ValueError("Hazard requires the active local encounter")
    engine = d._engine(e)
    state = engine.load_encounter(e["state"]["id"])
    participants = {m.character_id for m in state.combatants if not m.is_defeated}
    if not set(target_ids) <= participants:
        raise ValueError("Hazard targets must be live participants")
    targets = {uid: d.actor(uid) for uid in target_ids}
    if any(t.hp_current <= 0 for t in targets.values()):
        raise ValueError("Hazard targets must be living participants")
    results = {}
    rng = RNGService(d.seed)
    initial_round = state.current_round
    # Validate all targets first. Resolve the committed set even if an early
    # victim's defeat would otherwise close the encounter.
    for uid, actor in targets.items():
        before = actor.hp_current
        save = roll_check(d, rng, f"hazard:{key}:{event_key}:{uid}", actor, ability, None,
                          True, False, False, dc)
        die = None
        base = amount
        if damage_dice is not None and (not save["success"] or half_on_save):
            from dataclasses import asdict
            roll = rng.roll(f"hazard:{key}:{event_key}:{uid}:damage", damage_dice)
            die = asdict(roll)
            base = roll.total
        raw = base // 2 if save["success"] and half_on_save else 0 if save["success"] else base
        adjusted = damage(actor, raw, damage_type)
        concentration = check(d, e, actor, adjusted, f"hazard:{event_key}:{uid}")
        applied = False
        if condition and not save["success"] and actor.hp_current and condition not in actor.immunities:
            if condition not in actor.conditions:
                actor.conditions[condition] = dict(encounter_id=state.id, expiry_round=initial_round+rounds,
                                                    source=event_key)
                applied = True
        results[uid] = dict(save=save, raw=raw, damage=adjusted, condition_applied=applied,
                            hp_before=before, concentration=concentration, damage_roll=die,
                            **({"form_ended": deepcopy(actor.profile["form_ended"])} if actor.profile.get("form_ended") else {}))
    for uid, actor in targets.items():
        reborn = d.resolve_defeat(actor, engine, state)
        d._save_actor(actor)
        results[uid].update(hp_after=actor.hp_current, reborn=reborn)
    receipt = dict(event_key=event_key, request=req, targets=results, already_applied=False)
    d.settle(e, state, receipt)
    e["events"].append(dict(event_type="group_hazard", payload=deepcopy(receipt)))
    ledger[event_key] = deepcopy(receipt)
    return receipt
