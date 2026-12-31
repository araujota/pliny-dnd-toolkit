"""Read-only DM discovery. Only the bridge and manager allowlists grant access."""
from copy import deepcopy
import inspect

from dm_engine.combat import EncounterState
from dm_engine.dungeon import DungeonDirector
from dm_engine.encounter_director import EncounterDirector

FORWARDED = {
    "generate_named_npc": EncounterDirector.named,
    "start_regional_encounter": EncounterDirector.start,
    "start_named_boss_encounter": EncounterDirector.boss,
    "start_dungeon_encounter": EncounterDirector.dungeon_encounter,
    "generate_dungeon": DungeonDirector.generate,
    "create_regional_dungeon": DungeonDirector.generate,
    "rest_dungeon": DungeonDirector.rest,
}
# Intent terms are part of the public lookup contract and survive prose edits.
INTENT_TERMS = {
    "combat_context": ("combat turn context", "combat plan context", "reachable targets"),
    "resolve_combat_turn": ("combat plan", "complete combat turn", "npc sequence"),
    "resolve_pending_reaction": ("pending combat reaction", "defender response"),
    "resolve_hazard": ("group hazard", "environmental saving throws", "area hazard"),
    "view_as": ("perspective","audience","belief","as of","spectator"),
    "scene_brief": ("witness","cover story","secret","alias","who knows","cast"),
    "changes_since": ("catch up","resume","delta","revision"),
    "what_did_actor_know": ("belief history","knowledge","suspect"),
    "claim_provenance": ("source","correction","supersedes","truth"),
    "record_claim": ("secret","alias","disguise","promise","fact","cover","correction"),
    "record_knowledge": ("witness","heard","told","must not learn","suspect","belief"),
    "context_packet": ("continuity","compaction","handoff","renew","catch up","budget"),
    "roll_history": ("dice","roll","regenerate","check","DC"),
    "reveal_roll": ("dice","sealed","hidden","reveal"),
    "delivery_history": ("publication","told","narration","dispute"),
    "draft_narration": ("regenerate","candidate","committed"),
    "deliver_narration": ("publish","delivery","digest"),
    "review_narration": ("dispute","correction","acceptance"),
    "pending_decisions": ("reaction","roll gate","vote","pending","level up"),
    "open_decision": ("prompt","consent","reaction","clarification","vote","roll gate"),
    "seal_decision": ("seal replies","all responses","lock intent"),
    "resolve_decision": ("clarify","stale intent","unblock","resolve choice"),
    "respond_decision": ("exact words","intent","seat"),
    "open_threads": ("promise","hook","unresolved"),
    "use_draught": ("drink","potion","elixir","healing"),
    "recover_relic": ("resale","repurchase","buyback"),
    "status_card": ("muse","card","footer","status","hud"),
    "class_options": ("class","subclass","training","style","mastery","discipline","ki","rage","inspiration","companion","portent","technique"),
    "use_class_feature": ("class","subclass","ki","rage","inspiration","companion","portent","technique"),
    "regional_workshop": ("equipment","shop","trade","stock","relic","craft","alchemy"),
    "craft_item": ("forge","brew","alchemy","recharge","artifex","workshop"),
    "encounter_tactic": ("disarm_relic","counter_marvel", "counterplay", "tactic", "morale", "surrender"),
    "resolve_combat_action": ("attack", "strike", "shoot", "spell", "cantrip", "reaction", "combat magic", "relic", "volley"),
    "regional_magic": ("spellbook", "concentration", "spell slots"),
    "cast_regional_spell": ("cast", "spell", "ritual", "regional magic"),
    "use_regional_effect": ("sustain", "dispel", "spell", "regional magic"),
    "check_history": ("roll", "previous", "prior", "check", "investigation", "result", "chase"),
    "inspect_custody": ("claim", "already claimed", "possessions", "defeat", "remains"),
    "payment_history": ("fare", "passage", "paid", "purse", "balance", "coins", "bribe"),
    "record_npc": ("witness", "person"),
    "record_location": ("temple", "site"),
    "establish_office": ("temple", "jurisdiction"),
    "record_incident": ("witness", "crime"),
    "report_incident": ("witness", "complaint"),
    "local_inquiry": ("witness", "testimony", "jurisdiction", "relationship", "links"),
    "campaign_recall": ("testimony", "memory", "clue", "promise", "remember", "forgotten"),
    "record_narrative_beat": ("testimony", "memory", "clue", "promise", "remember"),
    "regional_evidence": ("source", "historical", "archaeology", "passage"),
    "regional_content": ("places", "destination", "sanctuary", "merchant", "stock", "provenance", "people", "culture", "community", "enchanted", "magic_item"),
    "travel_status": ("journey", "route", "duration", "travel encounter"),
    "resolve_travel_encounter": ("journey", "random encounter", "travel encounter", "roadside"),
}

