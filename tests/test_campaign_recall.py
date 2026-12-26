import json

from test_agent_skill_contract import agent


def test_recall_across_restarts_privacy_correction_and_rollback(agent):
    call, _ = agent
    cid = call("create", {"campaign_name":"Witness", "starting_region":"aegyptus"})["campaign_id"]

    def fact(key, text, source="Porter", **extra):
        return dict(method="record_narrative_beat", args=[dict(beat_id=key, description=text,
                    party_fact=dict(kind="testimony", source=source, terms=["linen", "jetty"], **extra))])

    def commit(key, revision, *ops, ok=True):
        return call("turn", dict(turn_key=key, expected_revision=revision, operations=list(ops)), cid, success=ok)

    def recall(query):
        return call("read", dict(method="campaign_recall", args=[query]), cid)["result"]

    intro = fact("first", "A bundle went east.")
    commit("first", 0, intro, dict(method="record_npc", args=["hori", dict(name="Hōri", secret="HIDDEN")]),
           dict(method="set_extension", args=["local:alexandria_serapeum", "linen", "HIDDEN"]))
    commit("later", 1, *[dict(method="record_narrative_beat", args=[dict(beat_id=str(i),
                                description=f"Other event {i}")]) for i in range(8)])
    context = call("context", dict(query="Hori linen"), cid)["result"]
    assert "A bundle went east" in context and "HIDDEN" not in context
    found = recall("HORI linen")
    assert found["facts"][0]["committed_revision"] == 1
    assert found["people"] == [dict(entity_id="hori", name="Hōri")]
    assert found["facts"][0]["source"] == "Porter" and "HIDDEN" not in json.dumps(found)
    assert recall("lin")["facts"] == [] and recall("HIDDEN")["people"] == []
    fix = fact("correction", "It went west.", supersedes="first")
    commit("bad", 2, fix, dict(method="record_npc", args=["invalid", {}]), ok=False)
    assert recall("linen") == {**found, "people": []}
    commit("wrong", 2, fact("other", "False", "Guard", supersedes="first"), ok=False)
    commit("fix", 2, fix, fact("second", "A second account.", "Guard"))
    commit("fix", 2, fix, fact("second", "A second account.", "Guard"))
    assert [b["beat_id"] for b in recall("linen")["facts"]] == ["second", "correction"]
    assert "went east" not in call("context", dict(query="linen"), cid)["result"]
    assert call("status", campaign=cid)["revision"] == 3

    final = fact("final", "The cargo stayed here.", supersedes="correction")
    final["args"][0]["party_fact"]["terms"] = ["cargo"]
    commit("final", 3, final)
    result = recall("east west")
    assert result["facts"] == [dict(beat_id="final", source="Porter", kind="testimony",
                                    description="The cargo stayed here.", matched=[],
                                    prior_matches=["east", "west"], committed_revision=4)]
    assert [r["beat_id"] for r in recall("linen")["facts"]] == ["second", "final"]
    assert [r["beat_id"] for r in recall("")["facts"]] == ["final", "second"]
    assert "went east" not in call("context", dict(query="east"), cid)["result"]


def test_invalid_correction_cannot_hide_a_different_source():
    from dm_engine.campaign_recall import recall

    def row(key, source, **extra):
        return dict(beat_id=key, description="The cargo stayed here.",
                    party_fact=dict(kind="testimony", source=source, terms=["cargo"], **extra))
    campaign = dict(narrative_beats=[row("a", "Porter"), row("b", "Guard", supersedes="a"),
                                     row("c", "Porter", supersedes="missing")])
    assert [r["beat_id"] for r in recall(campaign, "cargo")["facts"]] == ["a"]


def test_direct_context_same_title_never_falls_back(agent):
    call, _ = agent
    first, second = [call("create", dict(campaign_name="Crossing", starting_region=region))["campaign_id"]
                     for region in ("aegyptus", "achaea")]
    assert first != second
    for cid, own, foreign in ((first, "aegyptus-canopus", "achaea-harbours"),
                              (second, "achaea-harbours", "aegyptus-canopus")):
        response = call("context", dict(query="harbours"), cid)
        assert response["campaign_id"] == cid and response["revision"] == 0
        assert own in response["result"] and foreign not in response["result"]
    rejected = call("context", dict(query="harbours"), first+"missing", success=False)
    assert "result" not in rejected
    assert {r["campaign_id"] for r in call("list")["campaigns"]} == {first, second}


def test_narrative_identity_error_directs_dm_to_public_evidence(agent):
    call, _ = agent
    cid = call("create", {"campaign_name": "Courier"})["campaign_id"]
    call("turn", dict(turn_key="witness", expected_revision=0, operations=[
        dict(method="record_npc", args=["courier", dict(name="Courier", secret="PRIVATE_DECOY")]),
        dict(method="record_narrative_beat", args=[dict(beat_id="letter", description="A red ribbon.",
             party_fact=dict(kind="testimony", source="Courier", terms=["ribbon"]))])]), cid)
    for method in ("actor", "visible_npc"):
        error = call("read", dict(method=method, args=["courier"]), cid, success=False)
        assert "campaign_recall" in error["error"] and "PRIVATE_DECOY" not in str(error)
    result = call("read", dict(method="campaign_recall", args=["courier"]), cid)
    assert result["revision"] == 1 and result["result"]["facts"][0]["description"] == "A red ribbon."
    assert "PRIVATE_DECOY" not in str(result)


