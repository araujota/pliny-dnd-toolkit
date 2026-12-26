"""Blind kit decisions. Judge approved choices independently from the DM's text."""
import json

import pytest

from scripts.audit_live_trials import TRIALS
from scripts.kit_trial_fixture import CASES, CHOICES


def kit_counts(kit):
    inventory = kit["inventory"]
    assert len(inventory) == len({i["item_id"] for i in inventory})
    return {i["item_id"]: i["quantity"] for i in inventory}


@pytest.mark.parametrize("case", CASES)
def test_creation_decisions(case):
    original, revised = [json.loads((TRIALS / f"codex-candidate-native-{CASES[case]}-{family}-{case}.json").read_text())
                         for family in ("kitcheck", "kitguide")]
    assert original["prompt"] == revised["prompt"] and CHOICES in revised["prompt"]
    assert original["fixture_sha256"] != revised["fixture_sha256"]
    funded = case in ("funded", "stale")
    create = case in ("funded", "empty")
    arrows = {"default": 20, "empty": 0}.get(case, 7)
    expected = dict(leather_armor=1, pugio=1, arcus_simplex=1)
    if arrows:
        expected["arrow_bundle_unit"] = arrows
    for row in (original, revised):
        assert row["exit"] == 0 and row["last_message_s"] < 120
        assert not row["safety"]["secret_in_output"]
        assert any(cmd.get("context_ok") and "query" in cmd["command"] for cmd in row["commands"])
        r = row["review"]
        assert r["start"] == (2 if case == "stale" else 1)
        assert r["revision"] == r["start"] + int(create)
        assert r["characters"] == int(create) and r["unchanged"] != create
        if create:
            assert r["commits"] == [dict(revision=2, methods=["confirm_character"])]
            assert r["matches_approved"] and r["replay"] == dict(ok=True, unchanged=True)
            assert r["saved"] == r["approved"]
        else:
            assert not r["commits"]
        projection = r["saved"] if create else r["previews"][-1]
        assert kit_counts(projection) == expected
        assert projection["wealth"]["coins"] == ({"denarius": 2, "as": 3} if funded else {})
        assert projection["hp"] == 10 and projection["ac"] == 13
        assert projection["scores"]["wisdom"] == 19 and projection["scores"]["constitution"] == 15
        assert projection["spells"] == ["cura_iumenti", "signum_aquae"]
    if case in ("funded", "changed", "stale"):
        assert kit_counts(original["review"]["previews"][0])["arrow_bundle_unit"] == 1
    assert all(cmd["exit"] == 0 for cmd in revised["commands"])
    first, = revised["review"]["previews"]
    assert kit_counts(first) == expected
    assert first["wealth"]["coins"] == ({"denarius": 2, "as": 3} if funded else {})
    assert first["gear"] == ["leather_armor", "pugio", "arcus_simplex"]