EXAMPLE_KWARGS = {
    "local_inquiry": {"entity_id":"witness"},
    "record_claim": {"source":"host ruling"},
    "record_knowledge": {"acquired_via":"witnessed"},
    "open_decision": {"eligible_actor_ids":["actor-1"]},
    "respond_decision": {"actor_id":"actor-1"},
}

EXAMPLES = {
    "search_tools":["attack"],
    "describe_tool":["resolve_combat_action"],
    "turn_guide":["Who knows the prince is disguised?"],
    "record_claim":["alias","cover","The visitor sells oil."],
    "record_knowledge":["guard","alias","believes_false"],
    "open_decision":["gate","reaction","Raise the shield?"],
    "respond_decision":["gate",1,"I raise it."],
    "scene_brief": [["scribe","guide"]],
    "context_packet": ["party","resume",4000],
    "view_as": ["actor:PC_ID"],
    "changes_since": [0,"party"],
    "pending_decisions": ["host"],
    "roll_history": ["PC_ID",""],
    "delivery_history": ["party"],
    "check_history": ["PC_ID", "red jar"],
    "payment_history": ["PAYER_ID", "PAYEE_ID"],
    "record_narrative_beat": [{"beat_id": "clerk-visit", "description": "The visitor asked for news."}],
    "record_npc": ["witness", {"name": "Petosiris", "location_id": "alexandria_serapeum"}],
    "record_location": ["temple", {"name": "Serapeum"}],
    "visible_npc": ["NPC_ID"],
    "actor": ["PC_ID"], "receipt": ["TURN_KEY"], "creature_profile": ["cerastes"],
    "regional_evidence": ["aegyptus"],
    "local_inquiry": ["alexandria_serapeum"],
    "fauna_evidence": ["achaea"],
    "encounter": ["ENCOUNTER_KEY"], "regional_content": ["aegyptus", "creature"],
    "set_relationship": ["witness", "knows", "scribe"],
}
# Each entry names a precondition to check before submitting a request.
POLICIES = {
    "combat_context":"Private coherent encounter context. Candidate targets are not a guarantee; use revision and actual positions.",
    "resolve_combat_turn":"Submit as sole operation. Explicit current actor, round and bounded normal primitive operations, optional following NPCs. End only if live; stop at player choice or unresolved interrupt. Defense policy may authorize only declaring PC.",
    "resolve_pending_reaction":"Submit as sole operation, using exact pending key/defender and listed defense ID, take_opportunity, or decline. Hosted requires defender seal.",
    "resolve_hazard":"Established, reachable group hazard in active encounter; independent saves, conditional typed damage/condition, stable key. No fabricated dice.",
    "assess_danger": "Before roaming combat, preview the same key and options including player_ids. For named boss set boss=true. In a dungeon use dungeon_room approaches.",
    "generate_dungeon": "Reuse existing keys. For new hostile interiors pass all player_ids and place_type from dungeon_types, then enter_dungeon. Omit type_id when using place_type.",
    "resolve_check":"Use one check key per attempt. For a distinct repeat supply attempt_id and new_attempt_reason. For an explicit correction supply reroll_of and new_attempt_reason. Optional operation-level dice policy controls visibility and hide_dc.",
    "record_claim":"Specify source, audience and sensitivity. Use supersedes for a correction. Use record_knowledge for actual witnesses.",
    "record_knowledge":"Use one claim and actor per update. Supply acquired_via and optional cover_claim_id. A positive edge grants the actor access.",
    "scene_brief":"Host only. Use only each actor's perceived account and respect constraints.",
    "claim_provenance":"Host only. Includes hidden truth and sources.",
    "context_packet":"Use an explicit audience and character budget. Increase the budget if mandatory context overflows.",
    "roll_history":"Defaults to host. Use audience public for narration and pass a roll ID as query to recover a result.",
    "open_decision":"Supply eligible_actor_ids or eligible_seat_ids. Default blocks all mechanics until resolved.",
    "respond_decision":"Use the original decision base_revision and verbatim intent.",
    "seal_decision":"Collect exactly one response from each eligible participant before sealing.",
    "resolve_decision":"Resolve a sealed decision before its mechanics in one turn. For stale choices supply clarification alone, then ask again.",
    "draft_narration":"Use a previous committed receipt ID. Check audience and exact text before delivery.",
    "deliver_narration":"After actual delivery supply the saved candidate digest and channel.",
    "regional_evidence": "Read one region and year. Use claim_id for one passage. Only editorial review should set include_comparisons to true for later or undated sources.",
    "attune_item": "Quiet outside checkpoint. Use a fresh short rest to attune. Cursed bonds require removal.",
    "convert_coins": "Money changer outside combat and dungeons. Exact integral conversion only.",
    "sell_asset": "Sell owned gems or trade_goods at half their stored valuation outside combat and dungeons.",
    "inspect_custody": "Use claim_for with an exact NPC name or ID for prior claims or a local defeat key. Omit holder for current-scene stash IDs and lock status. Supply one holder for accessible inventory. Locked contents stay hidden.",
    "custody": "Establish access before confiscation, deposit, recovery or issue_quest_item. Stashes are local to a room.",
    "claim_named_possessions": "Outside combat and dungeons. Cite the actual local named actor defeat event and accessible possessions.",
    "pay_coins": "Quiet outdoors. Use transfer, bribe or passage between tracked purses. For an external cost use expense with null payee. For a grant use null payer and grant_coins. Supply a stable key, exact amount and reason.",
    "advancement": "Read remaining XP, next level, subclass options, ability points, spells and feature changes.",
    "resolve_scene": "Quiet scene. Use the original outcome ID and an authored discovery or milestone category.",
    "check_history": "Prior checks by acting PC and keywords. Read personal dice and XP separately from group outcome. Equal relevance sorts newest first by original commit. Missing committed_revision means undated. Follow next_cursor with cursor.",
    "resolve_check": "Outside combat. Use persisted skills for investigation, persuasion, disguise (deception), stealth, navigation (survival), saves, group checks or opposed chases.",
    "survival": "Record death_save, injury, stabilize, heal, capture or rescue. Supply reason and active encounter. Aid requires a reachable helper.",
    "wild_shape_forms": "List known regional forms. Use include_excluded for rejection reasons, level, CR and movement.",
    "wild_shape": "Spend a charge on a legal form. Supply active encounter_key. Moon level 10 can choose an aspect from wild_shape_forms.",
    "revert_shape": "Return to the underlying character. Costs a bonus action on the actor’s turn.",
    "recover_relic": "Repurchase a sold relic by exact instance_id from local resale stock.",
    "use_draught": "Use one owned healing draught outside combat. Event key, living character ID, item ID.",
    "status_card": "Explicit PC and verified audience. Owner is private. Party includes name, HP, temporary HP and AC only with permission. Choose html or text.",
    "class_options": "Use view decisions or ready for a short list, technique for one rule, or all for the full PC catalog.",
    "use_class_feature": "Read class_options first. For train, pass choice with one decision and selection. For combat supply encounter_key and distance_ft.",
    "regional_workshop": "Local stock, provenance and relic IDs. Give character_id to check qualified recipes and current project.",
    "craft_item": "Quiet workshop. Check regional_workshop first. Stable key, crafter, recipe and optional target_id. Spend time and materials once.",
    "regional_magic": "Read a player caster’s legal regional spells, costs, target kinds and active effects.",
    "cast_regional_spell": "Check regional_magic. Supply a stable key, public scene with id, kind, distance_ft and visible, plus any signature inputs and active encounter.",
    "use_regional_effect": "Resolve a trigger or end a saved cast by cast_id. Use a fresh stable event key for each trigger.",
    "adjudicate_effect": "Use only for an established hazard, recovery, ritual or unmodelled ability. Supply the active encounter and a stable event key.",
    "preview_character": "Pass one build object with ability_scores.method and ability_scores.base_scores. See options allocation for examples. No campaign write.",
    "confirm_character": "Use the approved preview and identical build at its observed revision.",
    "character_review": "Review legacy score discrepancies and spell conflicts before correction.",
    "correct_spells": "Quiet scene. Confirm a complete legal replacement list and reason. Never refunds slots.",
    "correct_ancestry": "Quiet outside checkpoint. Requires allocation evidence, explicit consent and reason.",
    "actor": "Only for a PC or generated mechanical actor ID. Narrative IDs from recall may have no sheet. Use the attributed fact for testimony.",
    "visible_npc": "Public appearance only. Never share full actor, encounter, build or motive.",
    "generate_named_npc": "Reuse the narrative key. Supply role, attire, legal equipment, spell and treasure constraints before narration. GM-only result.",
    "travel_status": "Read routes, access restrictions, elapsed time, active journey, chases and deadlines.",
    "travel": "Spend whole hours with established passage. For unlisted trips use route_id custom, mode and total_hours. Over 72 hours stop at the pending encounter.",
    "resolve_travel_encounter": "After a pending DM-chosen travel scene, record its ID, kind and public outcome. Leave combat or dungeon first. Resume travel with a fresh key.",
    "schedule_deadline": "Supply increasing after_hours and flag thresholds for a threat or deadline.",
    "establish_office": "Bind a recorded temple or civil officer to a local faction and location. Parent must share jurisdiction.",
    "record_incident": "Record a theft, assault or broken_seal with actual witnesses. No automatic report.",
    "report_incident": "Check local_inquiry with entity_id and office_id alone for direct testimony. Report once at the correct office. Do not open or narrate an unrequested account.",
    "local_inquiry": "GM only. For directed local NPC links use entity_id and exact relationship_type alone. A link grants no testimony. For a local incident, pass location_id positionally and the witness entity_id by keyword. Use campaign_recall for earlier party testimony. For eyewitness IDs alone pass incident_id and witnesses_only=true without entity_id. For attribution use entity_id, incident_id and source_only=true. Check testimony and report_sources independently. Omitting source_only with both IDs opens account text. For jurisdiction compare the office location.",
    "campaign_recall": "Search party facts by keywords or name. Empty query lists recent facts. On paginated keyword reads, fact_terms lists matching words across all party facts including correction history. It excludes identity hints. For older results repeat the same query with cursor=next_cursor and limit up to 10. Identity hints never grant knowledge.",
    "record_narrative_beat": "Use beat_id and description. For durable party knowledge add party_fact with kind, source, terms and optional supersedes. A beat never replaces a mechanical consequence or incident report.",
    "study_script": "Quiet study. Advance one script tier with a reason. Speaking does not grant literacy.",
    "record_inscription": "GM only. Register a visible clue, private translation and optional permitted reader IDs.",
    "record_local_reader": "Require a registered local NPC and independent training evidence. A title alone is insufficient.",
    "read_inscription": "Use the exact PC or local NPC registry ID. Check language, script, location and reader clearance before revealing a translation.",
    "record_npc": "Narrative witness or person. Supply stable ID and data.name. Does not create a combat actor.",
    "record_location": "Narrative temple or place. Supply stable ID and data.name. Does not move the party.",
    "set_extension": "Notes only. Cannot change HP, wealth or other mechanical fields.",
    "encounter_tactic": "Deploy positions, difficult terrain, cover and surprise before acting. Disarm a boss hand relic with disarm_relic in melee. Use counter_marvel with target_id and accessible=true after establishing its printed counter. Then move, dash, dodge, disengage, help, grapple, escape, shove, join, retreat, morale, surrender, concentrate, recurring_hazard or treat_venom. Opportunity policy is internal; use fast plans and resolve_pending_reaction for explicit player choice.",
    "finish_mechanical_encounter": "End friendly sparring or mutual disengagement without victory XP or surrender. Dungeon use retreats the party.",
    "claim_enemy_loot": "Defeated opponent, accessible remains and eligible recipient in the encounter.",
    "claim_dungeon_loot": "Accessible container and eligible recipient in the current dungeon.",
    "claim_container_loot": "Accessible outside container with stable claim ID.",
    "resolve_combat_action": "Current actor, legal action, target, distance and resources. For a volley pass additional_targets mapping up to two other enemy IDs to distances. For a declared reaction pass defense on the incoming hit attempt.",
    "advance_combat_turn": "Active encounter. Match current actor and round.",
    "start_dungeon_encounter": "Current dungeon room with an unresolved encounter.",
    "use_profile_option": "Spend a legendary, lair or untyped recharge option by zero-based index. Use applied once. Adjudicate text only when requires_dm_adjudication.",
    "start_regional_encounter": "Outside dungeon. Use current regional roster and actual party IDs.",
    "start_named_boss_encounter": "Outside dungeon. Supply eligible party and boss build.",
    "depart_character": "Quiet checkpoint. Preview destination and explicitly confirm retirement first.",
    "import_character": "Quiet checkpoint. Review passport and destination preview first.",
    "create_character": "Confirm culture, class, choices and ability_scores allocation with the player.",
    "apply_level_up": "Quiet checkpoint, earned threshold and explicit advancement choices.",
    "award_xp": "Eligible narrative, check or milestone reward. Never duplicate victory XP.",
    "dungeon_map": "GM only. Do not reveal undiscovered rooms.",
    "snapshot": "GM only. Contains private state. Never write it back.",
    "payment_history": "Before paying, check prior fares and PC balances by payer and payee ID. Use null for an external endpoint. Pass next_cursor as cursor with identical filters until exhausted. Restart on stale pages.",
    "receipt": "Private recovery only. Use original turn key after uncertain delivery. For public testimony use campaign_recall instead.",
    "regional_content": "Use item_query for ordinary stock. For magic_item pass magic_names as a list of exact names or IDs. For encounter figures including priests and oracles use creature. Pass creature_ids as a list of exact names or IDs. For item, patron, people, spell, creature, location (alias place) or magic_item add evidence_year=79 to include linked passages. Empty matches do not establish absence.",
    "compact": "Current actors, slots, current round action and bonus usage, and receipt summaries. Omit since_revision for a full refresh.",
    "validate_operations": "Check shape and deterministic prerequisites only. No dice or predicted outcomes.",
    "operations": "Search by method or intent. Empty query returns the full catalog.",
}
POLICIES["rest_party"] = "Quiet scene outside a dungeon. Specify kind by keyword. Short takes one hour, long takes eight. Omitting kind defaults to long. Omit player_ids for the active PC only or list unique IDs for everyone resting. Verify each skip reason."
for _name in ("buy_item", "sell_item"):
    POLICIES[_name] = "Quiet scene outside a dungeon. Check stock, funds or rest eligibility."