def test_discovered_local_inquiry_example_is_scoped_and_does_not_infer_knowledge(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Two accounts", starting_region="aegyptus"))["campaign_id"]
    call("turn", dict(turn_key="heard", expected_revision=0, operations=[
        dict(method="record_npc", args=["witness", dict(name="Petosiris", location_id="alexandria_serapeum")]),
        dict(method="record_narrative_beat", args=[dict(beat_id="letter", description="A red ribbon.",
             party_fact=dict(kind="testimony", source="Petosiris", terms=["ribbon"]))])]), cid)
    guide = call("read", dict(method="operations", args=["local_inquiry"]), cid)["result"]
    example, = [r["example"] for r in guide["operations"] if r["method"] == "local_inquiry"]
    assert example["kwargs"] == {"entity_id":"witness"}
    scoped = call("read", example, cid)
    assert scoped["result"]["knows"] == [] and scoped["revision"] == 1
    assert call("read", dict(method="campaign_recall", args=["ribbon"]), cid)["result"]["facts"]


def test_public_provenance_requires_exact_committed_beat_and_uses_earliest_revision():
    from dm_engine.campaign_recall import recall
    beat = dict(beat_id="heard", description="Noon", party_fact=dict(
        source="Courier", terms=["time"], kind="testimony"))
    state = dict(revision=6, narrative_beats=[beat], turn_receipts={})

    def fact():
        result = recall(state, "time")
        assert "PRIVATE" not in json.dumps(result)
        return result["facts"][0]

    def add(rev, request, result, method="record_narrative_beat"):
        state["turn_receipts"][f"PRIVATE-{rev}"] = dict(revision=rev, operations=[
            dict(method="record_npc", args=["private", {"secret":"PRIVATE"}]),
            dict(method=method, kwargs=dict(beat=request))], results=[{"secret":"PRIVATE"}, result])

    assert "committed_revision" not in fact()
    add(1, beat, dict(beat, description="Changed"))
    add(2, dict(beat, description="Changed"), beat)
    add(3, beat, beat, "record_location")
    add(7, beat, beat)
    assert "committed_revision" not in fact()
    add(6, beat, beat)
    add(4, beat, beat)
    assert fact()["committed_revision"] == 4
    assert "committed_revision" not in beat


def test_tight_budget_shows_whole_top_fact_or_a_lookup_hint():
    from dm_engine.context_assembler import get_turn_context

    facts = [dict(beat_id=f"account-{i}", kind="testimony", source="Hōri", committed_revision=i+1,
                  description="船" * 210, matched=["linen"]) for i in range(3)]
    recall = dict(facts=facts, people=[dict(entity_id="hori", name="Hōri")], more=False,
                  latest_rest=dict(hours=1), local_stashes=[dict(name="Crate")])

    def render(budget, records=recall):
        return get_turn_context("aegyptus", campaign_state={"story":{}},
                                budget_tokens=budget, recall=records)

    tiny = render(50)
    assert "## Region" in tiny and "Authoritative current state" in tiny
    assert "campaign_recall" in tiny and "inspect_custody" in tiny and "account-0" not in tiny
    assert "Context limited" not in render(50, dict(facts=[], people=[], more=False))
    partial = next(ctx for ctx in (render(n) for n in range(100, 1500, 25))
                   if "account-0" in ctx and "account-1" not in ctx)
    payload = json.loads(next(line for line in partial.splitlines() if '"account-0"' in line))
    assert payload == dict(facts=facts[:1], people=[], more=True)
    full = render(4000)
    assert "Context limited" not in full
    assert json.loads(next(line for line in full.splitlines() if '"account-0"' in line)) == recall


def test_deep_recall_paging_is_scoped_and_restart_safe(agent):
    call, _ = agent
    cid, other = [call("create", {"campaign_name": name, "starting_region": "aegyptus"})["campaign_id"]
                  for name in ("Letters", "Copy")]
    beats = [dict(method="record_narrative_beat", args=[dict(
        beat_id=f"letter-{i}", description=f"Dispatch {i}",
        party_fact=dict(kind="testimony", source="Hōri", terms=["porter"]))]) for i in range(15)]
    beats.append(dict(method="record_narrative_beat", args=[dict(
        beat_id="amend", description="Correction", party_fact=dict(kind="testimony", source="Hōri",
        terms=["porter"], supersedes="letter-1"))]))
    beats.append(dict(method="record_npc", args=["porter", dict(name="Porter", secret="NO-PEEK")]))
    for campaign in (cid, other):
        call("turn", dict(turn_key="letters", expected_revision=0, operations=beats), campaign)

    def page(cursor=None, *, query="porter", campaign=cid, ok=True, limit=4):
        return call("read", dict(method="campaign_recall", args=[query],
                                  kwargs=dict(cursor=cursor, limit=limit)), campaign, success=ok)

    first = page()["result"]
    cursor = first["next_cursor"]
    assert len(first["facts"]) == 4 and first["people"][0]["name"] == "Porter"
    assert "NO-PEEK" not in str(first)
    for bad in ("", False, 2, "bad", cursor + "a", "0" * 5000):
        assert "restart" in page(bad, ok=False)["error"].lower()
    for change in (dict(query="letters"), dict(campaign=other)):
        assert "restart" in page(cursor, ok=False, **change)["error"].lower()
    records = first["facts"][:]
    current = first
    while current["more"]:
        current = page(current["next_cursor"], query="PORTER", limit=3)["result"]
        assert not current["people"] and len(current["facts"]) <= 3
        records.extend(current["facts"])
    assert "next_cursor" not in current
    assert [r["beat_id"] for r in records] == ["amend", *[f"letter-{i}" for i in range(14, 1, -1)], "letter-0"]
    assert all(r["committed_revision"] == 1 for r in records)
    assert call("status", campaign=cid)["revision"] == 1
    call("turn", dict(turn_key="later", expected_revision=1,
                      operations=[dict(method="set_world_flag", args=["changed", True])]), cid)
    assert "restart" in page(cursor, ok=False)["error"].lower()


def test_identity_only_search_has_a_last_page():
    from dm_engine.campaign_recall import recall
    campaign = dict(campaign_id="market", revision=7,
                    npc_registry={f"stall-{i}": dict(name="Merchant", secret="NO-PEEK") for i in range(11)})
    first = recall(campaign, "merchant", limit=10)
    second = recall(campaign, "merchant", cursor=first["next_cursor"])
    assert len(first["people"]) == 10 and len(second["people"]) == 1
    assert not second["more"] and "next_cursor" not in second
    assert "NO-PEEK" not in str([first, second])


def test_continue_from_context_without_skipping_a_compacted_fact(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Messages", starting_region="aegyptus"))["campaign_id"]
    beats = [dict(method="record_narrative_beat", args=[dict(beat_id=f"note-{i}",
             description=f"Item {i} at the dock", party_fact=dict(
                 kind="observation", source="Party", terms=["dock"]))]) for i in range(14)]
    call("turn", dict(turn_key="messages", expected_revision=0, operations=beats), cid)
    text = call("context", dict(query="dock"), cid)["result"]
    block = next(json.loads(line) for line in text.splitlines() if '"next_cursor"' in line)
    assert [r["beat_id"] for r in block["facts"]] == ["note-13", "note-12", "note-11"]
    second = call("read", dict(method="campaign_recall", args=["dock"],
                               kwargs=dict(cursor=block["next_cursor"], limit=10)), cid)["result"]
    assert second["facts"][0]["beat_id"] == "note-10" and second["facts"][-1]["beat_id"] == "note-1"
    tiny = call("context", dict(query="dock", budget_tokens=50), cid)["result"]
    assert "next_cursor" not in tiny and "campaign_recall" in tiny


def test_fast_ascii_matches_normalized_word_boundaries():
    from dm_engine.campaign_recall import words

    assert words("HORI_SEAL-42...west's") == words("Hōri seal 42 WEST S")
    assert words("港口 Δῶρον") == {"港口", "δωρον"}


def test_paging_preserves_relevance_and_historical_matches():
    from dm_engine.campaign_recall import recall

    def beat(key, description, **extra):
        return dict(beat_id=key, description=description,
                    party_fact=dict(kind="testimony", source="Keeper", terms=["store"], **extra))

    state = dict(campaign_id="market", revision=4, narrative_beats=[
        beat("early", "Bronze vessel"),
        beat("other", "Bronze seal"),
        beat("update", "Clay seal", supersedes="early"),
        beat("last", "Clay seal"),
    ])
    query = "bronze seal"
    first = recall(state, query, limit=1)
    second = recall(state, query, limit=1, cursor=first["next_cursor"])
    last = recall(state, query, limit=1, cursor=second["next_cursor"])
    assert [page["facts"][0]["beat_id"] for page in (first, second, last)] == ["other", "update", "last"]
    assert second["facts"][0]["prior_matches"] == ["bronze"]
    assert "Bronze vessel" not in str([first, second, last])
    assert last["more"] is False


def test_kind_and_explicit_alias_recover_old_commitment_without_private_fields():
    from dm_engine.campaign_recall import recall

    pledge = dict(beat_id="jar", description="Deliver the blue jar to the ferryman before dusk.",
                  party_fact=dict(kind="promise", source="Meryt", terms=["boatman", "north quay"]))
    noise = [dict(beat_id=f"basket-{i}", description="Another delivery.",
                  party_fact=dict(kind="observation", source="Porter", terms=["basket"]))
             for i in range(12)]
    state = dict(narrative_beats=[pledge, *noise, dict(beat_id="private", description="promise boatman")])
    for term in ("promise", "boatman", "ferryman"):
        result = recall(state, term)
        assert [(r["beat_id"], r["matched"]) for r in result["facts"]] == [("jar", [term])]
    assert not recall(state, "oath")["facts"]
