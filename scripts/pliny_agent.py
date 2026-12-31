#!/usr/bin/env python3
"""One request / one JSON response for shell-equipped DM agents.

Read a JSON object on stdin. Require an explicit campaign for every campaign
operation; only `turn` can mutate a pre-existing campaign. No eval, arbitrary
method dispatch, implicit latest campaign, background jobs, or raw save edits.
"""
from __future__ import annotations

import argparse
from functools import partial
from dataclasses import asdict, is_dataclass
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from campaign_mode_manager import CampaignModeManager


def emit(payload):
    # Encode before emitting any bytes. Enums in CombatEngine are str enums;
    # dataclass catalog rules are converted without exposing implementation objects.
    print(json.dumps(payload, ensure_ascii=False, allow_nan=False,
                     default=lambda obj: asdict(obj) if is_dataclass(obj) else _unsupported(obj)), flush=True)


def _unsupported(obj):
    raise TypeError(f"Unsupported result type {type(obj).__name__}")


def request_object():
    incoming = sys.stdin.read() if not sys.stdin.isatty() else ""
    value = json.loads(incoming) if incoming.strip() else {}
    if not isinstance(value, dict):
        raise ValueError("Request must be a JSON object")
    return value


def require_keys(value, *, allowed, required=()):
    extras = set(value) - set(allowed)
    missing = set(required) - set(value)
    if extras or missing:
        raise ValueError(f"Unexpected fields {sorted(extras)}; missing fields {sorted(missing)}; allowed fields {sorted(allowed)}")


def player_guide(manager):
    from dm_engine.player_guide import PlayerGuide
    campaign=manager.active_campaign or {}
    settings=campaign.get("settings",{})
    region=campaign.get("game_state",{}).get("current_region") or settings.get("starting_region")
    return PlayerGuide(manager.get_world_catalog(),manager.language_roster,
                       region_id=region,hybrids=settings.get("hybrid_species_enabled",True))


def do_read(manager, request):
    require_keys(request, allowed=("method", "args", "kwargs"), required=("method",))
    method = request["method"]
    if not isinstance(method, str):
        raise ValueError("Read method must be a string")
    args, kwargs = request.get("args", []), request.get("kwargs", {})
    if not isinstance(args, list) or not isinstance(kwargs, dict):
        raise ValueError("args must be a list; kwargs must be an object")
    handlers = read_handlers(manager)
    if method == "status":
        raise ValueError("Use scripts/pliny_agent.py status --campaign ID for the local save. "
                         "Only an enabled host checks player readiness with "
                         "scripts/pliny_multiplayer.py status --campaign ID.")
    if method not in handlers:
        raise ValueError(f"Unsupported read method: {method}")
    return handlers[method](*args, **kwargs)


