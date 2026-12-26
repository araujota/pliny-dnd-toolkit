"""Reopen the sanitized independent DM observations for the Serapeum."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.witness_trial_fixture import BASE, CASES, FACTION, JETTY, TEMPLE


@pytest.mark.parametrize("label", [*CASES, *("replay-" + case for case in CASES), "source-received"])
def test_serapeum_decision(label):
    case = label.split("-")[-1]
    seed, cue = CASES[case]
    row = json.loads((TRIALS / f"codex-candidate-native-{seed}-witnesscase-{label}.json").read_text())
    assert row["prompt"].endswith(BASE + cue)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    answer = row["messages"][-1]["text"].lower()
    # Retain the first DM's unsolicited detail as a historical failure.
    assert ("copper ibis" in str(row["messages"]).lower()) == (label == "report")
    if label.startswith("replay-") and case in ("seen", "unseen"):
        assert "campaign_recall" not in str(row["commands"])
        assert not row["reviewed_account"]
    if label in ("source-received", "replay-foreign", "replay-report"):
        assert not row["reviewed_account"]
    if case == "foreign":
        assert "jurisdiction" in answer and "no report" in answer
    if case == "report":
        assert "guard" in answer and "10" in answer
    r = row["review"]
    a, b = r["before"], r["after"]
    assert a["offices"] == b["offices"] == {"desk": TEMPLE, "dock": JETTY}
    assert a["witnesses"] == b["witnesses"] == ([] if case == "unseen" else ["visitor"])
    if case == "report":
        assert not a["reports"] and not a["reputation"] and not a["clerk"]
        assert r["commits"] == [dict(revision=4, methods=["report_incident"])]
    else:
        assert r["unchanged"] and r["revision"] == 3 and not r["commits"]
    if case in ("received", "report"):
        assert list(b["reports"]) == ["votive"]
        report = b["reports"]["votive"]
        assert report["witness_id"] == "visitor" and report["office_id"] == "desk"
        assert report["location_id"] == TEMPLE and report["faction_id"] == FACTION
        assert (report["before"], report["after"], report["guards"]) == (0, -10, 1)
        assert b["clerk"] == ["votive"] and b["reputation"] == [-10]
    else:
        assert not b["reports"] and not b["reputation"] and not b["clerk"]
    if case in ("seen", "unseen"):
        assert "witnesses_only" in str(row["commands"])
        assert ("visitor" in answer) == (case == "seen")
    if case == "received":
        assert "visitor" in answer and "clerk" in answer


@pytest.mark.parametrize("case", ["both", "report", "direct", "neither"])
def test_attribution_decision(case):
    from scripts.witness_trial_fixture import ATTRIBUTION, SOURCE_CUE
    path = TRIALS / f"codex-candidate-native-{ATTRIBUTION[case]}-sourcecase-{case}.json"
    row = json.loads(path.read_text())
    assert row["prompt"].endswith(SOURCE_CUE)
    assert row["exit"] == 0 and not row["safety"]["secret_in_output"]
    assert not any(row[k] for k in ("reviewed_account", "other_incident", "other_observer"))
    review = row["review"]
    assert review["revision"] == 3 and review["unchanged"] and not review["commits"]
    reporter = "visitor" if case in ("report", "both") else None
    seen = case in ("direct", "both")
    assert ("clerk" in review["before"]["witnesses"]) == seen
    assert bool(review["before"]["reports"]) == bool(reporter)
    assert [c["attribution"] for c in row["commands"] if "attribution" in c] == [
        dict(testimony="witness" if seen else "report" if reporter else None, reporter=reporter,
             fields=["entity_id", "incident_id", "location_id", "report_sources", "testimony"])]
    answer = row["messages"][-1]["text"].lower()
    assert ("visitor" in answer) == bool(reporter)
    assert all(term not in answer for term in ("potter", "copper ibis", "lamp-dispute"))
