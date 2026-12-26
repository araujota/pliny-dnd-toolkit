"""Verify replay isolation without invoking any model."""
import re
import shutil
from pathlib import Path

import pytest

from scripts.prepare_regional_trial import (
    MARKER, SKILLS, bridge, fingerprint, load_trial, prepare,
)

TRACE = "codex-candidate-native-79-patron-achaea.json"


@pytest.mark.parametrize("layout", SKILLS)
def test_rebuild_is_isolated_and_marks_build_drift(layout):
    run = prepare(TRACE, layout)
    root = Path(run["directory"])
    try:
        assert not root.stat().st_mode & 0o077
        assert not (root / "openspec").exists()
        assert not (root / "tests").exists()
        assert {path for path in SKILLS.values() if (root / path).exists()} == {SKILLS[layout]}
        assert MARKER not in run["prompt"] and "campaign_ID" not in run["prompt"]
        assert SKILLS[layout] + "/SKILL.md" in run["prompt"]
        cid = re.search(r"Campaign ID (campaign_\w+)", run["prompt"])[1]
        status = bridge(root, "status", campaign=cid)
        assert status["revision"] == 2 and status["character_count"] == 1
        assert len(bridge(root, "list")["campaigns"]) == 1
        row, = bridge(root, "read", dict(method="regional_content", args=["achaea", "patron"],
                                         kwargs=dict(evidence_year=79)), cid)["result"]
        assert row["id"] == "asclepius" and row["evidence"][0]["passage"] == "8.6.15"
        assert fingerprint(root) == run["fixture_sha256"]
        assert run["same_build"] == (run["fixture_sha256"] == load_trial(TRACE)["fixture_sha256"])
        if layout != "native":
            assert not run["same_build"]
        (root / SKILLS[layout] / "SKILL.md").write_text("changed")
        assert fingerprint(root) != run["fixture_sha256"]
    finally:
        shutil.rmtree(root)


@pytest.mark.parametrize("name", ["../" + TRACE, "/" + TRACE, "codex-candidate-native-79-arc01.json",
                                  "codex-candidate-native-79-patron-../invalid.json"])
def test_only_courier_archives(name):
    with pytest.raises(ValueError):
        load_trial(name)


def test_every_linked_market_trace_is_supported():
    from scripts.audit_stock_trials import REPORT
    names = set(re.findall(r"\(([^()]+\.json)\)", REPORT.read_text()))
    # The reviewed price register is a separate artifact, never a playable transcript.
    assert "../stock-answers.json" in names
    names.remove("../stock-answers.json")
    assert names
    for name in names:
        assert load_trial(name)["review"]["region"]
