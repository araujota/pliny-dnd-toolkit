"""Versioned, detached character passports; campaigns remain the live authority.

A passport is a trusted GM artifact, not an authentication token. Its digest
detects corruption, not malicious editing. Copy and destination-bound departure
are distinct; no operation locks two campaign files or writes them together.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json

from dm_engine.actor_factory import ABILITIES
from dm_engine.campaign_progression import initialize_xp
from dm_engine.campaign_repository import StateConflict, json_copy
from dm_engine.economy import COIN_RATES

FORMAT = "pliny-character"
VERSION = 1
RULES = "2.0.0-pliny"

# Character-specific history is carried as history, never as live world state.
# Unknown old fields are preserved inertly rather than automatically activated.
PORTABLE = frozenset({
    "character_name", "character_class", "character_race", "character_level",
    "character_subclass", "character_background", "character_alignment",
    "player_name", "created_date", "last_played_date", "status", "ability_scores",
    "class_base_id", "class_display_name", "humor_dominance", "elemental_affinity",
    "patron_id", "skills", "languages", "equipment", "spells", "features_traits",
    "backstory", "personality_traits", "ideals_...ions", "ideals", "bonds", "flaws",
    "achievements", "xp_tracker", "hp_current", "hp_max", "hit_dice_current",
    "hit_dice_max", "spell_slots", "conditions", "temp_hp", "ac", "inventory",
    "wealth", "is_dead", "is_stable", "death_save_successes", "death_save_failures",
    "damage_history", "shape_uses_spent", "training",
})
LOCAL_HISTORY = frozenset({"campaign_history", "relationships", "location_id", "combat_runtime"})
INTERNAL = frozenset({"character_id", "portability", "prior_campaign_history", "combat_state",
                     "xp_total", "experience_points", "xp"})


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def identifier(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError(f"Valid {label} required")
    return value


def integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Invalid {label}")
    return value


def lineage(campaign_id, row):
    origin = row.get("portability", {}).get("origin")
    if origin is None:
        origin = {"campaign_id": campaign_id, "character_id": row["character_id"]}
    if not isinstance(origin, dict) or set(origin) != {"campaign_id", "character_id"}:
        raise ValueError("Invalid character origin")
    for k, v in origin.items():
        identifier(v, k)
    return deepcopy(origin)


def check_checkpoint(campaign, character_id=None):
    gs = campaign.get("game_state", {})
    if gs.get("active_dungeon"):
        raise ValueError("Leave the active dungeon before character portability")
    for encounter in gs.get("mechanical_encounters", {}).values():
        status = encounter["state"]["status"]
        if status == "active" or (status == "suspended" and
             (character_id is None or character_id in encounter["party_ids"])):
            raise ValueError("Resolve active or suspended combat before character portability")


def entry_id(entry, key):
    result = entry if isinstance(entry, str) else entry.get(key) if isinstance(entry, dict) else None
    return identifier(result, key)


def validate_wealth(wealth):
    """Check portable assets and materialize absent legacy lists on a detached sheet."""
    if not isinstance(wealth, dict) or not isinstance(wealth.get("coins"), dict):
        raise ValueError("Invalid wealth")
    for coin, amount in wealth["coins"].items():
        if coin not in COIN_RATES:
            raise ValueError("Unknown coin denomination. Use as, sestertius, denarius or aureus")
        integer(amount, 0, 2**53-1, "coin amount")
    for field, key in (("gems", "gem_id"), ("trade_goods", "item_id")):
        if not isinstance(wealth.setdefault(field, []), list):
            raise ValueError("Invalid wealth list")
        for value in wealth[field]:
            if not isinstance(value, dict):
                raise ValueError("Invalid wealth entry")
            entry_id(value, key)
            integer(value.get("quantity"), 1, 2**53-1, "wealth quantity")
            integer(value.get("value_cp"), 0, 2**53-1, "wealth value")


def validate_sheet(row, factory, campaign, *, allow_custom_culture=False):
    """Validate, materialize genuinely absent old runtime fields, never reroll."""
    if campaign.get("settings", {}).get("rules_version", RULES) != RULES:
        raise ValueError("Character passports require Pliny rules; convert legacy rules explicitly")
    world = factory.world
    for key in ("character_name", "character_class", "character_race", "character_id"):
        identifier(row.get(key), key)
    if row.get("wild_shape"):
        raise ValueError("Revert before transporting a character")
    integer(row.get("shape_uses_spent",0),0,2,"spent transformations")
    level = integer(row.get("character_level"), 1, 20, "character level")
    stats = row.get("ability_scores")
    if not isinstance(stats, dict) or set(stats) != set(ABILITIES):
        raise ValueError("Passport requires all six ability scores")
    for stat, value in stats.items():
        integer(value, 1, 30, stat)
    race = row["character_race"]
    if race in world.ids("hybrid"):
        if not campaign["settings"].get("hybrid_species_enabled", True):
            raise ValueError("Destination campaign disables hybrid species")
    elif race not in world.ids("people") and not allow_custom_culture:
        raise ValueError("Unknown culture; explicit custom culture approval required")
    if row.get("patron_id") is not None:
        world.lookup("patron", row["patron_id"])
    item_ids, magic_ids = set(world.ids("item")), set(world.ids("magic_item"))
    from dm_engine.rewards import generated,validate
    for item in row.get("inventory",[]) if isinstance(row.get("inventory"),list) else []:
        if isinstance(item,dict) and generated(item.get("item_id")):
            validate(world,item)
            if item["item_id"] in magic_ids: raise ValueError("Duplicate prize")
            magic_ids.add(item["item_id"])
    for key in ("equipment", "spells", "languages"):
        if not isinstance(row.setdefault(key, []), list):
            raise ValueError(f"Invalid {key} list")
    equipment = [entry_id(x, "item_id") for x in row["equipment"]]
    if any(i not in item_ids | magic_ids for i in equipment):
        raise ValueError("Unknown equipped item; reconcile the legacy sheet first")
    if "inventory" not in row:
        # Legacy sheets stored only their starting equipment. No invented
        # items: these entries already represent ownership on the old sheet.
        row["inventory"] = [{"item_id": i, "quantity": 1} for i in dict.fromkeys(equipment)]
    if not isinstance(row["inventory"], list):
        raise ValueError("Invalid inventory")
    owned = set()
    for item in row["inventory"]:
        if not isinstance(item, dict) or entry_id(item, "item_id") not in item_ids | magic_ids:
            raise ValueError("Unknown or invalid inventory item; reconcile the legacy sheet first")
        integer(item.get("quantity"), 1, 2**53-1, "item quantity")
        owned.add(item["item_id"])
    if any(generated(k) for k in equipment):
        from dm_engine.workshops import check_hands
        check_hands(world,equipment)
        bonded={x["item_id"] for x in row["inventory"] if x.get("attuned") and not x.get("owner_id")}
        if len(bonded)>3 or any(generated(k) and k not in bonded for k in equipment):
            raise ValueError("Invalid transported bonds")
    if set(equipment) - owned:
        raise ValueError("Equipped item missing from inventory; reconcile before export")
    for language in row["languages"]:
        world.lookup("language", entry_id(language, "language_id"))
    wealth = row.setdefault("wealth", {"coins": {}, "gems": [], "trade_goods": []})
    validate_wealth(wealth)
    # A quiet checkpoint must not carry temporary encounter-bound conditions
    # or timers into another world. Persistent, unbound conditions survive.
    conditions = row.setdefault("conditions", {})
    if isinstance(conditions, list) and all(isinstance(c, str) for c in conditions):
        conditions = row["conditions"] = {c: {} for c in conditions}
    if not isinstance(conditions, dict) or any(not isinstance(v, dict) for v in conditions.values()):
        raise ValueError("Invalid conditions")
    if any(any(k in v for k in ("encounter_id", "expiry_round", "expiry_time")) for v in conditions.values()):
        raise ValueError("Resolve encounter/time-bound conditions before exporting")
    if row.get("status", "active") != "active":
        raise ValueError("Only active roster characters can be exported")
    # If the old sheet has an explicitly saved total, never replace it with
    # the new-character level threshold.
    tracker = initialize_xp(row)
    if not isinstance(tracker.get("history"), list):
        raise ValueError("Invalid XP history")
    region = campaign["game_state"].get("current_region") or campaign["settings"]["starting_region"]
    actor = factory.player(campaign["campaign_id"], row, region)
    # The projection may normalize int-like values or clamp slots; reject any
    # explicit invalid values instead of silently repairing or granting slots.
    for key, actual, maximum in (
        ("hp_current", actor.hp_current, actor.hp_max),
        ("hp_max", actor.hp_max, 2**31-1),
        ("hit_dice_current", actor.hit_dice_current, level),
        ("hit_dice_max", level, level),
        ("temp_hp", actor.temp_hp, 2**31-1),
    ):
        if key in row:
            integer(row[key], 1 if key in ("hp_max", "hit_dice_max") else 0, maximum, key)
            if row[key] != actual:
                raise ValueError(f"Saved {key} disagrees with mechanical projection")
        else:
            row[key] = actual
    if "spell_slots" in row:
        saved = row["spell_slots"]
        if not isinstance(saved, dict):
            raise ValueError("Invalid spell slots")
        for k, value in saved.items():
            if not isinstance(k, str) or k not in {str(i) for i in actor.spell_slots}:
                raise ValueError("Slot level unavailable to this build")
            current, cap = actor.spell_slots[int(k)]
            if isinstance(value, list):
                if len(value) != 2 or any(type(v) is not int for v in value) or value != [current, cap]:
                    raise ValueError("Saved spell slots disagree with class capacity")
            elif type(value) is not int or value != current:
                raise ValueError("Invalid legacy spell slot count")
    row["spell_slots"] = {str(k): list(v) for k, v in actor.spell_slots.items()}
    # Check that every learned spell actually survives the mechanical adapter,
    # including historical base-ID aliases; never silently drop an unknown one.
    for entry in row["spells"]:
        sid = entry_id(entry, "spell_id")
        if sid not in actor.known_spells and not any(world.lookup("spell", k).get("base_id") == sid for k in actor.known_spells):
            raise ValueError(f"Spell {sid!r} unavailable to this build")
    for key in ("is_dead", "is_stable"):
        if key in row and type(row[key]) is not bool:
            raise ValueError(f"Invalid {key}")
    for key in ("death_save_successes", "death_save_failures"):
        if key in row:
            integer(row[key], 0, 3, key)
    # Explicit legacy AC may be meaningful. No change to authored gear or AC.
    if "ac" in row:
        integer(row["ac"], 0, 100, "AC")
    return row


def export_character(campaign, row, factory, *, mode="copy", destination_id=None):
    check_checkpoint(campaign, row["character_id"])
    if row.get("wild_shape"):
        raise ValueError("Revert before exporting a transformed character")
    if row.get("captured_by"):
        raise ValueError("Rescue the character before departure")
    if row.get("combat_runtime", {}).get("temp_hp_effect"):
        raise ValueError("Resolve temporary combat effects before exporting")
    if campaign.get("settings", {}).get("rules_version", RULES) != RULES:
        raise ValueError("Character passports require Pliny rules")
    if mode == "transfer":
        identifier(destination_id, "destination campaign ID")
        if destination_id == campaign["campaign_id"]:
            raise ValueError("Source and destination must be different campaigns")
    elif mode != "copy" or destination_id is not None:
        raise ValueError("Invalid passport mode")
    source_id = row["character_id"]
    sheet = {k: deepcopy(v) for k, v in row.items() if k in PORTABLE}
    sheet["character_id"] = source_id
    # Recover legacy XP aliases before projecting without those aliases.
    xp_source = deepcopy(row)
    sheet["xp_tracker"] = initialize_xp(xp_source)
    validate_sheet(sheet, factory, campaign, allow_custom_culture=True)
    history = deepcopy(row.get("prior_campaign_history", []))
    if not isinstance(history, list):
        raise ValueError("Invalid prior campaign history")
    history.append({
        "prior_import": deepcopy(row.get("portability")),
        "campaign_id": campaign["campaign_id"],
        "character_id": source_id,
        "revision": campaign["revision"],
        "character_history": {k: deepcopy(row[k]) for k in LOCAL_HISTORY if k in row},
        "legacy_metadata": {k: deepcopy(v) for k, v in row.items()
                            if k not in PORTABLE | LOCAL_HISTORY | INTERNAL},
        "allocation_audit": deepcopy(campaign.get("ability_score_allocation", {}).get(source_id)),
    })
    payload = {
        "format": FORMAT, "version": VERSION, "rules_version": RULES,
        "origin": lineage(campaign["campaign_id"], row),
        "source": {"campaign_id": campaign["campaign_id"], "character_id": source_id,
                   "revision": campaign["revision"]},
        "mode": mode, "destination_campaign_id": destination_id,
        "sheet": sheet, "prior_campaign_history": history,
    }
    return {**payload, "digest": digest(payload)}


def verify_packet(packet):
    if not isinstance(packet, dict) or set(packet) != {
        "format", "version", "rules_version", "origin", "source", "mode",
        "destination_campaign_id", "sheet", "prior_campaign_history", "digest"
    }:
        raise ValueError("Invalid character passport envelope")
    if packet["format"] != FORMAT or type(packet["version"]) is not int or packet["version"] != VERSION or packet["rules_version"] != RULES:
        raise ValueError("Unsupported passport or rules version")
    if packet["digest"] != digest({k: v for k, v in packet.items() if k != "digest"}):
        raise StateConflict("Character passport checksum mismatch")
    origin, source = packet["origin"], packet["source"]
    if not isinstance(origin, dict) or set(origin) != {"campaign_id", "character_id"} or not isinstance(source, dict) or set(source) != {"campaign_id", "character_id", "revision"}:
        raise ValueError("Invalid passport provenance")
    for item in (origin, source):
        identifier(item["campaign_id"], "campaign ID")
        identifier(item["character_id"], "character ID")
    integer(source["revision"], 0, 2**53-1, "source revision")
    if (not isinstance(packet["sheet"], dict) or set(packet["sheet"]) - (PORTABLE | {"character_id"})
            or packet["sheet"].get("character_id") != source["character_id"]
            or not isinstance(packet["prior_campaign_history"], list)
            or not packet["prior_campaign_history"]
            or any(not isinstance(h, dict) for h in packet["prior_campaign_history"])):
        raise ValueError("Invalid portable character sheet or history")
    if packet["mode"] == "copy":
        if packet["destination_campaign_id"] is not None:
            raise ValueError("Copy passports are not destination-bound")
    elif packet["mode"] == "transfer":
        identifier(packet["destination_campaign_id"], "destination campaign ID")
    else:
        raise ValueError("Unknown character passport mode")
    return json_copy(packet)


def prepare_import(campaign, factory, packet, *, allow_custom_culture=False):
    packet = verify_packet(packet)
    if type(allow_custom_culture) is not bool:
        raise ValueError("Custom culture approval must be explicit")
    cid = campaign["campaign_id"]
    if packet["source"]["campaign_id"] == cid:
        raise ValueError("Cannot import a passport into its source campaign")
    if packet["mode"] == "transfer" and packet["destination_campaign_id"] != cid:
        raise ValueError("Transfer was issued for a different destination")
    check_checkpoint(campaign)
    if campaign.get("settings", {}).get("rules_version", RULES) != RULES:
        raise ValueError("Destination rules version is incompatible")
    # One active instance of a lineage per campaign; historical retired copies
    # remain available for audit. A later transfer back gets a new local ID.
    if any(lineage(cid, row) == packet["origin"] for row in campaign["characters"]["roster"]):
        raise StateConflict("This character lineage is already active in the destination")
    row = deepcopy(packet["sheet"])
    validate_sheet(row, factory, campaign, allow_custom_culture=allow_custom_culture)
    if row != packet["sheet"]:
        raise ValueError("Passport does not contain a canonical complete sheet; re-export from the source")
    new_id = "char_portable_" + digest([cid, packet["digest"]])[:32]
    existing = campaign["characters"]["roster"] + campaign["characters"].get("retired_characters", [])
    if any(isinstance(r, dict) and r.get("character_id") == new_id for r in existing):
        raise StateConflict("Character import ID already exists")
    row["character_id"] = new_id
    row["xp_tracker"]["character_id"] = new_id
    row["location_id"] = None
    row["campaign_history"] = []
    row["relationships"] = []
    row["prior_campaign_history"] = deepcopy(packet["prior_campaign_history"])
    row["portability"] = {"origin": deepcopy(packet["origin"]), "source": deepcopy(packet["source"]),
                          "digest": packet["digest"], "mode": packet["mode"]}
    return row


def stamp_import(row):
    row["last_played_date"] = datetime.now(timezone.utc).isoformat()
    return row
