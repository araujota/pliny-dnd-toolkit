import json

import pytest

from scripts.audit_creation_release import MANIFEST, TRIALS, report


@pytest.mark.parametrize("fault", ["hash", "index", "skill", "order", "runtime", "baseline"])
def test_cold_cohort_detects_drift(tmp_path, fault):
    manifest = json.loads(MANIFEST.read_text())
    for version in ("baseline", "candidate"):
        path = TRIALS / f"codex-{version}-native-79-begin01.json"
        row = json.loads(path.read_text())
        if version == "candidate":
            if fault == "baseline":
                manifest["baseline_commit"] = "other"
            elif fault == "order":
                row["start_ns"] = 1
            elif fault == "hash":
                row["fixture_sha256"] = manifest["candidate"]["cold"]["179"]
            elif fault == "index":
                row["index_sha256"] = manifest["baseline"]["files"][".agents/skills/pliny-dm/SKILL.md"]
            else:
                row[fault] = "other"
        (tmp_path / path.name).write_text(json.dumps(row))
    with pytest.raises(ValueError, match="mismatch|Unexpected baseline"):
        report(tmp_path, manifest)


def test_cold_release_matches_preserved_sessions():
    assert report(TRIALS, json.loads(MANIFEST.read_text())) == (TRIALS / "begin.md").read_text()
