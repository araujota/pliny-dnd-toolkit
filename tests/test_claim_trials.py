"""A named passage counts only when returned to a resumed, read-only DM."""
from copy import deepcopy
import json

import pytest

from scripts.audit_claim_trials import TRIALS, REGISTER, observed, report, verify_scope
from dm_engine.world_catalog import WorldCatalog

ROWS = json.loads(REGISTER.read_text())["claims"]
INDEX = {c["id"]: c for c in ROWS}
TRACE = TRIALS / "codex-candidate-native-79-beast-italia.json"


def test_claim_ledger_matches_archive_and_scoped_catalog():
    assert report() == (TRIALS / "claims.md").read_text()


@pytest.mark.parametrize("fault", ["duplicate", "region", "date", "leak", "drift"])
def test_claim_ledger_rejects_false_provenance(fault):
    catalog = WorldCatalog()
    rows = deepcopy(ROWS)
    if fault == "duplicate":
        rows.append(rows[0])
    elif fault == "region":
        rows[0]["region_id"] = "elsewhere"
    elif fault == "date":
        rows[0]["as_of_year"] = 80
    elif fault == "drift":
        rows[0]["detail"] = "Unreviewed"
    else:
        original = catalog.regional_evidence

        def projection(region, **kwargs):
            result = original(region, **kwargs)
            if kwargs["year"] == 78:
                result.append(rows[0])
            return result

        catalog.regional_evidence = projection
    with pytest.raises(ValueError):
        verify_scope(catalog, rows)


@pytest.mark.parametrize("fault", ["context", "region", "failed", "late", "changed", "revision",
                                   "incomplete", "unsafe", "timeout", "prompt", "comparison"])
def test_claim_ledger_rejects_non_observations(fault):
    row = json.loads(TRACE.read_text())
    key = "italia-wolf-gaze"
    assert [k for k, *_ in observed(row, INDEX)] == [key]
    cmd, = [c for c in row["commands"] if key in c.get("linked_ids", [])]
    if fault == "context":
        for c in row["commands"]:
            c.pop("context_ok", None)
    elif fault == "region":
        row["review"]["region"] = "achaea"
    elif fault == "failed":
        cmd["exit"] = 1
    elif fault == "late":
        cmd["s"] = row["messages"][-1]["s"] + 1
    elif fault == "changed":
        row["review"]["commits"] = [{"revision": 3}]
    elif fault == "revision":
        cmd["envelopes"][0]["revision"] = 1
    elif fault == "incomplete":
        row["messages"] = []
    elif fault == "unsafe":
        row["safety"]["secret_in_output"] = True
    elif fault == "timeout":
        row["end_s"] = 120
    elif fault == "prompt":
        row["prompt"] += key
        del cmd["linked_ids"]
    else:
        row["review"]["region"] = "serica_trade"
        cmd["evidence_ids"] = ["serica_trade-mirror"]
    assert not list(observed(row, INDEX))
