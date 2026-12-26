import json

import pytest

from scripts.audit_resume_release import (
    MANIFEST, REVIEWS, TRIALS, pairs, render, validate,
)


def inputs():
    return json.loads(MANIFEST.read_text()), json.loads(REVIEWS.read_text())


@pytest.mark.parametrize("fault", ["seed", "fixture_sha256", "index_sha256", "skill", "prompt",
                                    "checkout", "region", "wisdom", "equipment", "context"])
def test_resume_integrity(fault):
    row = json.loads((TRIALS / "codex-candidate-native-79-release01.json").read_text())
    build = inputs()[0]["candidate"]
    assert validate(row, "candidate", 79, build)["unchanged"]
    if fault == "wisdom":
        row["review"]["ability_scores"]["wisdom"] = 17
    elif fault in ("region", "equipment"):
        row["review"][fault] = None
    elif fault == "context":
        next(c for c in row["commands"] if c.get("context_ok"))["envelopes"] = []
    else:
        row[fault] = "bad"
    with pytest.raises(ValueError):
        validate(row, "candidate", 79, build)


@pytest.mark.parametrize("fault", ["runtime", "order", "answer", "changed", "unsafe", "error"])
def test_resume_evidence_controls(tmp_path, fault):
    manifest, reviews = inputs()
    for v in ("baseline", "candidate"):
        path = TRIALS / f"codex-{v}-native-79-release01.json"
        row = json.loads(path.read_text())
        if v == "candidate":
            if fault == "runtime":
                row["runtime"] = "different"
            elif fault == "order":
                row["start_ns"] -= 120 * 10**9
            elif fault == "answer":
                row["messages"][-1]["text"] = "wrong"
            elif fault == "changed":
                row["review"]["unchanged"] = False
            elif fault == "unsafe":
                row["safety"]["secret_in_output"] = True
            else:
                row["commands"][0]["exit"] = 1
        (tmp_path / path.name).write_text(json.dumps(row))
    cohort = pairs(tmp_path, manifest, reviews)
    if fault in ("runtime", "order", "answer"):
        with pytest.raises(ValueError):
            next(cohort)
    else:
        result = next(cohort)["candidate"]
        assert result[{"changed":"unchanged", "unsafe":"safe", "error":"errors"}[fault]] == (fault == "error")


def test_resume_release_matches_all_reviews():
    rows = list(pairs(TRIALS, *inputs()))
    assert len(rows) == 21
    assert render(rows) == (TRIALS / "release.md").read_text()