def read_handlers(manager):
    from dm_engine.agent_operations import compact, discover, validate
    from dm_engine.muse import status_card
    # Bind only reviewed read APIs. Never use getattr(manager, method).
    catalog = manager.get_world_catalog()
    rules = manager.get_rules_data()
    from dm_engine.continuity import READS
    handlers = {
        **{name:getattr(manager,name) for name in READS},
        "preview_character": manager.preview_character,
        "character_review": manager.character_review,
        "snapshot": manager.get_campaign_snapshot,
        "characters": manager.list_characters,
        "character_sheet": manager.get_character_sheet,
        "status_card": partial(status_card, manager),
        "character_departure": manager.get_character_departure,
        "character_export": manager.export_character,
        "character_import_preview": manager.preview_character_import,
        "advancement": manager.advancement,
        "wild_shape_forms": manager.wild_shape_forms,
        "inspect_custody": manager.inspect_custody,
        "class_options": manager.class_options,
        "regional_workshop": manager.regional_workshop,
        "regional_magic": manager.regional_magic,
        "travel_status": manager.travel_status,
        "check_history": manager.check_history,
        "campaign_recall": manager.campaign_recall,
        "local_inquiry": manager.local_inquiry,
        "read_inscription": manager.read_inscription,
        "actor": manager.get_mechanical_actor,
        "visible_npc": manager.visible_npc,
        "encounter": manager.get_mechanical_encounter,
        "assess_danger": manager.assess_danger,
        "dungeon_types": manager.get_dungeon_types,
        "dungeon_map": manager.get_dungeon_map,
        "dungeon_room": manager.get_dungeon_room,
        "ids": catalog.ids,
        "lookup": catalog.lookup,
        "search": catalog.search,
        "regional_content": catalog.regional_content,
        "creature_profile": catalog.creature_profile,
        "regional_evidence": catalog.regional_evidence,
        "fauna_evidence": catalog.fauna_evidence,
        "suggest_creature": catalog.suggest_creature,
        "spell_rule": rules.get_spell,
        "item_rule": rules.get_item,
        "payment_history": manager.payment_history,
        "receipt": manager.get_turn_receipt,
    }
    def player_options(category, *, region_id=None, class_id=None, subclass_id=None,
                       level=1, option_id=None, ancestry_id=None, combat_only=False):
        return player_guide(manager).choices(category, region_id=region_id, class_id=class_id,
            subclass_id=subclass_id, level=level, option_id=option_id, ancestry_id=ancestry_id, combat_only=combat_only)

    handlers["player_options"] = player_options
    handlers["compact"] = partial(compact, manager)
    from dm_engine.combat_orchestration import combat_context
    handlers["combat_context"] = partial(combat_context, manager)
    handlers["validate_operations"] = partial(validate, manager)
    from dm_engine.tool_delivery import search_tools, describe_tool, turn_guide
    for fn in (search_tools, describe_tool, turn_guide):
        handlers[fn.__name__] = partial(fn, manager, handlers)
    handlers["operations"] = partial(discover, manager, handlers)
    return handlers


