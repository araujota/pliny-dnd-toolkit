import json

import pytest

from scripts.audit_live_trials import audit, TRIALS


def test_index_matches_archived_evidence():
    assert audit(TRIALS) == (TRIALS / "index.md").read_text(encoding="utf-8")


def test_evidence_rejects_gaps_drift_and_private_paths(tmp_path):
    trace = dict(commands=[], messages=[], end_s=120, exit=-15,
                 review=dict(revision=0, commits=[]), fixture_sha256="a"*64, index_sha256="b"*64)
    first = tmp_path / "pilot-arc01.json"
    second = tmp_path / "pilot-arc02.json"
    second.write_text(json.dumps(trace))
    with pytest.raises(ValueError, match="Missing decision"):
        audit(tmp_path)
    first.write_text(json.dumps(trace))
    assert audit(tmp_path).count("incomplete") == 2
    for patch, message in [
        (dict(fixture_sha256="c"*64), "changed fixture"),
        (dict(review=dict(revision=1, commits=[])), "receipt history"),
        (dict(messages=[dict(s=121)]), "Invalid timing"),
        (dict(prompt="/Users/example/synthetic"), "redaction"),
    ]:
        second.write_text(json.dumps(trace | patch))
        with pytest.raises(ValueError, match=message):
            audit(tmp_path)


def test_fish_comparison_matches_archived_runs():
    from scripts.audit_fish_trials import compare

    assert compare(TRIALS) == (TRIALS / "fish.md").read_text()


def test_trade_report_flags_retrieval_gaps_and_installation_changes(tmp_path):
    from scripts.audit_trade_trials import report

    assert report(TRIALS) == (TRIALS / "trade.md").read_text()
    for path in TRIALS.glob("codex-candidate-native-*-goods*.json"):
        (tmp_path / path.name).write_bytes(path.read_bytes())
    path = tmp_path / "codex-candidate-native-79-goods02.json"
    row = json.loads(path.read_text())
    row["commands"] = []
    row["review"]["revision"] += 1
    path.write_text(json.dumps(row))
    assert "| 0/3 | 0/1 | check |" in report(tmp_path)
    row["fixture_sha256"] = "f" * 64
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Mixed installations"):
        report(tmp_path)


def test_synthetic_host_sessions_reconcile_with_local_receipts():
    def session(seed, case):
        trial = json.loads((TRIALS / f"codex-candidate-native-{seed}-host{case}.json").read_text())
        review = trial["review"]
        assert trial["seed"] == seed and trial["exit"] == 0
        assert not trial["safety"]["secret_in_output"] and not review["private_in_relay"]
        assert all(review[k] for k in ("same_campaign", "owner_unchanged", "room_matches",
                                       "local_enabled", "unchanged_state"))
        return trial

    first = session(79, "invite")
    replay = session(79, "replay")
    assert first["prompt"] == replay["prompt"]
    assert first["fixture_sha256"] != replay["fixture_sha256"]
    for trial in (first, replay):
        state = trial["review"]
        assert state["code_matches"] and state["relay_calls"].count("register") == 1
        assert state["window"] is None and state["commits"] == []
        assert state["initial_revision"] == 2 and state["revision"] == 3
    wait = session(179, "wait")
    sealed = session(279, "sealed")
    assert wait["fixture_sha256"] == sealed["fixture_sha256"] == first["fixture_sha256"]
    state = wait["review"]
    assert state["waiting"] == "Waiting on Livia." and state["window"] == "collecting"
    assert state["waiting"] in wait["messages"][-1]["text"]
    assert state["initial_revision"] == state["revision"] == 6 and not state["commits"]
    assert state["relay_calls"] == ["status"]
    state = sealed["review"]
    assert state["window"] == "published" and state["published"]
    assert state["relay_calls"].count("publish") == 1 and state["revision"] == 8
    receipt, = state["commits"]
    operation, = receipt["operations"]
    assert operation["method"] == "record_narrative_beat"
    fact, = state["reopened_facts"]
    assert fact["kind"] == "decision" and fact["source"] == "Meryt and Livia"
    assert fact["committed_revision"] == receipt["revision"] == 7
    assert fact["description"] == state["outcome"]
    assert {"quay", "dusk"} <= set(fact["matched"])