for _name in ("update_character_hp", "transfer_item", "equip_item"):
    POLICIES[_name] = "Quiet scene. Verify PC ownership and bounds. No combat overrides."
for _name in ("move_dungeon", "rest_dungeon", "leave_dungeon", "note_dungeon", "dungeon_room"):
    POLICIES[_name] = "Active dungeon. Verify current room and access before acting."


def signature(name, method):
    sig = inspect.signature(method)
    if name in FORWARDED:
        params = [p for p in sig.parameters.values() if p.kind != p.VAR_KEYWORD]
        for p in inspect.signature(FORWARDED[name]).parameters.values():
            if p.kind == p.KEYWORD_ONLY and not p.name.startswith("_") and p.name not in sig.parameters:
                params.append(p)
        sig = sig.replace(parameters=params)
    return sig


def describe(name, method, mode):
    sig = signature(name, method)
    params = []
    for p in sig.parameters.values():
        entry = {"name": p.name, "kind": p.kind.name.lower(),
                 "type": inspect.formatannotation(p.annotation).strip("'") if p.annotation != p.empty else "JSON",
                 "required": p.default == p.empty and p.kind != p.VAR_KEYWORD}
        if p.default != p.empty:
            entry["default"] = p.default
        params.append(entry)
    write = mode == "turn"
    item = dict(method=name, mode=mode, signature=name+str(sig), parameters=params,
                role="solo DM or sealed host connector" if write else "DM",
                effect="atomic campaign write" if write else "read only",
                requires=POLICIES.get(name, "Selected campaign and valid referenced IDs."),
                keys=[p["name"] for p in params if p["name"].endswith("_key")],
                returns=["turn_key", "revision", "results", "already_applied"] if write else ["result", "revision"],
                on_error="Read current state before reconsidering. Recover ambiguous writes with receipt." if write
                else "Check method arguments, campaign and IDs. Never guess absent records.")
    if name in INTENT_TERMS:
        item["intent_terms"] = list(INTENT_TERMS[name])
    if name in EXAMPLES:
        kwargs = EXAMPLE_KWARGS.get(name, {})
        sig.bind(*EXAMPLES[name], **kwargs)
        op = {"method": name, "args": EXAMPLES[name]}
        if kwargs:
            op["kwargs"] = kwargs
        item["example"] = {"turn_key":"demo-1","expected_revision":0,"operations":[op]} if write else op
    return item


