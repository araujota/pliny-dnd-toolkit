"""Historical controls must stay attached to the installation on which they ran."""
import json
from pathlib import Path

import pytest

from scripts.audit_trial_versions import MANIFEST, SKILL, check, describe


def test_timing_report_is_bound_to_the_archived_builds():
    check(json.loads(MANIFEST.read_text()))


@pytest.mark.parametrize("build,field", [
    ("paired", "resume"), ("direct", "resume"), ("baseline", "resume"),
    ("direct", "cold"), ("baseline", "cold"), ("paired", "skill"),
])
def test_manifest_rejects_swapped_installations(build, field):
    manifest = json.loads(MANIFEST.read_text())
    evidence = manifest["builds"][build]
    if field == "resume":
        evidence["resume"] = "0" * 64
    elif field == "skill":
        evidence["files"][SKILL + "/SKILL.md"] = "1" * 64
    else:
        evidence["cold"]["179"] = evidence["cold"]["79"]
    with pytest.raises(ValueError, match="Installation mismatch"):
        check(manifest)


def test_default_seed_override_is_limited_to_the_disposable_manager():
    draw = b"master_seed = randbits(32)"
    manager = Path("campaign_mode_manager.py")
    other = Path("src/other.py")
    files = {manager: draw, other: draw}
    result = describe(files)
    assert result["cold"]["79"] == describe({manager: b"master_seed = 79", other: draw}, False)["resume"]
    assert files[manager] == draw
    assert len(set(result["cold"].values())) == 3
    with pytest.raises(ValueError):
        describe({manager: draw * 2})
