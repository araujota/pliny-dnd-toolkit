"""One-way explicit import of the old SQLite runtime into a JSON campaign.

Never edits source DB. Read a consistent SQLite backup using a read-only
connection (including committed WAL state). No live dual writer or automatic
rule conversion; imported rules version remains as-is. Existing target files
are never overwritten.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import hashlib
from copy import deepcopy
from contextlib import closing
from dm_engine.world_catalog import WorldCatalog
from dm_engine.events import EventStore
from dm_engine.persistence import CampaignStore
from dm_engine.campaign_repository import CampaignRepository, json_copy


def import_sqlite_campaign(source, source_campaign_id, target_dir, *, starting_region, active_character_id=None):
    source=Path(source).resolve();target_dir=Path(target_dir)
    if not source.is_file():raise ValueError("SQLite source not found")
    if starting_region not in WorldCatalog().ids("region"):raise ValueError("Unknown import starting region")
    with TemporaryDirectory() as td:
        path=Path(td)/"consistent.sqlite"
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as original, closing(sqlite3.connect(path)) as dest:
            original.backup(dest)
        with EventStore(path) as events, CampaignStore(path,events) as store:
            old=store.load_campaign(source_campaign_id)
            if old is None:raise ValueError("Source campaign not found")
            snapshot=json_copy(old.to_dict());watermark=events.get_latest_event_id(source_campaign_id)
            legacy_events=[json_copy(vars(e)) for e in events.get_events(source_campaign_id)]
    # Stable import identity, independent of source file name. Idempotent on
    # identical source snapshot; refuse a second incompatible import.
    digest=hashlib.sha256(__import__('json').dumps(snapshot,sort_keys=True).encode()).hexdigest()
    key="campaign_import_"+hashlib.blake2b(source_campaign_id.encode(),digest_size=12).hexdigest()
    repo=CampaignRepository(target_dir/(key+".json"))
    if repo.path.exists():
        data=repo.read()
        if data.get("migration",{}).get("source_snapshot_digest")==digest:return data
        raise ValueError("Source state differs from prior import; choose reconciliation, not overwrite")
    roster=[];npcs={}
    for id,actor in snapshot["characters"].items():
        if actor["character_type"]=="pc":
            row={"character_id":id,"character_name":actor["name"],"character_class":actor.get("class_id"),"character_race":actor.get("race_id"),"character_level":actor.get("level",1),"character_subclass":actor.get("subclass_id"),
                 "ability_scores":actor["ability_scores"],"equipment":actor["equipment"],"spells":actor["known_spells"],"languages":actor["languages"],"character_background":None,"character_alignment":None,"status":"active","created_date":actor["created_at"],"last_played_date":actor["updated_at"]}
            for field in ("hp_current","hp_max","temp_hp","ac","spell_slots","conditions","inventory","hit_dice_current","hit_dice_max","location_id","death_save_successes","death_save_failures","is_dead","is_stable"):
                row[field]=deepcopy(actor[field])
            # Non-overlapping legacy metadata only; no duplicate live sheet.
            row["legacy_metadata"]={k:deepcopy(actor[k]) for k in ("speed","personality","secrets","relationships","profile","features","resistances","vulnerabilities","immunities")}
            roster.append(row)
        else:
            actor["campaign_id"]=key;actor.setdefault("profile",{}).setdefault("kind","legacy_import");npcs[id]=actor
    ids=[r["character_id"] for r in roster]
    if active_character_id is not None and active_character_id not in ids:raise ValueError("Active PC not present in import")
    active=active_character_id or (ids[0] if ids else None)
    # Archived event records are audit history, not another replay/write owner.
    data={"schema_version":1,"revision":0,"campaign_id":key,"campaign_name":old.name,"campaign_description":"Imported legacy SQLite campaign", "created_date":old.game_time,"last_session_date":old.game_time,"current_session":None,"campaign_mode":"pliny_historical_campaign",
        "settings":{"rules_version":old.rules_version,"starting_region":starting_region,"era":"flavian_dynasty","starting_date":"79 CE","hybrid_species_enabled":True},
        "characters":{"roster":roster,"active_character_id":active,"retired_characters":[]},
        "game_state":{"master_seed":old.master_seed,"session_count":0,"current_region":starting_region,"game_time":{"legacy_timestamp":old.game_time,"day_of_week":None,"hour":None,"season":None},"world_flags":snapshot["world_flags"],"mechanical_npcs":npcs},
        "story":{"current_arc":None,"active_plot_hooks":[],"completed_plot_hooks":[],"npc_relationships":[],"faction_reputation":[],"quests":list(snapshot["quests"].values())},"locations":snapshot["locations"],"items":snapshot["items"],"notes":{},"session_history":[],
        "migration":{"source":"legacy_sqlite","source_campaign_id":source_campaign_id,"source_snapshot_digest":digest,"source_event_watermark":watermark,"rules_conversion_required":old.rules_version!="2.0.0-pliny","legacy_events":legacy_events}}
    return repo.create(data)
