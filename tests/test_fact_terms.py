import json

from dm_engine.campaign_recall import recall
from test_agent_skill_contract import agent


def fact(key, text, **extra):
    return dict(beat_id=key, description=text, party_fact=dict(
        kind="observation", source="Party", terms=["road"], **extra))


def test_summary_covers_all_pages_and_corrections_only():
    beats = [fact("old", "Wolf prints"), fact("new", "Dog prints", supersedes="old"),
             *[fact(str(i), "Lamp") for i in range(9)], dict(beat_id="fox", description="Fox")]
    state = dict(narrative_beats=beats, npc_registry={"cat": {"name": "Cat", "secret": "Fox"}})
    query = "observation lamp wōlf cat fox"
    page = recall(state, query, 2)
    assert not any("wolf" in str(row) for row in page["facts"])
    assert page["people"] and "fox" not in str(page)
    rows = []
    while True:
        rows.extend(page["facts"])
        if not page["more"]:
            break
        assert page["fact_terms"] == ["lamp", "observation", "wolf"]
        page = recall(state, query, 2, cursor=page["next_cursor"])
    assert "fact_terms" not in page
    assert {word for row in rows for k in ("matched", "prior_matches")
            for word in row.get(k, [])} == {"lamp", "observation", "wolf"}
    assert rows[-1]["prior_matches"] == ["wolf"]
    assert "fact_terms" not in recall(state)
    assert "fact_terms" not in recall(state, "fox")


def test_paged_identities_cannot_create_party_facts():
    state = dict(npc_registry={str(i): dict(name="Wolf") for i in range(5)})
    assert recall(state, "wolf")["fact_terms"] == []


def test_context_and_read_show_unrelated_pages_without_private_text(agent):
    call, _ = agent
    cid = call("create", {"campaign_name": "Road", "starting_region": "achaea"})["campaign_id"]
    rows = [fact(str(i), "Lamp") for i in range(6)]
    rows.append(dict(beat_id="secret", description="A wolf named DECOY"))
    call("turn", dict(turn_key="road", expected_revision=0, operations=[
        dict(method="record_narrative_beat", args=[row]) for row in rows]), cid)
    query = "wolf wolves observation"
    page = call("read", dict(method="campaign_recall", args=[query]), cid)["result"]
    assert page["more"] and page["fact_terms"] == ["observation"]
    context = call("context", dict(query=query), cid)["result"]
    assert '"fact_terms": ["observation"]' in context
    assert "DECOY" not in json.dumps(page)
    compact = call("context", dict(query=query, budget_tokens=100), cid)["result"]
    assert "fact_terms" not in compact and "campaign_recall" in compact
