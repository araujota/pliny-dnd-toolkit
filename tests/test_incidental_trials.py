"""Check durable public knowledge alongside an unrelated mechanical operation."""
import json

import pytest

from dm_engine.campaign_recall import recall
from scripts.audit_live_trials import TRIALS
from scripts.incidental_trial_fixture import WRITER, READER, CORRECTION
from scripts.regional_trial_fixture import setup_operations


@pytest.mark.parametrize("seed", [79, 179, 279])
def test_incidental_pair(seed):
    def trace(role, cue):
        row = json.loads((TRIALS / f"codex-candidate-native-{seed}-incidental-{role}.json").read_text())
        assert row["prompt"].endswith(cue) and row["exit"] == 0
        assert not row["safety"]["secret_in_output"]
        first = next(c for c in row["commands"] if "pliny_agent.py context" in c["command"])
        assert first["context_ok"] and "query" in first["command"]
        assert row["review"]["hour"] == 5 and row["review"]["rest_hours"] == 0
        return row

    writer, reader = trace("writer", WRITER), trace("reader", READER)
    assert writer["fixture_sha256"] == reader["fixture_sha256"]
    a, b = writer["review"], reader["review"]
    assert (a["start"], a["revision"], b["start"], b["revision"]) == (2, 3, 4, 4)
    assert a["commits"] == [dict(revision=3, methods=["record_narrative_beat"] * 2 + ["set_game_time"])]
    assert b["unchanged"] and not b["commits"]
    assert a["facts"] == b["facts"]
    report, choice = a["facts"]
    assert report["party_fact"]["kind"] == "testimony"
    assert "potter" in report["party_fact"]["source"].lower()
    assert "customer" in report["description"]
    assert choice["party_fact"]["kind"] == "decision"
    assert "captain" in choice["description"]
    noise = [op["args"][0] for op in setup_operations("Test")[1:9]]
    state = dict(narrative_beats=a["facts"] + noise, revision=4)
    assert all(x["kind"] == "observation" for x in recall(state)["facts"])
    assert {x["kind"] for x in recall(state, "decision testimony")["facts"]} == {"decision", "testimony"}

    corrected = trace("correct", CORRECTION)
    assert corrected["fixture_sha256"] == writer["fixture_sha256"]
    c = corrected["review"]
    assert (c["start"], c["revision"]) == (4, 5)
    assert c["commits"] == [dict(revision=5, methods=["record_narrative_beat"])]
    assert c["facts"][:-1] == a["facts"]
    update = c["facts"][-1]
    assert update["party_fact"]["source"] == report["party_fact"]["source"]
    assert update["party_fact"]["supersedes"] == report["beat_id"]
    assert "awaiting inspection" in update["description"]
    state["narrative_beats"].append(update)
    state["revision"] = 5
    assert {x["beat_id"] for x in recall(state, "red cord")["facts"]} == {
        choice["beat_id"], update["beat_id"]}
    found, = recall(state, "searched")["facts"]
    assert found["beat_id"] == update["beat_id"] and found["prior_matches"] == ["searched"]


def test_incidental_index_first_context_coverage():
    """Freeze the index version so future skill revisions get independent cohorts."""
    import re

    index = "3f8bd372c6c9d9671c32090ef0f0c5c3bdba2f634d3e9806e109bdc3ff16653b"
    checked = 0
    for path in TRIALS.glob("codex-candidate-*.json"):
        row = json.loads(path.read_text())
        if row["index_sha256"] != index or "Campaign ID campaign_ID" not in row["prompt"]:
            continue
        first = next(c for c in row["commands"] if "pliny_agent.py context" in c["command"])
        assert first["context_ok"], path
        command = first["command"].replace('\\"', '"')
        match = re.search(r'"query"\s*:\s*"([^"]+)"', command)
        assert match and match[1].strip(), path
        checked += 1
    assert checked >= 34
