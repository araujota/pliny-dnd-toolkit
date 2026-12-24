"""Portable PC contracts, including live agent command/receipt play."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from dm_engine.character_portability import digest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "scripts/pliny_agent.py"
ABILITIES = ("strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma")
ALLOC = {"method": "standard_array", "base_scores": dict(zip(ABILITIES, (8, 12, 14, 15, 13, 10)))}


@pytest.fixture
def root(tmp_path):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "campaigns/templates", tmp_path / "campaigns/templates")
    return tmp_path


def new(root, name, **kwargs):
    m = CampaignModeManager(root)
    m.create_campaign(name, master_seed=85, **kwargs)
    return m


def reopen(m):
    n = CampaignModeManager(m.dm_engine_dir)
    n.enter_mode(m.active_campaign_id, select=False)
    return n


def wizard(m, **kwargs):
    return m.create_character("Apprentice", "rerum_investigator", "romani",
                              ability_scores=ALLOC, spells=["ictus_invisibilia"],
                              equipment=["gladius"], **kwargs)


def turn(manager, key, method, *args, **kwargs):
    return manager.apply_turn(key, manager.get_campaign_snapshot()["revision"],
                              [{"method": method, "args": list(args), "kwargs": kwargs}])["results"][0]


def redigest(packet):
    packet["digest"] = digest({k: v for k, v in packet.items() if k != "digest"})
    return packet


def call(root, cmd, body=None, campaign=None, *, ok=True):
    args = [sys.executable, str(BRIDGE), cmd, "--root", str(root)]
    if campaign:
        args += ["--campaign", campaign]
    p = subprocess.run(args, input=json.dumps(body or {}), text=True, capture_output=True,
                       cwd=root.parent, timeout=45)
    result = json.loads(p.stdout)
    assert result["ok"] is ok and p.returncode == (0 if ok else 1), (p.stdout, p.stderr)
    return result


def test_live_agent_copy_victory_level_and_second_campaign(root, tmp_path):
    """Actual play through the same JSON bridge Hermes uses, fresh process per call."""
    src = call(root, "create", {"campaign_name": "Italia", "starting_region": "italia", "master_seed": 85})["campaign_id"]
    dest = call(root, "create", {"campaign_name": "Aegyptus", "starting_region": "aegyptus", "master_seed": 79})["campaign_id"]

    def read(cid, method, *args, **kwargs):
        return call(root, "read", {"method": method, "args": list(args), "kwargs": kwargs}, cid)["result"]

    def play(cid, key, method, *args, **kwargs):
        rev = call(root, "status", campaign=cid)["revision"]
        req = {"turn_key": key, "expected_revision": rev,
               "operations": [{"method": method, "args": list(args), "kwargs": kwargs}]}
        response = call(root, "turn", req, cid)
        replay = call(root, "turn", req, cid)
        assert response["revision"] == rev + 1 == replay["revision"]
        assert replay["result"]["already_applied"]
        return response["result"]["results"][0]

    pc = play(src, "pc", "create_character", character_name="Apprentice",
              character_class="rerum_investigator", character_race="romani",
              ability_scores=ALLOC, spells=["ictus_invisibilia"], equipment=["gladius"])
    pid = pc["character_id"]
    play(src, "clue", "award_xp", "clue", 275, "Found the scribe")
    play(src, "history", "record_npc", "scribe", {"name": "Petosiris", "status": "active"})
    play(src, "flag", "set_world_flag", "old_secret", True)
    play(src, "fight", "start_regional_encounter", "wolf",
         player_ids=[pid], creature_specs=[{"creature_id": "wolf", "rank": "lesser"}])
    for i in range(10):
        e = read(src, "encounter", "wolf")
        s = e["state"]
        if s["status"] == "completed":
            break
        cur = s["combatants"][s["current_turn_index"]]["character_id"]
        if cur == pid:
            result = play(src, f"hit-{i}", "resolve_combat_action", "wolf", f"hit-{i}",
                          pid, e["enemy_ids"][0], "ictus_invisibilia", distance_ft=30)
            if result["encounter_status"] == "completed":
                break
        play(src, f"advance-{i}", "advance_combat_turn", "wolf", f"advance-{i}",
             actor_id=cur, round_no=s["current_round"])
    else:
        pytest.fail("Fight did not complete")
    e = read(src, "encounter", "wolf")
    assert e["state"]["status"] == "completed"
    body = play(src, "body", "claim_enemy_loot", "wolf", e["enemy_ids"][0], accessible_remains=True)
    assert not body["already_claimed"]
    cache = play(src, "cache", "claim_container_loot", "scribe-cache", "small_chest")
    assert not cache["already_claimed"]
    play(src, "wound", "update_character_hp", pid, 4, reason="Travel wound")
    before = read(src, "snapshot")
    row = before["characters"]["roster"][0]
    assert row["xp_tracker"]["xp_total"] == 300 and row["xp_tracker"]["pending_level_up"]
    remaining = row["spell_slots"]["1"][0]
    assert remaining in {0, 1}  # Actual roll may require one or two casts.
    assert len(row["inventory"]) >= 1  # Zero additional items is a legitimate loot roll.
    assert "scribe-cache" in before["game_state"]["container_loot_claims"]
    src_file = root / "campaigns" / f"{src}.json"
    original = src_file.read_bytes()
    passport = read(src, "character_export", pid)
    # Standalone JSON artifact; rehydrate after actual serialization.
    packet_file = tmp_path / "apprentice-passport.json"
    packet_file.write_text(json.dumps(passport))
    packet = json.loads(packet_file.read_text())
    assert read(dest, "character_import_preview", packet)["compatible"]
    imported = play(dest, "enter", "import_character", packet)
    new_id = imported["character_id"]
    assert new_id != pid
    assert src_file.read_bytes() == original
    current = read(dest, "snapshot")
    saved = current["characters"]["roster"][0]
    for field in ("character_class", "character_race", "character_level", "ability_scores", "spells",
                  "inventory", "equipment", "wealth", "hp_current", "hp_max", "spell_slots", "hit_dice_current"):
        assert saved[field] == row[field], field
    assert saved["xp_tracker"] == {**row["xp_tracker"], "character_id": new_id}
    assert saved["portability"]["origin"] == {"campaign_id": src, "character_id": pid}
    assert "scribe" not in current.get("npc_registry", {})
    assert "old_secret" not in current["game_state"]["world_flags"]
    assert not current["game_state"].get("mechanical_encounters")
    context = call(root, "context", campaign=dest)["result"]
    assert "XP 300" in context and "Imported adventurer" in context
    assert read(dest, "character_sheet", new_id)["portability"] == saved["portability"]
    # Another import request cannot clone an identical character within one
    # destination, even with a different turn key.
    assert play(dest, "other-key", "import_character", packet)["already_imported"]
    assert len(read(dest, "snapshot")["characters"]["roster"]) == 1
    leveled = play(dest, "level", "apply_level_up", "level-choice", character_id=new_id,
                   subclass_id="school_of_evocation")
    assert leveled["new_level"] == 2 and leveled["xp_total"] == 300
    actor = read(dest, "actor", new_id)
    assert actor["level"] == 2 and actor["subclass_id"] == "school_of_evocation"
    assert actor["spell_slots"]["1"] == [remaining + 1, 3]  # spent slots stay spent
    play(dest, "rest", "rest_party", "safe-inn-rest", player_ids=[new_id], kind="long")
    assert read(dest, "actor", new_id)["spell_slots"]["1"] == [3, 3]
    # Real new encounter, followed by committed action (not a serialized
    # actor cache from the other campaign).
    play(dest, "new-fight", "start_regional_encounter", "new-wolf", player_ids=[new_id],
         creature_specs=[{"creature_id": "wolf", "rank": "lesser"}])
    for i in range(12):
        e = read(dest, "encounter", "new-wolf")
        s = e["state"]
        if s["status"] == "completed":
            break
        cur = s["combatants"][s["current_turn_index"]]["character_id"]
        if cur == new_id:
            result = play(dest, f"second-hit-{i}", "resolve_combat_action", "new-wolf",
                          f"second-hit-{i}", new_id, e["enemy_ids"][0], "ictus_invisibilia", distance_ft=30)
            if result["encounter_status"] == "completed":
                break
        play(dest, f"second-advance-{i}", "advance_combat_turn", "new-wolf",
             f"second-advance-{i}", actor_id=cur, round_no=s["current_round"])
    else:
        pytest.fail("Second fight did not complete")
    assert read(dest, "snapshot")["characters"]["roster"][0]["xp_tracker"]["xp_total"] == 325
    assert src_file.read_bytes() == original


def test_transfer_fault_recovery_historical_leave_and_return(root, monkeypatch):
    src = new(root, "Source")
    pc = wizard(src)
    pid = pc["character_id"]
    dest = new(root, "Destination", starting_region="aegyptus")
    third = new(root, "Wrong destination")
    src.start_regional_encounter("old-encounter", player_ids=[pid],
                                 creature_specs=[{"creature_id": "wolf", "rank": "lesser"}])
    src.finish_mechanical_encounter("old-encounter")
    src.generate_dungeon("old-site", size="small", type_id="italia_dungeon", player_ids=[pid])
    src.award_xp("old-note", 275, "Old adventure")
    packet = src.export_character(pid)
    assert dest.preview_character_import(packet)["compatible"]
    rev = src.get_campaign_snapshot()["revision"]
    ops = [{"method": "depart_character", "args": ["depart", pid, dest.active_campaign_id],
            "kwargs": {"expected_export_digest": packet["digest"]}}]
    source_path = src._repository().path
    original, real_replace = source_path.read_bytes(), __import__("os").replace

    def reject(src_path, dst_path):
        if Path(dst_path) == source_path:
            raise OSError("source write interruption")
        return real_replace(src_path, dst_path)

    with monkeypatch.context() as patch:
        patch.setattr("os.replace", reject)
        with pytest.raises(OSError):
            src.apply_turn("departure", rev, ops)
    assert source_path.read_bytes() == original and src.get_turn_receipt("departure") is None

    # Lost successful departure response; recover the persisted passport.
    src.apply_turn("departure", rev, ops)
    src = reopen(src)
    receipt = src.get_turn_receipt("departure")
    assert src.apply_turn("departure", rev, ops)["already_applied"]
    passport = receipt["results"][0]["passport"]
    saved = src.get_campaign_snapshot()["characters"]
    assert saved["roster"] == [] and saved["active_character_id"] is None
    assert saved["retired_characters"][0]["status"] == "transferred"
    assert saved["retired_characters"][0]["character_id"] == pid
    assert src.get_mechanical_encounter("old-encounter")["actors"][pid]["retired"]
    assert src.get_dungeon_map("old-site")["key"] == "old-site"
    assert not src.get_dungeon_map("old-site")["summary"]["party_available"]
    with pytest.raises(ValueError, match="departed"):
        src.enter_dungeon("old-site")
    with pytest.raises(ValueError, match="Unknown character"):
        src.award_xp("no", 10, "Not active", character_id=pid)
    with pytest.raises(ValueError, match="different destination"):
        third.import_character(passport)
    dest_path = dest._repository().path
    before_dest = dest_path.read_bytes()
    rev2 = dest.get_campaign_snapshot()["revision"]
    import_ops = [{"method": "import_character", "args": [passport]}]

    def reject_dest(s, d):
        if Path(d) == dest_path:
            raise OSError("destination interruption")
        return real_replace(s, d)

    with monkeypatch.context() as patch:
        patch.setattr("os.replace", reject_dest)
        with pytest.raises(OSError):
            dest.apply_turn("arrival", rev2, import_ops)
    assert dest_path.read_bytes() == before_dest
    assert reopen(src).get_turn_receipt("departure")["results"][0]["passport"] == passport
    dest.apply_turn("arrival", rev2, import_ops)
    dest = reopen(dest)
    assert dest.apply_turn("arrival", rev2, import_ops)["already_applied"]
    next_pid = dest.active_character_id
    assert next_pid != pid and dest.active_character["xp_tracker"]["xp_total"] == 275
    # True transfer back creates a new local instance while leaving historical
    # IDs intact; a previous stale passport must not resurrect a departed PC.
    dest.award_xp("new", 25, "Journey")
    back = dest.export_character(next_pid)
    assert src.preview_character_import(back)["compatible"]
    transfer_back = turn(dest, "back", "depart_character", "back", next_pid,
                         src.active_campaign_id, expected_export_digest=back["digest"])["passport"]
    returned = turn(src, "returned", "import_character", transfer_back)
    assert returned["character_id"] not in {pid, next_pid}
    assert src.active_character["xp_tracker"]["xp_total"] == 300
    assert src.active_character["xp_tracker"]["pending_level_up"]
    assert src.active_character["portability"]["origin"] == {"campaign_id": src.active_campaign_id, "character_id": pid}
    assert len(src.active_character["prior_campaign_history"]) == 2
    assert dest.import_character(passport)["already_imported"]
    assert not dest.get_campaign_snapshot()["characters"]["roster"]


def test_reject_stale_tampered_wrong_schema_duplicate_and_invalid_dest(root):
    src = new(root, "Source")
    pc = wizard(src)
    dest = new(root, "Destination")
    packet = src.export_character(pc["character_id"])
    before = dest._repository().path.read_bytes()
    tampered = deepcopy(packet)
    tampered["sheet"]["xp_tracker"]["xp_total"] = 999999
    with pytest.raises(StateConflict, match="checksum"):
        dest.import_character(tampered)
    unsupported = deepcopy(packet)
    unsupported["version"] = 2
    with pytest.raises(ValueError, match="Unsupported"):
        dest.import_character(redigest(unsupported))
    for field, value in (("spell_slots", {"1": [99, 99]}),
                         ("inventory", [{"item_id": "nonexistent", "quantity": 1}]),
                         ("hp_current", -2), ("character_class", "fake"),
                         ("conditions", {"poisoned": {"encounter_id": "old"}})):
        bad = deepcopy(packet)
        bad["sheet"][field] = value
        with pytest.raises((ValueError, KeyError)):
            dest.import_character(redigest(bad))
    assert dest._repository().path.read_bytes() == before
    with pytest.raises(ValueError, match="source campaign"):
        src.import_character(packet)
    src.award_xp("new", 10, "New")
    with pytest.raises(StateConflict, match="changed"):
        src.depart_character("stale", pc["character_id"], dest.active_campaign_id,
                             expected_export_digest=packet["digest"])
    assert src.active_character_id == pc["character_id"]
    dest.import_character(packet)
    with pytest.raises(StateConflict, match="already active"):
        dest.import_character(src.export_character(pc["character_id"]))
    with pytest.raises(StateConflict, match="different options"):
        dest.import_character(packet, make_active=False)


def test_copy_preserves_noncombat_details_and_legacy_audit(root):
    src = new(root, "Original")
    pc = wizard(src)
    row = src.active_character
    row.update(backstory="A scribe from Ostia", campaign_history=["Sailed the Nile"],
               relationships=[{"npc_id": "old-friend", "value": 5}], location_id="old-port",
               mystery_legacy_field={"note": "keep inert"}, wealth={"coins": {"denarius": 7},
               "gems": [{"gem_id": "agate", "quantity": 2, "value_cp": 50}], "trade_goods": []},
               conditions={"poisoned": {}}, temp_hp=2, hit_dice_current=0)
    magic_id = src.get_world_catalog().ids("magic_item")[0]
    row["inventory"].append({"item_id": magic_id, "quantity": 1, "is_magic": True,
                             "effect": "recorded item metadata", "attunement": True})
    src.save_campaign()
    src.learn_language("latin", tier="scholarly", weeks_studied=3)
    row = deepcopy(src.active_character)
    packet = src.export_character(pc["character_id"])
    # Import from another root (no original campaign or shared mutable sheet).
    other = root / "other"
    shutil.copytree(ROOT / "data", other / "data")
    shutil.copytree(ROOT / "campaigns/templates", other / "campaigns/templates")
    dest = new(other, "Independent")
    existing = wizard(dest)
    prior_active = dest.active_character_id
    result = dest.import_character(packet, make_active=False)
    assert dest.active_character_id == prior_active == existing["character_id"]
    dest.set_active_character(result["character_id"])
    imported = dest.active_character
    assert imported["wealth"] == row["wealth"] and imported["inventory"] == row["inventory"]
    assert imported["backstory"] == row["backstory"] and imported["conditions"] == row["conditions"]
    assert imported["languages"] == row["languages"]
    assert imported["temp_hp"] == 2 and imported["hit_dice_current"] == 0
    assert imported["relationships"] == [] and imported["location_id"] is None
    history = imported["prior_campaign_history"][-1]
    assert history["character_history"]["relationships"] == row["relationships"]
    assert history["character_history"]["location_id"] == "old-port"
    assert history["legacy_metadata"]["mystery_legacy_field"] == row["mystery_legacy_field"]
    assert history["allocation_audit"] == src.get_campaign_snapshot()["ability_score_allocation"][pc["character_id"]]
    assert "mystery_legacy_field" not in imported
    assert src.active_character_id == pc["character_id"]


def test_checkpoint_and_destination_settings(root):
    src = new(root, "Source")
    pc = wizard(src)
    dest = new(root, "Destination")
    packet = src.export_character(pc["character_id"])
    src.generate_dungeon("site", size="small", type_id="italia_dungeon")
    src.enter_dungeon("site")
    with pytest.raises(ValueError, match="Leave"):
        src.export_character(pc["character_id"])
    src.leave_dungeon()
    src.start_regional_encounter("fight", creature_specs=[{"creature_id": "wolf", "rank": "lesser"}])
    with pytest.raises(ValueError, match="combat"):
        src.export_character(pc["character_id"])
    dest.create_character("Defender", "miles", "romani", ability_scores=ALLOC)
    dest.start_regional_encounter("other", creature_specs=[{"creature_id": "wolf", "rank": "lesser"}])
    with pytest.raises(ValueError, match="combat"):
        dest.import_character(packet)
    # Incompatible rules must not cause an implicit upgrade/conversion.
    old = new(root, "Old rules", rules_version="1.0")
    with pytest.raises(ValueError, match="rules"):
        old.import_character(packet)
    # Custom cultures and hybrid setting are explicit, not silently replaced.
    custom = new(root, "Custom")
    c = custom.create_character("Custom", "miles", "custom_culture",
                                ability_scores=ALLOC, allow_custom_culture=True)
    custom_packet = custom.export_character(c["character_id"])
    target = new(root, "Strict", hybrid_species_enabled=False)
    with pytest.raises(ValueError, match="custom culture"):
        target.import_character(custom_packet)
    assert target.import_character(custom_packet, allow_custom_culture=True)["character_name"] == "Custom"
    hybrid_src = new(root, "Hybrid")
    hybrid_id = hybrid_src.get_world_catalog().ids("hybrid")[0]
    hybrid = hybrid_src.create_character("Hybrid", "miles", hybrid_id, ability_scores=ALLOC)
    with pytest.raises(ValueError, match="hybrid"):
        target.import_character(hybrid_src.export_character(hybrid["character_id"]))


def test_legacy_sheet_export_is_read_only_and_does_not_reset_xp(root):
    src = new(root, "Legacy")
    p = wizard(src)
    raw = src.get_campaign_snapshot()
    raw.pop("schema_version")
    raw.pop("revision")
    raw.pop("state_digest")
    row = raw["characters"]["roster"][0]
    row.pop("xp_tracker")
    row["experience_points"] = 275
    # Historical save without canonical wealth/inventory and hit dice.
    for k in ("inventory", "wealth", "hit_dice_current", "hit_dice_max"):
        row.pop(k)
    raw["characters"][p["character_id"]] = {"xp_tracker": {"xp_total": 275, "level": 1,
           "history": [{"source": "prior", "xp_gained": 275, "description": "Old adventure"}]}}
    payload = json.dumps(raw).encode()
    src._repository().path.write_bytes(payload)
    src = reopen(src)
    portable = src.export_character(p["character_id"])
    assert src._repository().path.read_bytes() == payload
    dest = new(root, "New campaign")
    imported = dest.import_character(portable)
    assert imported["xp_total"] == 275
    assert dest.active_character["inventory"] == [{"item_id": "gladius", "quantity": 1}]
    assert dest.active_character["xp_tracker"]["history"][0]["description"] == "Old adventure"
    assert src._repository().path.read_bytes() == payload


def test_all_classes_and_subclasses_portable_with_applied_levels(root):
    src, dest = new(root, "Build lab"), new(root, "Destination")
    factory = src._factory()
    world = factory.world
    builds = []
    for class_id in factory.generation["classes"]:
        builds.extend((class_id, None, level) for level in (1, 6, 20))
        for subclass_id in world.lookup("subclass", class_id):
            builds.append((class_id, subclass_id, factory.subclass_unlock(class_id, subclass_id)))
    for i, (class_id, subclass_id, level) in enumerate(builds):
        row = src.create_character(f"Traveler {i}", class_id, "romani", character_level=level,
                                   character_subclass=subclass_id, ability_scores=ALLOC,
                                   equipment=["gladius"])
        packet = src.export_character(row["character_id"])
        arrived = dest.import_character(packet)
        actor = dest.get_mechanical_actor(arrived["character_id"])
        source_actor = src.get_mechanical_actor(row["character_id"])
        for k in ("ability_scores", "level", "class_id", "subclass_id", "hp_current", "hp_max",
                  "spell_slots", "actions", "inventory", "hit_dice_current", "ac"):
            assert actor[k] == source_actor[k], (class_id, subclass_id, level, k)
    assert len(dest.get_campaign_snapshot()["characters"]["roster"]) == len(builds)
    assert len(builds) >= 84


def test_agent_true_transfer_from_shell_into_regional_dungeon(root):
    src = call(root, "create", {"campaign_name": "Source", "master_seed": 123})["campaign_id"]
    dest = call(root, "create", {"campaign_name": "Destination", "starting_region": "aegyptus", "master_seed": 456})["campaign_id"]

    def read(cid, method, *args):
        return call(root, "read", {"method": method, "args": list(args)}, cid)["result"]

    def commit(cid, key, method, *args, **kwargs):
        rev = call(root, "status", campaign=cid)["revision"]
        req = {"turn_key":key, "expected_revision":rev,
               "operations":[{"method":method, "args":list(args), "kwargs":kwargs}]}
        result = call(root, "turn", req, cid)
        return result["result"]["results"][0], req

    pc, _ = commit(src, "pc", "create_character", character_name="Legate", character_class="miles",
                   character_race="romani", character_level=6, ability_scores=ALLOC, equipment=["gladius", "scutum"])
    pid = read(src, "characters")["active_character_id"]
    assert pid == pc["character_id"]
    packet = read(src, "character_export", pid)
    preview = read(dest, "character_import_preview", packet)
    assert preview["compatible"] and preview["destination_campaign_id"] == dest
    _, departure_req = commit(src, "confirmed", "depart_character", "handoff", pid, dest,
                              expected_export_digest=preview["passport_digest"])
    # Source manager process is gone; recover from its durable record.
    assert call(root, "turn", departure_req, src)["result"]["already_applied"]
    recovered = read(src, "character_departure", "handoff")["passport"]
    assert read(src, "characters")["transferred"][0]["destination_campaign_id"] == dest
    assert not read(src, "characters")["roster"]
    imported, arrival_req = commit(dest, "arrived", "import_character", recovered)
    assert call(root, "turn", arrival_req, dest)["result"]["already_applied"]
    new_id = imported["character_id"]
    assert read(dest, "characters")["active_character_id"] == new_id
    dungeon, _ = commit(dest, "discovered-site", "generate_dungeon", "site",
                        type_id="aegyptus_dungeon", size="small", player_ids=[new_id])
    assert dungeon["party_ids"] == [new_id] and dungeon["party_levels"][new_id] == 6
    assert dungeon["region_id"] == "aegyptus"
    room, _ = commit(dest, "enter", "enter_dungeon", "site")
    entry = room["current_cell"]["id"]
    adjacent = room["visible_exits"][0]["cell_id"]
    commit(dest, "step", "move_dungeon", "step", adjacent)
    assert read(dest, "dungeon_room")["current_cell"]["id"] == adjacent
    assert entry in read(dest, "dungeon_room")["current_cell"]["links"]
    assert read(dest, "actor", new_id)["level"] == 6
    assert not read(src, "characters")["roster"]


def test_concurrent_imports_and_batch_rollback(root):
    from concurrent.futures import ThreadPoolExecutor
    src, dest = new(root, "Source"), new(root, "Target")
    pc = wizard(src)
    packet = src.export_character(pc["character_id"])
    rev = dest.get_campaign_snapshot()["revision"]
    op = {"method":"import_character", "args":[packet]}
    original = dest._repository().path.read_bytes()
    with pytest.raises(ValueError):
        dest.apply_turn("rollback", rev, [op, {"method":"set_current_region", "args":["invalid"]}])
    assert dest._repository().path.read_bytes() == original
    a, b = reopen(dest), reopen(dest)

    def attempt(m, key):
        try:
            return m.apply_turn(key, rev, [op])
        except StateConflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1, f2 = pool.submit(attempt, a, "one"), pool.submit(attempt, b, "two")
        results = [f1.result(timeout=10), f2.result(timeout=10)]
    assert sum(result is not None for result in results) == 1
    dest = reopen(dest)
    saved_id = dest.active_character_id
    assert len(dest.get_campaign_snapshot()["characters"]["roster"]) == 1
    assert dest.import_character(packet)["already_imported"]
    assert dest.active_character_id == saved_id