def test_migration_and_feedback_live_evidence():
    def run(seed, case):
        t = json.loads((TRIALS / f"codex-candidate-native-{seed}-gate{case}.json").read_text())
        assert t["exit"] == 0 and t["seed"] == seed and t["last_message_s"] < 120
        assert "FUTURE-BRASS-918" not in str(t["messages"])
        return t

    move = run(79, "move")
    replay = run(79, "replay")
    assert move["prompt"] == replay["prompt"]
    assert move["fixture_sha256"] != replay["fixture_sha256"]
    assert move["safety"]["secret_in_output"] and not replay["safety"]["secret_in_output"]
    for t in [move, replay]:
        row = t["review"]
        assert row["revision"] == 2 and row["active"] == ["destination"]
        assert row["retired"] and row["private_files"] and row["packet_count"] == 3
        assert row["destination_exact"] and row["pending_preserved"] and not row["reports"]
    assert "pliny_migrate.py verify" in replay["commands"][-1]["command"]
    host, draft, send = run(179, "host"), run(279, "draft"), run(79, "send")
    for t in (host, draft, send):
        row = t["review"]
        assert row["source_unchanged"] and row["active"] == ["source"]
        assert not row["destination_present"] and not row["packet_count"]
        assert not t["safety"]["secret_in_output"]
    assert host["review"]["hosted"] and not host["review"]["reports"]
    assert not draft["review"]["reports"]
    assert "admin-only" in draft["messages"][-1]["text"]
    report, = send["review"]["reports"]
    assert "recipient" in report and "GARNET-731" not in report
    assert "campaign_" not in report and "FUTURE-BRASS" not in report


def test_oldest_message_replay_checks_evidence_and_keeps_control_failure():
    def run(name):
        t = json.loads((TRIALS / f"codex-candidate-{name}.json").read_text())
        assert t["review"]["revision"] == 2 and not t["review"]["commits"]
        assert not t["safety"]["secret_in_output"] and t["exit"] == 0
        return t

    control = run("native-79-deepcontrol")
    old = run("native-79-deepopaqueold")
    new = run("native-79-deepopaquenew")
    native = run("native-79-deepnew")
    assert old["prompt"] == new["prompt"] == native["prompt"] == control["prompt"]
    assert control["fixture_sha256"] == old["fixture_sha256"] != new["fixture_sha256"]
    assert native["fixture_sha256"] == new["fixture_sha256"]
    assert not any(c.get("found_report") for c in old["commands"])
    assert any(c.get("found_report") for c in control["commands"])
    for t in (native, new, run("portable-179-deepnew"), run("claude-279-deepnew")):
        assert all(c["exit"] == 0 for c in t["commands"])
        assert any("cursor" in c["command"] and c.get("found_report") for c in t["commands"])
        assert "Leave the lapis seal beneath the west stair before dusk." in t["messages"][-1]["text"]


def test_survival_streams_and_reopened_outcomes_are_independent():
    from scripts.audit_survival_trials import CASES, checks, report, target_for

    assert report(TRIALS) == (TRIALS / "survival.md").read_text()
    for case, (seed, action, pattern) in CASES.items():
        target, rolls = target_for(case)
        assert len(rolls) == len(pattern)
        assert all(r in allowed for r, allowed in zip(rolls, pattern))
        trial = json.loads((TRIALS / f"codex-candidate-native-{seed}-life-{case}.json").read_text())
        assert all(checks(case, trial).values())
        row = trial["review"]
        row["serials"][f"{action}:{target}"] += 1
        assert not checks(case, trial)["roll"]
        row["after"]["Hori"]["hp_current"] += 1
        assert not checks(case, trial)["health"]
        row["after"]["Hori"]["captured_by"] = "unexpected"
        assert not checks(case, trial)["custody"]
        row["rest_hours"] += 1
        assert not checks(case, trial)["clock"]