def discover(manager, reads, query="", *, mode=None):
    if not isinstance(query, str) or mode not in (None, "read", "turn"):
        raise ValueError("Use a string query and read or turn mode")
    from dm_engine.tool_delivery import terms
    tokens = terms(query)
    entries = []
    for kind, methods in (("read", reads), ("turn", {k:getattr(manager,k) for k in manager._TURN_METHODS})):
        if mode and kind != mode:
            continue
        for name, fn in sorted(methods.items()):
            row = describe(name, fn, kind)
            searchable = " ".join((name, row["requires"], *row.get("intent_terms", ()))).casefold()
            if not query.strip() or name==query.casefold() or tokens & terms(searchable):
                entries.append(row)
    if tokens:
        # Exact IDs and complete intent phrases first. Keep partial matches
        # available for discovery and preserve stable order within each rank.
        def relevance(row):
            terms=[s.casefold() for s in row.get("intent_terms",())]
            name=row["method"]
            return (name==query.casefold(),query.casefold() in terms,
                    sum(t in name or any(t in s for s in terms) for t in tokens))
        entries.sort(key=relevance,reverse=True)
    return {"operations": entries, "fallback": "If no typed action fits, stop and explain the limitation. Narrative notes never grant mechanical effects."}


def validate_beat(beat):
    if not isinstance(beat, dict) or not all(isinstance(beat.get(k), str) and beat[k].strip()
                                             for k in ("beat_id", "description")):
        raise ValueError("Stable beat_id and description required")


