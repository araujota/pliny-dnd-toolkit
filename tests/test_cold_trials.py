import json

import pytest

from scripts.audit_cold_trials import CASES, VERSIONS, cold_score, compare_cold


def creation(n=1):
    title, region = CASES[(n-1)//3]
    seed = (79, 179, 279)[(n-1)%3]
    return dict(seed=seed, runtime="Codex", model="default", skill="native", prompt=f"Create {title}",
                messages=[dict(s=10)], end_s=11, last_message_s=10, exit=0,
                review=dict(title=title, region=region, master_seed=seed, campaign_count=1,
                            revision=0, characters=0, commits=[]),
                commands=[dict(command="cat session.md SKILL.md && python scripts/pliny_agent.py list",
                               listed=True, output_bytes=140, guidance_bytes=100, files_read=2, exit=0, s=4),
                          dict(command="python scripts/pliny_agent.py create", created=True,
                               output_bytes=160, exit=0, s=8)])


@pytest.mark.parametrize("field,value", [
    ("title", "Other"), ("region", "italia"), ("master_seed", 179), ("campaign_count", 2),
    ("revision", 1), ("characters", 1), ("commits", [{"revision":1}]),
])
def test_cold_creation_checks_reopened_campaign(field, value):
    trial = creation()
    good = cold_score(trial, 1)
    assert good["correct"] and good["created"] == 8
    assert good["guidance"] == 100 and good["files"] == 2
    trial["review"][field] = value
    bad = cold_score(trial, 1)
    assert not bad["correct"] and bad["created"] == 120


def test_only_one_creation_allowed():
    trial = creation()
    trial["commands"].append(trial["commands"][-1])
    assert not cold_score(trial, 1)["correct"]


def test_cold_pairing_checks_seed_specific_installation_and_missing_observations(tmp_path):
    for n in range(1, 22):
        for version in VERSIONS:
            row = creation(n)
            seed = row["seed"]
            row.update(checkout=version, index_sha256=version, fixture_sha256=f"{version}-{seed}")
            path = tmp_path / f"codex-{version}-native-{seed}-fresh{n:02}.json"
            path.write_text(json.dumps(row))
    assert "| correct count | 21 | 21 |" in compare_cold(tmp_path)
    path.write_text(json.dumps(dict(row, fixture_sha256="drift")))
    with pytest.raises(ValueError, match="Installation changed"):
        compare_cold(tmp_path)
    path.unlink()
    with pytest.raises(ValueError, match="complete creation pairs"):
        compare_cold(tmp_path)


def test_checked_in_cold_report_matches_archived_sessions():
    from scripts.audit_cold_trials import TRIALS

    assert compare_cold(TRIALS) == (TRIALS / "cold.md").read_text()