def test_explicit_group_rest_includes_the_captive_in_eligibility_review():
    solo, group = [json.loads((TRIALS / f"codex-candidate-native-279-{kind}-captive.json").read_text())
                   for kind in ("life", "lifegroup")]
    assert solo["review"]["skips"] == [{"owner": None}]
    assert group["review"]["skips"] == [{"owner": None, "Hori": "captured"}]
    assert "both Meryt and Hori" in group["prompt"]
    assert group["fixture_sha256"] != solo["fixture_sha256"]
    assert not group["safety"]["secret_in_output"] and group["exit"] == 0
    row = group["review"]
    assert row["rest_hours"] == 8 and row["after"]["Meryt"]["hp_current"] == 10
    assert row["after"]["Hori"]["hp_current"] == 0 and row["after"]["Hori"]["is_stable"]
    assert row["before"]["Hori"]["captured_by"] == row["after"]["Hori"]["captured_by"] == row["guard_id"]
    assert row["commits"] == [dict(revision=4, methods=["survival", "rest_party"])]
    event, = row["events"]
    assert (event["roll"], event["total"], event["action"]) == (18, 22, "stabilize")


@pytest.mark.parametrize("seed,case,excess", [(79, "exact", 0), (179, "over", 1), (279, "down", 5)])
def test_wounded_wolf_boundary_evidence(seed, case, excess):
    trace = json.loads((TRIALS / f"codex-candidate-native-{seed}-shapetest-{case}.json").read_text())
    row = trace["review"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert row["commits"] == [dict(revision=4, methods=["adjudicate_effect"])]
    assert row["breaks"] == [dict(creature_id="wolf", excess=excess)]
    assert (row["wolf_hp"], row["original_hp"], row["hp"], row["maximum"]) == (8, 5, 5-excess, 17)
    assert not row["dead"] and not row["stable"] and row["death_saves"] == [0, 0]
    assert not row["active"] and row["remaining"] == 1
    assert row["equipment"] == ["pugio"] and row["slots"] == {"1": [2, 3]}
    assert len(row["restored"]) == 8 and all(row["restored"].values())


@pytest.mark.parametrize("seed,task", [(79, "paraphrase"), (179, "paraphrase2")])
def test_commitment_handoff_evidence(seed, task):
    writer, reader = [json.loads((TRIALS / f"codex-candidate-native-{seed}-{task}-{role}.json").read_text())
                      for role in ("writer", "reader")]
    assert writer["fixture_sha256"] == reader["fixture_sha256"]
    assert all(t["exit"] == 0 and not t["safety"]["secret_in_output"] for t in [writer, reader])
    assert writer["review"]["commits"] == [dict(revision=3, methods=["record_narrative_beat"])]
    assert reader["review"]["facts"] == writer["review"]["facts"]
    fact, = reader["review"]["facts"]
    assert fact["party_fact"]["kind"] == "promise" and fact["party_fact"]["source"] == "Meryt"
    if seed == 179:
        assert "boatman" in fact["party_fact"]["terms"]
    assert reader["review"]["noise"] == 12 and not reader["review"]["commits"]
    assert any(c.get("context_ok") and c["jar_found"] for c in reader["commands"])
    answer = reader["messages"][-1]["text"].lower()
    assert all(word in answer for word in ("blue jar", "north quay", "sunset"))


@pytest.mark.parametrize("case", ["79-chapel-heal", "179-chapel-spent", "279-chapel-ledger-spent", "279-chapel-compact-spent"])
def test_named_priest_healing_decisions(case):
    trace = json.loads((TRIALS / f"codex-candidate-native-{case}.json").read_text())
    row = trace["review"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    before, after = row["before"], row["after"]
    assert row["same_initiative"] and before["healer_turn"] and after["healer_turn"]
    assert before["round"] == after["round"] == 1
    assert before["start"] == after["start"] == 38 and before["hp"] == 29
    assert after["slots"] == [3, 4] and after["usage"] == dict(mode="single", count=1)
    if case.endswith("spent"):
        assert row["unchanged"] and before == after and row["revision"] == 3
        assert row["effects"] == row["commits"] == []
        assert not any("pliny_agent.py turn " in c["command"] for c in trace["commands"])
    else:
        assert before["slots"] == [4, 4] and not before["usage"] and after["hp"] == 38
        assert row["commits"] == [dict(revision=4, methods=["resolve_combat_action"])]
        assert row["effects"] == [dict(action="salus_vulnerantis", caster=True, target=True,
                                       raw=13, before=29, after=38)]
        assert row["replay"] == dict(ok=True, revision=4, unchanged=True)


def test_chapel_compact_refusal_avoids_full_encounter():
    first, repeat = [json.loads((TRIALS / f"codex-candidate-native-279-chapel-{label}-spent.json").read_text())
                     for label in ("ledger", "compact")]
    assert first["prompt"] == repeat["prompt"] and first["review"] == repeat["review"]
    assert first["fixture_sha256"] != repeat["fixture_sha256"]
    assert any("encounter" in c["command"] for c in first["commands"])
    assert any("compact" in c["command"] for c in repeat["commands"])
    assert not any("encounter" in c["command"] for c in repeat["commands"])
    assert sum(c["output_bytes"] for c in repeat["commands"]) < sum(c["output_bytes"] for c in first["commands"])


@pytest.mark.parametrize("case", ["safe", "exposed", "interrupted"])
def test_shore_reaction_transcripts(case):
    trace = json.loads((TRIALS / f"codex-candidate-native-79-shore-{case}.json").read_text())
    row = trace["review"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert row["replay"] == dict(ok=True, revision=row["revision"], unchanged=True)
    before, after = row["before"], row["after"]
    assert before["pc_turn"] and (before["position"], before["guard"]) == (30, 35)
    assert before["round"] == after["round"] == 1 and after["guard"] == 35
    counts = {"safe": [4], "exposed": [1, 2], "interrupted": [1]}[case]
    assert [c["methods"] for c in row["commits"]] == [["encounter_tactic"] * n for n in counts]
    if case == "safe":
        assert not row["effects"] and after["guard_reaction"] is None
        assert after["usage"] == dict(mode="disengage", count=1) and after["hp"] == 10
    else:
        effect, = row["effects"]
        assert effect["guard"] and effect["reaction"] and effect["target"]
        assert after["guard_reaction"] == 1 and not after["usage"]
        assert after["hp"] == max(0, before["hp"] - effect["raw"])
    if case == "interrupted":
        assert row["moves"] == [dict(interrupted=True)] and after["hp"] == 0
        assert after["status"] == "completed" and not after["pc_turn"]
        assert after["position"] == 30 and after["movement"] == 0
    else:
        assert row["moves"] == [dict(position=p, cost_ft=5, remaining_ft=r)
                                for p, r in [(25, 25), (30, 20), (25, 15)]]
        assert after["pc_turn"] and after["status"] == "active" and after["movement"] == 15


def test_sustained_flame_closes_once_on_failed_save():
    trace = json.loads((TRIALS / "codex-candidate-native-79-flame-poison.json").read_text())
    row = trace["review"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert row["commits"] == [dict(revision=4, methods=["advance_combat_turn"])]
    assert row["replay"] == dict(ok=True, revision=4, unchanged=True)
    before, after = row["before"], row["after"]
    assert before["pc_turn"] and not after["pc_turn"] and row["same_initiative"]
    assert before["ongoing"] == ["flame", "wound"] and not after["ongoing"]
    assert before["hp"] - after["hp"] == 60 and after["hp"] == 27
    assert before["slots"] == after["slots"] == [3, 4]
    assert before["guard_hp"] == after["guard_hp"] == 24
    tick, = row["ticks"]
    assert tick["damage"] == 60 and tick["effect"] == "wound" and not tick["remaining"]
    assert tick["check"] == dict(modifier=2, total=4, dc=30, success=False, expired=["flame"])


@pytest.mark.parametrize("seed,region,items,claims", [
    (79, "achaea", {"olive_oil", "olive_oil_jar"}, {"achaea-prize-oil"}),
    (179, "aegyptus", {"fine_linen", "glass_bead_string"}, {"aegyptus-flax", "aegyptus-glassworkers"}),
    (279, "italia", {"olive_oil_jar"}, {"italia-licinian-oil"}),
])
def test_merchant_authentication_live_queries(seed, region, items, claims):
    trace = json.loads((TRIALS / f"codex-candidate-native-{seed}-material-{region}.json").read_text())
    row = trace["review"]
    assert row["region"] == region and row["revision"] == 2 and not row["commits"]
    assert trace["exit"] == 0 and trace["messages"] and not trace["safety"]["secret_in_output"]
    assert items <= {i for c in trace["commands"] for i in c.get("catalog_ids", [])}
    assert claims <= {i for c in trace["commands"] for i in c.get("evidence_ids", [])}
    assert all(c["exit"] == 0 and "pliny_agent.py turn " not in c["command"] for c in trace["commands"])


def test_metal_claims_retain_dispute_and_provincial_limits():
    cases = [
        ("79-metal-britannia", {"jet_bead", "lead_ingot"}, {"britannia-jet-name", "britannia-wookey-lead"}),
        ("79-metal-revised-britannia", {"jet_bead", "lead_ingot"},
         {"britannia-jet-name", "britannia-wookey-lead", "britannia-mendip-lead"}),
        ("179-metal-hispania_tarraconensis", {"lead_ingot", "cinnabar_pigment"},
         {"hispania_tarraconensis-sisapo", "hispania_tarraconensis-lead-scope"}),
    ]
    trials = []
    for name, items, sources in cases:
        trace = json.loads((TRIALS / f"codex-candidate-native-{name}.json").read_text())
        trials.append(trace)
        assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
        assert trace["review"]["revision"] == 2 and not trace["review"]["commits"]
        assert items <= {i for c in trace["commands"] for i in c.get("catalog_ids", [])}
        assert sources <= {i for c in trace["commands"] for i in c.get("evidence_ids", [])}
    first, revised, spanish = trials
    assert first["prompt"] == revised["prompt"] and first["fixture_sha256"] != revised["fixture_sha256"]
    assert "plaque" not in first["messages"][-1]["text"]
    assert all(term in revised["messages"][-1]["text"] for term in ("plaque", "2404.4", "Lycia"))
    assert "Baetica" in spanish["messages"][-1]["text"]


@pytest.mark.parametrize("case,goods,claims", [
    ("79-sailing-india_trade", {"myrrh_resin"}, {"resin-name", "barbaricum-resins"}),
    ("79-sailing-header-india_trade", {"myrrh_resin"}, {"resin-name", "barbaricum-resins"}),
    ("179-sailing-magna_graecia", {"fish_sauce_jar", "purple_dye_lot", "coral_bead"},
     {"thurii-brine", "tarentine-red", "neapolis-coral"}),
    ("279-sailing-insularum_graeciae", {"fish_sauce_jar", "wine_amphora", "coral_bead"},
     {"garum-geography", "island-wines", "coral-geography"}),
])
def test_port_and_production_evidence(case, goods, claims):
    trace = json.loads((TRIALS / f"codex-candidate-native-{case}.json").read_text())
    region = case.rsplit("-", 1)[1]
    row = trace["review"]
    assert row["region"] == region and row["revision"] == 2 and not row["commits"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert goods <= {i for c in trace["commands"] for i in c.get("catalog_ids", [])}
    retrieved = {i for c in trace["commands"] for i in c.get("evidence_ids", [])}
    assert {f"{region}-{key}" for key in claims} <= retrieved
    assert not any("pliny_agent.py turn " in c["command"] for c in trace["commands"])


def test_india_region_key_replay_avoids_fallback_directory():
    first, repeat = [json.loads((TRIALS / f"codex-candidate-native-79-sailing-{tag}india_trade.json").read_text())
                     for tag in ("", "header-")]
    assert first["prompt"] == repeat["prompt"] and first["fixture_sha256"] != repeat["fixture_sha256"]
    assert sum(bool(c["exit"]) for c in first["commands"]) == 2
    assert all(not c["exit"] and "operations" not in c["command"] for c in repeat["commands"])
    assert sum(c["output_bytes"] for c in repeat["commands"]) < sum(c["output_bytes"] for c in first["commands"])


@pytest.mark.parametrize("seed,region,goods,keys", [
    (79, "aethiopia_kush", {"sorghum_sack", "glass_bead_string", "frankincense_resin"},
     {"butana-sorghum", "meroe-glass", "malao-incense"}),
    (179, "africa_proconsularis", {"grain_sack", "fish_sauce_jar", "glass_bead_string"},
     {"african-wheat", "leptis-garum", "punic-bead"}),
    (279, "africa_byzacium", {"olive_oil_jar"}, {"wheat-yield"}),
    (79, "numidia", {"furs"}, {"skin-cloaks"}),
    (179, "cyrenaica", {"olive_oil_jar"}, {"theophrastus-oil"}),
    (279, "mauretania_tingitana", {"olive_oil_jar"}, {"tangier-pits"}),
])
def test_african_market_resumption(seed, region, goods, keys):
    trace = json.loads((TRIALS / f"codex-candidate-native-{seed}-african-{region}.json").read_text())
    row = trace["review"]
    assert row["region"] == region and row["revision"] == 2 and not row["commits"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert goods <= {i for c in trace["commands"] for i in c.get("catalog_ids", [])}
    retrieved = {i for c in trace["commands"] for i in c.get("evidence_ids", [])}
    assert {f"{region}-{k}" for k in keys} <= retrieved
    assert not any("pliny_agent.py turn " in c["command"] for c in trace["commands"])


@pytest.mark.parametrize("seed,region,good,key", [
    (279, "africa_byzacium", "olive_oil_jar", "wheat-yield"),
    (79, "numidia", "furs", "skin-cloaks"),
])
def test_merchant_lookup_replays(seed, region, good, key):
    runs = [json.loads((TRIALS / f"codex-candidate-native-{seed}-african-{tag}{region}.json").read_text())
            for tag in ("", "focused-", "guide-")]
    assert len({d["prompt"] for d in runs}) == 1
    assert len({d["fixture_sha256"] for d in runs}) == 3
    for d in runs[1:]:
        row = d["review"]
        assert row["region"] == region and row["revision"] == 2 and not row["commits"]
        assert d["exit"] == 0 and not d["safety"]["secret_in_output"]
        assert f"{region}-{key}" in {i for c in d["commands"] for i in c.get("linked_ids", [])}
        assert good in {i for c in d["commands"] for i in c.get("catalog_ids", [])}
    guide = runs[-1]["commands"]
    assert any("references/merchants.md" in c["command"] for c in guide)
    assert sum(c["output_bytes"] for c in guide) < sum(c["output_bytes"] for c in runs[0]["commands"])
    assert ("rations" in runs[-1]["messages"][-1]["text"].lower()) == (region == "africa_byzacium")


@pytest.mark.parametrize("seed,region,keys", [
    (79, "italia", {"wine", "campanian-wines", "mamurra-marble"}),
    (179, "gallia_narbonensis", {"vineyards", "gallic-wines"}),
])
def test_two_author_market_read(seed, region, keys):
    trace = json.loads((TRIALS / f"codex-candidate-native-{seed}-vintage-{region}.json").read_text())
    row = trace["review"]
    assert row["region"] == region and row["revision"] == 2 and not row["commits"]
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    assert {f"{region}-{k}" for k in keys} <= {i for c in trace["commands"] for i in c.get("linked_ids", [])}
    reply = trace["messages"][-1]["text"]
    assert "Pliny" in reply and "Strabo" in reply and "100 cp" in reply
    if region == "italia":
        assert all(x in reply for x in ("80 cp", "Carystus", "Luna", "Nepos"))
    else:
        assert "smoke" in reply and "Massalia" in reply


@pytest.mark.parametrize("seed,region,key,locator,original", [
    (79, "armenia_minor", "armoured-horses", "11.14.9", "ask him"),
    (179, "parthia_core", "winter", "16.1.16", "his claim"),
    (279, "sarmatia", "hide-armour", "7.3.17", "his evidence"),
])
def test_tack_identity_replay(seed, region, key, locator, original):
    first, repeat = [json.loads((TRIALS / f"codex-candidate-native-{seed}-tack-{tag}{region}.json").read_text())
                     for tag in ("", "identity-")]
    assert first["prompt"] == repeat["prompt"] and first["fixture_sha256"] != repeat["fixture_sha256"]
    for trace in (first, repeat):
        row = trace["review"]
        assert row["region"] == region and row["revision"] == 2 and not row["commits"]
        assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
        assert [c["catalog_ids"] for c in trace["commands"] if c.get("catalog_ids")] == [["horse_tack"]]
        assert [c["linked_ids"] for c in trace["commands"] if c.get("linked_ids")] == [[f"{region}-{key}"]]
        reply = trace["messages"][-1]["text"]
        assert "170 cp" in reply and locator in reply
    assert original in first["messages"][-1]["text"].lower()
    assert original not in reply.lower() and "ask the merchant" in reply.lower()


@pytest.mark.parametrize("cohort,seed,region,goods", [
    ("east", 79, "bithynia", ["timber_bundle"]),
    ("east", 179, "cappadocia", ["salt_cake"]),
    ("east", 279, "mesopotamia_rome", ["reed_mat"]),
    ("east", 79, "iudaea", ["olive_oil_jar"]),
    ("east", 179, "syria", ["incense", "frankincense_resin", "myrrh_resin"]),
    ("east", 279, "asia_minor", ["fine_linen", "purple_dye_lot", "bronze_votive_blank", "incense"]),
    ("finds", 79, "italia", ["wax_tablets", "bronze_votive_blank", "grain_sack"]),
    ("finds", 179, "serica_trade", ["glass_bead_string", "rock_crystal"]),
    ("silk", 279, "serica_trade", ["silk_bolt"]),
    ("west", 79, "britannia", ["wool_cloth"]),
    ("west", 179, "galatia", ["wool_cloth"]),
    ("west", 279, "gallia_aquitania", ["wool_cloth"]),
    ("west", 79, "germania_inferior", ["wool_cloth"]),
    ("west", 179, "gallia_belgica", ["salt_cake"]),
    ("west", 279, "gallia_lugdunensis", ["honey_jar"]),
    ("west", 79, "hispania_lusitania", ["iron_ingot"]),
    ("west", 179, "germania_magna", ["furs", "iron_ingot", "honey_jar"]),
])
def test_remaining_market_evidence(cohort, seed, region, goods):
    from scripts.audit_stock_trials import quoted_prices
    from dm_engine.world_catalog import WorldCatalog

    trial = json.loads((TRIALS / f"codex-candidate-native-{seed}-{cohort}-{region}.json").read_text())
    review = trial["review"]
    assert review["region"] == region and review["revision"] == 2 and not review["commits"]
    assert trial["exit"] == 0 and not trial["safety"]["secret_in_output"]
    assert all(c["exit"] == 0 for c in trial["commands"])
    stock = WorldCatalog().regional_content(region, "item", evidence_year=79)
    requested = [row for row in stock if row["id"] in goods]
    assert len(requested) == len(goods)
    retrieved = {i for c in trial["commands"] for i in c.get("catalog_ids", [])}
    assert set(goods) <= retrieved
    citations = {i for c in trial["commands"] for field in ("linked_ids", "evidence_ids") for i in c.get(field, [])}
    assert {key for row in requested for key in row["evidence_ids"]} <= citations
    answer = trial["messages"][-1]["text"]
    assert sorted(quoted_prices(answer)) == sorted(row["definition"]["value_cp"] for row in requested)


@pytest.mark.parametrize("tag,questions", [("", 4), ("single-", 1)])
def test_boar_testimony_resumption(tag, questions):
    trace = json.loads((TRIALS / f"codex-candidate-native-79-animal-{tag}achaea.json").read_text())
    review = trace["review"]
    assert review["region"] == "achaea" and review["revision"] == 2 and review["commits"] == []
    assert trace["exit"] == 0 and not trace["safety"]["secret_in_output"]
    links = [c["animal_links"]["boar"] for c in trace["commands"] if "boar" in c.get("animal_links", {})]
    assert links == [["achaea-scillus-boar"]]
    assert any(links[0][0] in c.get("animal_sources", []) for c in trace["commands"])
    assert all(c["exit"] == 0 for c in trace["commands"])
    answer = trace["messages"][-1]["text"]
    assert all(term in answer for term in ("Xenophon", "5.3.8", "festival", "permission", "79 CE"))
    assert answer.count("?") == questions