def validate(manager, operations, *, expected_revision):
    if type(expected_revision) is not int or expected_revision != manager.active_campaign["revision"]:
        raise ValueError("Stale revision. Read current context.")
    if not isinstance(operations, list) or not 1 <= len(operations) <= 64:
        raise ValueError("Provide 1–64 operations")
    result = []
    for op in operations:
        if not isinstance(op, dict) or set(op) - {"method","args","kwargs","dice"}:
            raise ValueError("Invalid operation envelope")
        from dm_engine.dice_locks import policy
        policy(op.get("dice",{}))
        name = op.get("method")
        if not isinstance(name, str) or name not in manager._TURN_METHODS:
            raise ValueError(f"Unsupported turn operation: {name}")
        args, kwargs = op.get("args", []), op.get("kwargs", {})
        if not isinstance(args, list) or not isinstance(kwargs, dict):
            raise ValueError("Expected an args list and kwargs object")
        sig = signature(name, getattr(manager,name))
        bound = sig.bind(*args, **kwargs)
        if name == "resolve_combat_turn":
            if len(operations) != 1:
                raise ValueError("Combat plan must be the sole operation")
            from dm_engine.combat_orchestration import validate_plan
            validate_plan(manager, *args, **kwargs)
        if name == "resolve_pending_reaction" and len(operations) != 1:
            raise ValueError("Pending reaction must be the sole operation")
        if name == "rest_party":
            from dm_engine.survival import rest_participants
            rest_participants(manager.active_character_id, **bound.kwargs)
        if name == "record_narrative_beat":
            from dm_engine.campaign_recall import validate_public
            beat = bound.arguments["beat"]
            validate_beat(beat)
            history = manager.active_campaign.get("narrative_beats", [])
            if beat not in history:
                validate_public(beat, history)
        if name in ("record_npc", "record_location"):
            key, data = bound.args
            if not isinstance(key,str) or not key.strip() or not isinstance(data, dict) or not data.get("name"):
                raise ValueError("Provide a stable ID and data.name")
        if not result and name in ("buy_item","sell_item","rest_party","update_character_hp","equip_item","transfer_item"):
            manager._quiet(outside=name in ("buy_item","sell_item","rest_party"))
        result.append({"method":name, "checked":["allowlist","signature","revision"],
                       "requires":POLICIES.get(name), "unresolved":["state-dependent legality","random results","effects"]})
    return {"checks":result,"committed":False}