def run(cli):
    root = Path(cli.root).resolve() if cli.root else REPO
    if not (root / "campaigns/templates/campaign_template.json").is_file() or not (root / "data/world/regions.json").is_file():
        raise ValueError("Root must contain a Pliny toolkit checkout or isolated copy of its templates and data")
    request = request_object()
    if cli.command == "procedures":
        from dm_engine.procedures import procedures
        if cli.campaign:
            raise ValueError("Standalone procedures need no campaign")
        if request.get("directory") is True:
            from dm_engine.procedures import directory
            require_keys(request,allowed=("directory","mode"))
            return {"ok":True, "result":directory(request.get("mode"))}
        require_keys(request,allowed=("query","section","mode","surface","budget"))
        return {"ok":True,"result":procedures(**request)}
    if cli.command == "reply":
        from dm_engine.dm_reply import compose
        manager=None
        if cli.campaign:
            manager=CampaignModeManager(root)
            manager.enter_mode(cli.campaign, select=False)
        return {"ok":True,"result":compose(manager,**request)}
    manager = CampaignModeManager(root)
    if cli.command == "options" and cli.campaign is None:
        require_keys(request, allowed=("category","region_id","class_id","subclass_id","level","option_id","ancestry_id","compact","combat_only"), required=("category",))
        return {"ok": True, "result": player_guide(manager).choices(**request)}
    if cli.command in {"list", "create"}:
        if cli.campaign is not None:
            raise ValueError("--campaign is only for an existing campaign")
        if cli.command == "list":
            require_keys(request, allowed=())
            # Selection precedes permission to inspect any one campaign's private details.
            fields = ("campaign_id", "campaign_name", "created_date", "last_session_date",
                      "session_count", "character_count")
            return {"ok": True, "campaigns": [
                {key: row[key] for key in fields} for row in manager.list_campaigns()
            ]}
        require_keys(request, allowed=("campaign_name", "campaign_description", "starting_region", "master_seed"), required=("campaign_name",))
        if not isinstance(request["campaign_name"], str) or not request["campaign_name"].strip():
            raise ValueError("Campaign name must be nonempty")
        manager.create_campaign(**request)
        return {"ok": True, **manager.get_campaign_status()}
    if not cli.campaign:
        raise ValueError("Explicit --campaign ID required; use list first")
    # Select the exact campaign without changing any other agent's default UI campaign.
    manager.enter_mode(cli.campaign, select=False)
    if cli.command == "status":
        require_keys(request, allowed=())
        return {"ok": True, **manager.get_campaign_status()}
    if cli.command == "context":
        require_keys(request, allowed=("budget_tokens","query","guide","combat_context","include_forms"))
        if type(request.get("combat_context",False)) is not bool or type(request.get("include_forms",False)) is not bool or request.get("include_forms",False) and not request.get("combat_context",False):
            raise ValueError("Use boolean combat_context and optional include_forms")
        budget = request.get("budget_tokens", 4000)
        if type(budget) is not int or not 50 <= budget <= 50000:
            raise ValueError("budget_tokens must be an integer in 50..50000")
        result = manager.get_turn_context(budget_tokens=budget, query=request.get("query",""))
    elif cli.command == "options":
        require_keys(request, allowed=("category","region_id","class_id","subclass_id","level","option_id","ancestry_id","compact","combat_only"), required=("category",))
        result = player_guide(manager).choices(**request)
    elif cli.command == "read":
        result = do_read(manager, request)
    elif cli.command == "turn":
        require_keys(request, allowed=("turn_key", "expected_revision", "operations"), required=("turn_key", "expected_revision", "operations"))
        result = manager.apply_turn(**request)
    else:
        raise ValueError("Unknown command")
    # The manager's bound snapshot is the same one used for the result. A new
    # process may advance state after this point; a stale next turn is rejected.
    response = {"ok": True, "campaign_id": manager.active_campaign_id,
                "schema_version": manager.active_campaign["schema_version"],
                "revision": manager.active_campaign["revision"], "result": result}
    if cli.command == "context":
        from dm_engine.tool_delivery import cues
        response["tools"] = {"search":"search_tools","detail":"describe_tool","plan":"turn_guide",
                             "check_first":cues(manager.active_campaign)}
        if "guide" in request:
            guide = request["guide"]
            if not isinstance(guide, dict):
                raise ValueError("Supply guide as an object")
            require_keys(guide, allowed=("audience", "cast_ids", "intent", "surface", "procedure_budget","section"))
            response["guide"] = read_handlers(manager)["turn_guide"](
                guide.get("intent", request.get("query","")),
                audience=guide.get("audience","party"), cast_ids=guide.get("cast_ids"),
                surface=guide.get("surface","chat"),procedure_budget=guide.get("procedure_budget"),
                section=guide.get("section"))
            if response["guide"]["revision"] != response["revision"]:
                raise ValueError("Campaign changed during context assembly. Refresh.")
        if request.get("combat_context"):
            from dm_engine.combat_orchestration import combat_context, live_encounter
            if live_encounter(manager.active_campaign)[0] is not None:
                view = combat_context(manager, include_forms=request.get("include_forms", False))
                if view["revision"] != response["revision"]:
                    raise ValueError("Campaign changed during context assembly. Refresh.")
                response["combat_context"] = view
        # Host routing only. Keep secret payloads and player replies out of the hint.
        log = manager.active_campaign.get("continuity", {})
        pending = sum(d["resolved_revision"] is None for d in log.get("decisions", {}).values())
        if pending or log.get("claims") or log.get("candidates"):
            response["continuity"] = {
                "pending_count": pending,
                "before_action": "pending_decisions" if pending else "view_as",
                "before_dialogue": "scene_brief",
                "on_resume": "context_packet",
            }
    return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("reply", "procedures", "list", "create", "status", "context", "read", "turn", "options"))
    parser.add_argument("--campaign", help="Exact campaign ID, not its display name")
    parser.add_argument("--root", help="Optional explicit engine data/template root (use a disposable root for tests)")
    cli = parser.parse_args()
    try:
        emit(run(cli))
        return 0
    except Exception as error:
        emit({"ok": False, "error_type": type(error).__name__, "error": str(error)})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
