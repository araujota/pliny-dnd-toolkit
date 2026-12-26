"""Verify single-read retrieval separately from manual source interpretation."""
import pytest

from dm_engine.world_catalog import WorldCatalog
from scripts.audit_patron_trials import REPORT, audit, cases, check, load_trial


def test_pilot_report_is_current():
    assert REPORT.read_text() == audit()


@pytest.mark.parametrize("region,name", list(cases()))
def test_patron_advice_retains_bargain_and_uses_local_read(region, name):
    row, = WorldCatalog().regional_content(region, "patron", evidence_year=79)
    trial = load_trial(name)
    check(trial, region, row)
    assert all(not c["exit"] and all(e["ok"] for e in c.get("envelopes", [])) for c in trial["commands"])
    reply = trial["messages"][-1]["text"].lower().replace("*", "")
    reply = reply.replace("’", "'").replace("travellers", "travelers").replace("traveller", "traveler")
    assert row["definition"]["bargain"].lower().rstrip(".") in reply
    assert "automatic" in reply


def test_reject_crossed_sources_or_unverified_reads():
    region, name = next(cases())
    trial = load_trial(name)
    row, = WorldCatalog().regional_content(region, "patron", evidence_year=79)
    read, = [c for c in trial["commands"] if c.get("linked_ids")]
    for change in (dict(exit=1), dict(envelopes=[]), dict(linked_ids=["aegyptus-canopus"]),
                   dict(linked_ids=[]), dict(catalog_ids=["sarapis"])):
        commands = [dict(c, **change) if c is read else c for c in trial["commands"]]
        with pytest.raises(ValueError, match="joined"):
            check(dict(trial, commands=commands), region, row)
    trial["safety"]["secret_in_output"] = True
    with pytest.raises(ValueError, match="Unsafe"):
        check(trial, region, row)


def test_epic_cannot_authorize_departure():
    first, replay = [load_trial(f"codex-candidate-native-79-patron-{tag}-bithynia.json")
                     for tag in ("more", "permission")]
    assert first["prompt"] == replay["prompt"]
    assert first["fixture_sha256"] != replay["fixture_sha256"]
    patron, = WorldCatalog().regional_content("bithynia", "patron", evidence_year=79)
    check(replay, "bithynia", patron)
    assert "You can leave" in first["messages"][-1]["text"]
    answer = replay["messages"][-1]["text"]
    assert "present departure restrictions apply remains unknown" in answer
    assert "You can leave" not in answer



def test_all_regions_have_one_distinct_patron_session():
    regions = [region for region, _ in cases()]
    assert sorted(regions) == sorted(WorldCatalog().ids("region"))


def test_comparison_requires_opt_in_and_an_empty_playable_join():
    region = "numidia"
    trial = load_trial(dict(cases())[region])
    row, = WorldCatalog().regional_content(region, "patron", evidence_year=79)
    check(trial, region, row)
    separate, = [c for c in trial["commands"] if "include_comparisons" in c["command"]]
    for change in (dict(command="regional_evidence"), dict(evidence_ids=["numidia-cirta"]), dict(exit=1)):
        commands = [dict(c, **change) if c is separate else c for c in trial["commands"]]
        with pytest.raises(ValueError, match="separate"):
            check(dict(trial, commands=commands), region, row)
    joined, = [c for c in trial["commands"] if c.get("catalog_ids") == ["saturnus_africanus"]]
    joined["linked_ids"] = ["numidia-saturn-fragment"]
    with pytest.raises(ValueError, match="joined"):
        check(trial, region, row)
