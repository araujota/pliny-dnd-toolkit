#!/usr/bin/env python3
"""One request / one JSON response for shell-equipped DM agents.

Read a JSON object on stdin. Require an explicit campaign for every campaign
operation; only `turn` can mutate a pre-existing campaign. No eval, arbitrary
method dispatch, implicit latest campaign, background jobs, or raw save edits.
"""
from __future__ import annotations

import argparse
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
        raise ValueError(f"Unexpected fields {sorted(extras)}; missing fields {sorted(missing)}")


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
    # Bind only reviewed read APIs. Never use getattr(manager, method).
    catalog = manager.get_world_catalog()
    rules = manager.get_rules_data()
    handlers = {
        "snapshot": manager.get_campaign_snapshot,
        "characters": manager.list_characters,
        "character_sheet": manager.get_character_sheet,
        "character_departure": manager.get_character_departure,
        "character_export": manager.export_character,
        "character_import_preview": manager.preview_character_import,
        "actor": manager.get_mechanical_actor,
        "encounter": manager.get_mechanical_encounter,
        "dungeon_types": manager.get_dungeon_types,
        "dungeon_map": manager.get_dungeon_map,
        "dungeon_room": manager.get_dungeon_room,
        "ids": catalog.ids,
        "lookup": catalog.lookup,
        "search": catalog.search,
        "regional_content": catalog.regional_content,
        "creature_profile": catalog.creature_profile,
        "suggest_creature": catalog.suggest_creature,
        "spell_rule": rules.get_spell,
        "item_rule": rules.get_item,
        "receipt": manager.get_turn_receipt,
    }
    if method == "player_options":
        return player_guide(manager).choices(*args, **kwargs)
    if method not in handlers:
        raise ValueError(f"Unsupported read method: {method}")
    return handlers[method](*args, **kwargs)


def run(cli):
    root = Path(cli.root).resolve() if cli.root else REPO
    if not (root / "campaigns/templates/campaign_template.json").is_file() or not (root / "data/world/regions.json").is_file():
        raise ValueError("Root must contain a Pliny toolkit checkout or isolated copy of its templates and data")
    request = request_object()
    manager = CampaignModeManager(root)
    if cli.command == "options" and cli.campaign is None:
        require_keys(request, allowed=("category","region_id","class_id","subclass_id","level","option_id","ancestry_id"), required=("category",))
        return {"ok": True, "result": player_guide(manager).choices(**request)}
    if cli.command in {"list", "create"}:
        if cli.campaign is not None:
            raise ValueError("--campaign is only for an existing campaign")
        if cli.command == "list":
            require_keys(request, allowed=())
            return {"ok": True, "campaigns": manager.list_campaigns()}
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
        require_keys(request, allowed=("budget_tokens",))
        budget = request.get("budget_tokens", 4000)
        if type(budget) is not int or not 50 <= budget <= 50000:
            raise ValueError("budget_tokens must be an integer in 50..50000")
        result = manager.get_turn_context(budget_tokens=budget)
    elif cli.command == "options":
        require_keys(request, allowed=("category","region_id","class_id","subclass_id","level","option_id","ancestry_id"), required=("category",))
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
    return {"ok": True, "campaign_id": manager.active_campaign_id,
            "schema_version": manager.active_campaign["schema_version"],
            "revision": manager.active_campaign["revision"], "result": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("list", "create", "status", "context", "read", "turn", "options"))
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
