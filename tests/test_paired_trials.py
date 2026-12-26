import json

import pytest

from scripts.audit_paired_trials import compare, score


def session():
    return dict(runtime="Codex", skill="native", model="default", prompt="Recap",
                fixture_sha256="a"*64, index_sha256="b"*64,
                messages=[dict(s=10)], end_s=11, last_message_s=10, exit=0,
                review=dict(revision=1, commits=[]), commands=[
                    dict(command="cat SKILL.md", s=2, output_bytes=80, exit=0),
                    dict(command="head guide.md && python scripts/pliny_agent.py list",
                         s=3, listed=True, exit=0, output_bytes=40),
                    dict(command="python scripts/pliny_agent.py context", s=5,
                         context_ok=True, exit=0, output_bytes=100)])


def test_mixed_reads_failed_first_attempt_and_timeout():
    row = session()
    result = score(row)
    assert result["reads"] == 2 and result["mixed"] == 1 and result["guidance"] == 80
    assert result["first"] and result["context"] == 5
    row["commands"].insert(1, dict(command="python scripts/pliny_agent.py status", s=2.5, exit=1))
    row.update(messages=[], exit=-15, end_s=121)
    result = score(row)
    assert not result["first"] and result["errors"] == 1
    assert result["failed"] and result["total"] == 120 and result["listed"] == 3


def test_pairing_requires_same_prompt_and_stable_installations(tmp_path):
    for n in range(1, 22):
        for v in ("baseline", "candidate"):
            seed = (79, 179, 279)[(n-1) % 3]
            path = tmp_path / f"codex-{v}-native-{seed}-paired{n:02}.json"
            row = dict(session(), checkout=v, seed=seed, last_message_s=n)
            path.write_text(json.dumps(row))
    assert "| total p95 | 20 | 20 |" in compare(tmp_path)
    for key, message in [("prompt", "Unmatched"), ("fixture_sha256", "Installation changed")]:
        path.write_text(json.dumps({**row, key: "changed"}))
        with pytest.raises(ValueError, match=message):
            compare(tmp_path)
    path.unlink()
    with pytest.raises(ValueError, match="complete pairs"):
        compare(tmp_path)


def test_archived_comparison_is_reproducible():
    from scripts.audit_paired_trials import TRIALS

    assert (TRIALS / "paired.md").read_text() == compare(TRIALS)
    assert (TRIALS / "direct.md").read_text() == compare(TRIALS, direct=True)


def test_routing_replays_do_not_enter_direct_benchmark():
    from scripts.audit_paired_trials import TRIALS
    assert (TRIALS / "codex-candidate-native-79-motif-direct-aegyptus.json").is_file()
    assert compare(TRIALS, direct=True) == (TRIALS / "direct.md").read_text()
