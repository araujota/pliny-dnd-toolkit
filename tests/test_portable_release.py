"""Keep portable measurements separate and reject partial or inconsistent cohorts."""
import json

import pytest

from scripts.audit_portable_release import MANIFEST, SKILL, expected, inspect, verify_builds
from scripts.audit_resume_release import TRIALS


def sample(tmp_path):
    manifest = json.loads(MANIFEST.read_text())
    for name, tag, _, seed, version in list(expected())[:2]:
        # Synthetic controls exercise the verifier without fabricating live evidence.
        row = json.loads((TRIALS / name.replace("-portable-", "-native-")).read_text())
        row["skill"] = SKILL
        row["prompt"] = row["prompt"].replace(".agents/skills/", "skills/")
        row["fixture_sha256"] = manifest[version]["resume"]
        row["index_sha256"] = manifest[version]["files"][SKILL + "/SKILL.md"]
        (tmp_path / name).write_text(json.dumps(row))
    return manifest


@pytest.mark.parametrize("fault", ["runtime", "skill", "fixture_sha256", "prompt", "start_ns",
                                    "index_sha256", "model", "seed", "end_s", "checkout"])
def test_portable_pair_drift(tmp_path, fault):
    manifest = sample(tmp_path)
    assert len(inspect(tmp_path, manifest, partial=True)) == 2
    path = tmp_path / list(expected())[1][0]
    row = json.loads(path.read_text())
    row[fault] = 0 if fault in ("start_ns", "end_s", "seed") else "changed"
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError):
        inspect(tmp_path, manifest, partial=True)


def test_incomplete_or_wrong_portable_sample(tmp_path):
    manifest = sample(tmp_path)
    with pytest.raises(ValueError, match="complete"):
        inspect(tmp_path, manifest)
    (tmp_path / next(expected())[0]).unlink()
    with pytest.raises(ValueError, match="Missing"):
        inspect(tmp_path, manifest, partial=True)


def test_wrong_installation_rejected(tmp_path):
    manifest = json.loads(MANIFEST.read_text())
    with pytest.raises(ValueError, match="installation"):
        verify_builds(manifest, tmp_path)