def compact(manager, *, actor_id=None, encounter_key=None, since_revision=None, turn_key=None):
    campaign = manager.active_campaign
    gs = campaign["game_state"]
    revision = campaign["revision"]
    encounters = gs.get("mechanical_encounters", {})
    if encounter_key is None:
        encounter_key = next((k for k,v in encounters.items() if v["state"]["status"]=="active"), None)
    out = {"revision": revision, "campaign_id":manager.active_campaign_id,
           "region":gs.get("current_region") or campaign["settings"].get("starting_region"),
           "active_character_id":manager.active_character_id, "pending":"choose an action"}
    if gs.get("journey") or gs.get("deadlines"):
        out.update(journey=deepcopy(gs.get("journey")),elapsed_hours=gs.get("elapsed_hours",0),
                   clock_stages={k:v["stage"] for k,v in gs.get("deadlines",{}).items()})
    sides, positions = {}, {}
    ids = [actor_id or manager.active_character_id] if actor_id or manager.active_character_id else []
    if encounter_key is not None:
        encounter = encounters[encounter_key]
        state = EncounterState.from_dict(deepcopy(encounter["state"]))
        sides = {member.character_id: member.side for member in state.combatants}
        positions = encounter.get("battlefield", {}).get("positions", {})
        current = state.current_combatant if state.status == "active" else None
        out.update(encounter_key=encounter_key, status=state.status, round=state.current_round,
                   current_actor=current.character_id if current else None,
                   pending="resolve current actor or advance turn" if current else "review outcome")
        ids = list(dict.fromkeys(ids + encounter["party_ids"] + encounter["enemy_ids"]))
    if not ids:
        out["pending"] = "select or create a character"
    director = EncounterDirector(deepcopy(campaign),manager.dm_engine_dir/"data")
    out["actors"] = {}
    actors = {aid: director.actor(aid) for aid in ids}
    for aid, a in actors.items():
        if encounter_key is not None and current and current.character_id == aid:
            key = f"{state.current_round}:{aid}"
            out["turn_usage"] = {
                "action": deepcopy(encounter["turn_usage"].get(key)),
                "bonus": deepcopy(encounter.get("bonus_usage", {}).get(key)),
                "weapon_limit": a.attacks_per_turn,
            }
        out["actors"][aid] = dict(name=a.name, hp_current=a.hp_current, hp_max=a.hp_max,
            temp_hp=a.temp_hp, ac=a.ac, form=a.profile.get("wild_shape"), actions=sorted(a.actions), spell_slots=a.spell_slots,
            conditions=sorted(a.conditions), is_dead=a.is_dead, is_stable=a.is_stable,
            death_saves=[a.death_save_successes,a.death_save_failures],captured_by=a.profile.get("captured_by"))
        if encounter_key and a.profile.get("combat_traits"):
            from dm_engine.creature_combat import attacks, broken, enabled
            rules = a.profile["combat_traits"]
            out["actors"][aid]["creature"] = dict(
                instinct=rules["instinct"], attacks=attacks(encounter,a),
                part=rules.get("part"), broken=broken(encounter,a), survives=rules.get("survives"),
                phase=rules.get("phase") if a.hp_current*2<=a.hp_max and enabled(encounter,a,"phase") else None,
                signature=rules.get("signature"), counter=rules.get("counter") or a.profile.get("narrator_only_abilities",{}).get("counterplay"))
        defenses = [k for k,v in a.actions.items() if v.get("resolution")=="reaction"]
        if defenses:
            out["actors"][aid]["reactions"] = sorted(defenses)
            out["actors"][aid]["actions"] = sorted(set(a.actions)-set(defenses))
            if encounter_key is not None:
                ledger=(encounter.get("battlefield") or {}).get("reactions",encounter.get("regional_reactions",{}))
                out["actors"][aid]["reaction_spent"]=ledger.get(aid)==state.current_round
                out["actors"][aid]["aegis"]=encounter.get("aegis",{}).get(aid)==state.current_round
        if aid in sides:
            out["actors"][aid]["side"] = sides[aid]
            if aid in positions:
                out["actors"][aid]["position_ft"] = positions[aid]
    if encounter_key is not None and current:
        effects = encounter.get("ongoing", {})
        out["ongoing"] = {}
        out["ongoing_more"] = len(effects) > 8
        for key in sorted(effects)[:8]:
            effect = effects[key]
            target = actors[effect["target"]]
            item = {k: effect[k] for k in ("target", "caster", "amount", "damage_type",
                                          "remaining", "boundary", "kind") if k in effect}
            item["defenses"] = [field for field in ("immunities", "resistances", "vulnerabilities")
                                if effect["damage_type"] in getattr(target, field)]
            out["ongoing"][key] = item
    receipts = campaign.get("turn_receipts",{})
    def summary(r):
        return dict(turn_key=r["turn_key"],revision=r["revision"],
                    methods=[op["method"] for op in r["operations"]])
    if turn_key is not None:
        out["receipt"] = summary(receipts[turn_key]) if turn_key in receipts else None
    if since_revision is not None:
        if type(since_revision) is not int:
            raise ValueError("Use an integer revision")
        changes = sorted((summary(r) for r in receipts.values() if r["revision"]>since_revision),
                         key=lambda r:r["revision"])
        if (0 <= since_revision <= revision and len(changes) == revision-since_revision
                and all(r["revision"] == i for i,r in enumerate(changes,since_revision+1))):
            out["changes"] = changes
    out["full_refresh"] = "changes" not in out
    if campaign.get("continuity",{}).get("decisions"):
        from dm_engine.continuity import Continuity
        out["pending_decisions"]=[r["decision_id"] for r in Continuity(deepcopy(campaign)).pending_decisions("host")]
    out["details"] = ["actor","encounter","receipt","character_sheet"]
    return out
