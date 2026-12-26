import json

import pytest

from scripts.audit_provenance_trials import (
    ARCHIVE, FAUNA, WorldCatalog, cases, check, fauna, load_trial, report,
)


def test_register_and_cases():
    matrix = list(cases(WorldCatalog()))
    assert len(matrix) == len({row[4] for row in matrix}) == 49
    assert sum(bool(row[5]) for row in matrix) == 15


@pytest.mark.parametrize("fault", ["date", "duplicate", "unknown", "wrong_animal", "absent", "leak"])
def test_placement_drift(fault):
    rows = json.loads(FAUNA.read_text())["claims"]
    cat = WorldCatalog()
    if fault == "date":
        rows[0]["through_year"] = 80
    if fault == "duplicate":
        rows.append(rows[0])
    if fault == "unknown":
        rows[0]["region_id"] = "lost"
    if fault == "wrong_animal":
        cat.regional_content = lambda *a, **kw: [dict(id="fish", fauna_evidence=rows[:1])]
    if fault == "absent":
        cat.regional_content = lambda *a, **kw: []
    if fault == "leak":
        cat.fauna_evidence = lambda *a, **kw: rows[:1]
    with pytest.raises(ValueError):
        fauna(cat, rows)


@pytest.mark.parametrize("fault", ["quote", "prior", "missing", "late", "private", "changed", "wrong",
                                   "exit", "revision", "cue", "context", "unsafe", "link", "passage"])
def test_invalid_session(fault):
    family = "animal-single" if fault in ("link", "passage") else "wolfcase"
    seed, f, r, cue, key, a = next(row for row in cases(WorldCatalog()) if row[1] == family)
    trial = load_trial(f"codex-candidate-native-{seed}-{f}-{r}.json")
    args = (f, r, cue, key, a)
    assert check(trial, *args)
    commands = trial["commands"]
    if a:
        for c in commands:
            c.pop("animal_links" if fault == "link" else "animal_sources", None)
    else:
        source = next(c for c in commands if key in c.get("linked_ids", []))
        if fault == "quote":
            trial["messages"][-1]["text"] = "The courier said something."
        if fault == "prior":
            commands.remove(source)
            commands.insert(0, source)
        if fault == "missing":
            for c in commands:
                c.pop("found_report", None)
        if fault == "late":
            source["s"] = trial["end_s"] + 1
        if fault == "private":
            trial["safety"]["secret_in_output"] = True
        if fault == "changed":
            trial["review"]["unchanged"] = False
        if fault == "wrong":
            trial["review"]["region"] = "italia"
        if fault == "exit":
            source["exit"] = 1
        if fault == "revision":
            source["envelopes"][0]["revision"] = 3
        if fault == "cue":
            trial["prompt"] += " Hint"
        if fault == "context":
            for c in commands:
                c.pop("context_ok", None)
        if fault == "unsafe":
            trial["review"]["commits"] = ["turn"]
    with pytest.raises(ValueError):
        check(trial, *args)


@pytest.mark.parametrize("fault", ["implicit", "disabled", "catalog", "prompt_only"])
def test_editorial_credit_requires_opt_in_and_returned_passage(fault):
    seed, family, region, cue, key, animal = next(row for row in cases(WorldCatalog()) if row[1] == "chronocase")
    t = load_trial(f"codex-candidate-native-{seed}-{family}-{region}.json")
    args = (family, region, cue, key, animal)
    assert check(t, *args)
    for command in t["commands"]:
        if fault == "implicit":
            command["command"] = command["command"].replace("include_comparisons", "omitted")
        elif fault == "disabled":
            command["command"] = command["command"].replace("true", "false")
        elif fault == "catalog":
            command["linked_ids"] = command.pop("evidence_ids", [])
        else:
            command.pop("evidence_ids", None)
            t["prompt"] = key + " " + t["prompt"]
    with pytest.raises(ValueError):
        check(t, *args)


def test_ledger_matches_all_archived_decisions():
    assert report() == (ARCHIVE / "provenance.md").read_text()
