"""Raw bridge, repository replay and perspective tests. All campaigns disposable."""

# ruff: noqa: F811

import pytest
from campaign_mode_manager import CampaignModeManager
from dm_engine.campaign_repository import StateConflict
from dm_engine.continuity import READS, WRITES
from test_build_policy import BUILD, manager  # noqa: F401
from test_agent_skill_contract import agent  # noqa: F401
from test_multiplayer_guard import FakeRelay, Host


def op(method, *args, **kwargs):
    return dict(method=method, args=list(args), kwargs=kwargs)


def turn(m, key, *ops):
    return m.apply_turn(key, m.get_campaign_status()["revision"], list(ops))


def claim(k, statement, kind="objective", **kwargs):
    return op("record_claim", k, kind, statement, source="host ruling", **kwargs)


def edge(actor, k, state="knows", **kwargs):
    return op("record_knowledge", actor, k, state, acquired_via="witnessed", **kwargs)


def restart(m):
    other = CampaignModeManager(m.dm_engine_dir)
    other.enter_mode(m.active_campaign_id, select=False)
    return other


def pc(m, name="Dido"):
    return m.create_character(**dict(BUILD, character_name=name))["character_id"]


def test_aliases_and_filters(manager):
    a, b = pc(manager), pc(manager, "Felix")
    secret = "SECRET-ORCHID"
    turn(
        manager,
        "private",
        claim(
            "hidden",
            secret,
            truth_status="true",
            sensitivity="secret",
            reveal_conditions="sealed",
            reveal_consequences="exile",
        ),
        claim("story", "A merchant from Tyre", "cover", truth_status="false"),
        edge(a, "hidden"),
        edge("clerk", "hidden", "must_not_learn", cover_claim_id="story"),
        edge("guard", "hidden", "unaware"),
        claim(
            "party", "Sail at dawn", "promise", audience="party", source_refs=["hidden"]
        ),
        claim("public", "Rain", audience="public"),
    )
    m = restart(manager)
    assert secret in str(m.view_as(a))
    brief = m.scene_brief(["clerk", "guard", "stranger"])
    assert "merchant" in str(brief["clerk"]) and "merchant" not in str(brief["guard"])
    assert "must_not_learn" in str(brief) and not brief["stranger"]["beliefs"]
    assert all(t not in str(brief) for t in (secret, "hidden", "exile"))
    for audience in (
        b,
        "party",
        "public",
        "spectator",
        "clerk",
        "guard",
        "stranger",
        "player:other",
    ):
        view = m.view_as(audience)
        assert "Rain" in str(view)
        assert ("Sail" in str(view)) == (audience in (b, "party"))
        packet = m.context_packet(
            audience, "resume", 8000, query=secret, since_revision=0
        )
        assert packet == m.context_packet(
            audience, "resume", 8000, query="no match", since_revision=0
        )
        for result in (
            view,
            packet,
            m.changes_since(0, audience),
            m.open_threads(audience),
        ):
            assert all(
                token not in str(result)
                for token in (secret, "hidden", "exile", "sealed")
            )
    assert secret not in str(
        m.context_packet("host", "cast", 10000, cast_ids=["clerk"], since_revision=0)
    )
    assert "merchant" in str(m.view_as("clerk")) and "false" not in str(
        m.view_as("clerk")
    )
    with pytest.raises(ValueError):
        m.context_packet("party", "spy", 10000, cast_ids=[a])


def test_as_of_and_knowledge(manager):
    r = turn(
        manager,
        "first",
        claim("t1", "Red", truth_status="true"),
        edge("scribe", "t1", "suspects", confidence=0.4),
    )
    earlier = manager.view_as("host")
    turn(
        manager,
        "second",
        claim("t2", "Blue", "correction", supersedes="t1", truth_status="true"),
    )
    assert manager.view_as("host", r["revision"]) == earlier
    assert "Red" not in str(manager.view_as("host"))
    assert "Red" in str(manager.what_did_actor_know("scribe"))
    turn(manager, "third", edge("scribe", "t1", "believes_false"), edge("scribe", "t2"))
    assert "Blue" not in str(manager.what_did_actor_know("scribe", r["revision"]))
    history = manager.claim_provenance("t2")
    assert [c["truth_status"] for c in history["chain"]] == ["superseded", "true"]
    assert len(history["knowledge"]) == 3
    with pytest.raises(ValueError):
        turn(manager, "fork", claim("t3", "Green", "correction", supersedes="t1"))
    assert len(manager.claim_provenance("t1")["chain"]) == 2


def test_migration_and_context(manager):
    beat = dict(
        beat_id="a",
        description="Promise by the river",
        party_fact=dict(kind="promise", source="Dido", terms=["river"]),
    )
    # Emulate a pre-feature save, including a host-only untyped beat.
    manager.active_campaign["narrative_beats"] = [
        beat,
        dict(beat_id="truth", description="HIDDEN"),
    ]
    manager.save_campaign()
    original = manager._repository().path.read_bytes()
    assert "Promise" in str(manager.open_threads("party"))
    assert "HIDDEN" not in str(manager.view_as("party"))
    assert manager._repository().path.read_bytes() == original
    turn(
        manager,
        "new",
        claim("dm", "No jokes", section="dm_style"),
        claim("word", "Triens", audience="party", section="glossary"),
        claim("scene", "At the bridge", audience="party", section="scene"),
        claim("dial", "Visible dice", audience="party", section="table_dial"),
    )
    packet = manager.context_packet("party", "host transfer", 5000)
    assert "No jokes" not in str(packet)
    assert all(
        t in str(packet) for t in ("Triens", "Visible dice", "At the bridge", "Promise")
    )
    n = packet["mandatory_chars"]
    assert manager.context_packet("party", "host transfer", n)["used_chars"] == n
    overflow = manager.context_packet("party", "host transfer", n - 1)
    assert overflow["overflow"] and overflow["packet"] is None
    turn(
        manager,
        "amend",
        op(
            "record_narrative_beat",
            dict(
                beat_id="b",
                description="Paid",
                party_fact=dict(beat["party_fact"], kind="observation", supersedes="a"),
            ),
        ),
    )
    assert not manager.open_threads("party")
    assert len(manager.claim_provenance("beat:a")["chain"]) == 2


def check(actor, key="seal", **kwargs):
    return op(
        "resolve_check",
        key,
        [actor],
        "intelligence",
        dc=13,
        skill="investigation",
        reason="Seal of the jar",
        **kwargs,
    )


@pytest.mark.parametrize(
    "visibility", ["public", "party", "owner", "host_until_reveal"]
)
def test_dice(manager, visibility):
    owner = pc(manager)
    request = check(owner, advantage=True)
    request["dice"] = dict(visibility=visibility, hidden_reason="A forged tablet")
    initial = turn(manager, "search", request)
    m = restart(manager)
    (record,) = m.roll_history(owner, "seal")
    assert len(record["faces"]) == 2 and record["result"] == max(record["faces"]) + sum(
        record["modifiers"].values()
    )
    assert record["result"] == initial["results"][0]["rolls"][0]["total"]
    assert record["consumed_by_event_id"] in str(m.changes_since(0, "host"))
    assert bool(initial["public_dice"]) == (visibility == "public")
    assert bool(m.roll_history(audience="party")) == (visibility in ("party", "public"))
    assert bool(m.roll_history(audience=owner)) == (visibility != "host_until_reveal")
    assert not m.roll_history(audience="other") or visibility == "public"
    assert m.apply_turn("search", initial["expected_revision"], [request])[
        "already_applied"
    ]
    before = m.get_campaign_snapshot()
    renamed = check(owner, "new", advantage=True)
    renamed["kwargs"]["reason"] = "Look again"
    with pytest.raises(StateConflict, match="locked"):
        turn(m, "another", renamed)
    assert before == m.get_campaign_snapshot()
    if visibility == "host_until_reveal":
        assert not m.check_history(owner, "jar")["checks"]
        turn(m, "unseal", op("reveal_roll", record["roll_id"], reason="Seal broken"))
        (visible,) = m.roll_history(audience="public")
        assert (
            visible["faces"] == record["faces"]
            and visible["result"] == record["result"]
        )
        assert "forged" not in str(visible)
        assert not m.roll_history(audience="public", revision=initial["revision"])
        with pytest.raises(ValueError):
            turn(m, "again", op("reveal_roll", record["roll_id"], reason="again"))


def test_correction_and_rollback(manager):
    actor = pc(manager)
    request = check(actor)
    request["dice"] = dict(hide_dc=True, hidden_reason="Unknown terrain")
    initial = turn(manager, "roll", request)
    assert (
        "dc" not in initial["public_dice"][0]
        and " vs " not in initial["public_dice"][0]["text"]
    )
    prior = manager.roll_history()[0]
    failed = check(
        actor,
        "replacement",
        reroll_of=prior["roll_id"],
        new_attempt_reason="Incorrect ruling",
    )
    failed["dice"] = request["dice"]
    with pytest.raises(ValueError, match="Unknown claim"):
        turn(manager, "failed", failed, edge(actor, "absent"))
    assert manager.roll_history() == [prior]
    fixed = check(
        actor,
        "replacement",
        reroll_of=prior["roll_id"],
        new_attempt_reason="Incorrect ruling",
    )
    fixed["dice"] = request["dice"]
    turn(manager, "fixed", fixed)
    a, b = manager.roll_history()
    assert a["replaced_by"] == b["roll_id"] and b["reroll_of"] == a["roll_id"]
    assert a["faces"] == prior["faces"] and manager.get_turn_receipt("roll") == initial
    with pytest.raises(ValueError):
        turn(
            manager,
            "bad",
            check(
                actor, "again", reroll_of=prior["roll_id"], new_attempt_reason="wrong"
            ),
        )
    turn(
        manager,
        "different",
        check(
            actor,
            "other",
            attempt_id="another-jar",
            new_attempt_reason="A separate jar",
        ),
    )


def test_delivery_regeneration(manager):
    actor = pc(manager)
    receipt = turn(
        manager,
        "check",
        check(actor),
        claim("secret", "TRUE NAME", sensitivity="secret"),
    )
    with pytest.raises(ValueError):
        turn(manager, "leak", op("draft_narration", "bad", "check", "TRUE NAME"))
    with pytest.raises(ValueError):
        turn(manager, "unknown", op("draft_narration", "bad", "unknown", "Invented"))

    def draft(k, body, **kw):
        return turn(manager, k, op("draft_narration", k, "check", body, **kw))[
            "results"
        ][0]

    a, b = draft("a", "First draft"), draft("b", "The wax is red.")
    assert (
        a["receipt_digest"] == b["receipt_digest"]
        and a["roll_ids"] == b["roll_ids"] == receipt["roll_ids"]
    )
    assert not manager.delivery_history("party")
    with pytest.raises(ValueError):
        turn(manager, "altered", op("deliver_narration", "b", "muse", "invalid"))
    sent = turn(
        manager, "publish", op("deliver_narration", "b", "muse", b["narration_digest"])
    )
    assert manager.context_packet("party", "catchup", 5000)["packet"]["scene_tail"] == [
        "The wax is red."
    ]
    turn(
        manager,
        "dispute",
        op("review_narration", "b", actor, "dispute", note="Was it blue?"),
    )
    correction = draft("c", "It was blue.", correction_of="b")
    turn(
        manager,
        "correct",
        op("deliver_narration", "c", "muse", correction["narration_digest"]),
        op("review_narration", "c", actor, "accept"),
    )
    assert len(manager.delivery_history("party")) == 2 and not manager.delivery_history(
        "public"
    )
    assert len(manager.delivery_history("party", [0, sent["revision"]])) == 1
    assert "Was it blue?" not in str(manager.delivery_history("party"))
    assert manager.delivery_history("host")[-1]["accepted_by"] == [actor]
    assert any(
        e["kind"] == "correction"
        for e in manager.changes_since(sent["revision"], "party")
    )
    assert (
        manager.get_turn_receipt("check") == receipt
        and len(manager.roll_history()) == 1
    )


@pytest.mark.parametrize(
    "kind",
    "exploration combat reaction roll_gate vote level_up creation clarification consent".split(),
)
def test_pending_restart(manager, kind):
    opened = turn(
        manager,
        "ask",
        op(
            "open_decision",
            "choice",
            kind,
            "Respond",
            eligible_seat_ids=["north", "south"],
        ),
    )
    base = opened["revision"]
    m = restart(manager)
    assert m.pending_decisions("player:north") and not m.pending_decisions(
        "player:other"
    )
    assert m.context_packet("host", "resume", 4096)["packet"]["pending"]
    before = m.get_campaign_snapshot()
    with pytest.raises(ValueError):
        turn(m, "blocked", op("set_world_flag", "done", True))
    with pytest.raises(ValueError):
        turn(m, "early", op("seal_decision", "choice"))
    with pytest.raises(ValueError):
        turn(m, "fake", op("respond_decision", "choice", base, "yes", seat_id="west"))
    with pytest.raises(StateConflict):
        turn(
            m,
            "stale",
            op("respond_decision", "choice", base - 1, "yes", seat_id="north"),
        )
    assert before == m.get_campaign_snapshot()
    exact = "  I whisper.\n‘No.’  "
    turn(
        m,
        "one",
        op(
            "respond_decision",
            "choice",
            base,
            exact,
            seat_id="north",
            input_mode="secret",
        ),
    )
    assert exact == restart(m).pending_decisions("host")[0]["responses"][0]["words"]
    assert "whisper" not in str(m.pending_decisions("player:south"))
    turn(
        m,
        "two",
        op("respond_decision", "choice", base, "yes", seat_id="south"),
        op("seal_decision", "choice"),
    )
    final = turn(
        m,
        "resolve",
        op("resolve_decision", "choice"),
        op("set_world_flag", "done", True),
    )
    assert final["results"][0][
        "resolution_receipt_id"
    ] == "resolve" and not m.pending_decisions("host")


def test_stale_after_world_change(manager):
    r = turn(
        manager,
        "ask",
        op(
            "open_decision",
            "a",
            "vote",
            "Sail?",
            eligible_actor_ids=["captain"],
            blocks=["travel"],
        ),
    )
    turn(manager, "change", op("set_world_flag", "storm", True))
    with pytest.raises(StateConflict):
        turn(
            manager,
            "answer",
            op("respond_decision", "a", r["revision"], "yes", actor_id="captain"),
        )
    turn(
        manager,
        "cancel",
        op("resolve_decision", "a", clarification="Storm. Ask again."),
    )


def test_bridge(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Brief", starting_region="italia"), None)[
        "campaign_id"
    ]

    def read(name, *args, **kwargs):
        return call("read", dict(method=name, args=args, kwargs=kwargs), cid)["result"]

    assert set(READS + WRITES) <= {
        r["method"] for r in read("operations")["operations"]
    }
    assert "scene_brief" in {
        r["method"] for r in read("operations", "who knows")["operations"]
    }
    ops = [
        claim("alias", "Trader", "cover"),
        claim("truth", "Prince"),
        edge("guard", "truth", "must_not_learn", cover_claim_id="alias"),
    ]
    call("turn", dict(turn_key="first", expected_revision=0, operations=ops), cid)
    before = read("snapshot")
    brief = read("scene_brief", ["guard"])
    assert "Trader" in str(brief) and "Prince" not in str(brief)
    assert "Prince" not in str(read("context_packet", "party", "resume", 2000))
    assert read("snapshot") == before


def test_host_mirror(manager, monkeypatch):
    actor = pc(manager)
    host = Host(manager, FakeRelay())
    host.enable(actor)
    host.open("road", "Which way?")
    (entry,) = manager.pending_decisions("player:owner")
    host.owner_reply("road", "  East!  ")
    host.step(
        "road", "move", entry["base_revision"], [op("set_world_flag", "east", True)]
    )
    assert not manager.pending_decisions("host")
    response = manager.get_campaign_snapshot()["continuity"]["decisions"]["relay:road"][
        "responses"
    ][0]
    assert response["words"] == "  East!  " and response["seat_id"] == "owner"
    with monkeypatch.context() as patch:

        def interrupted(status):
            raise ConnectionError

        patch.setattr(host, "recover_delivery", interrupted)
        with pytest.raises(ConnectionError):
            host.publish("road", "The road turns east.")
    assert not manager.delivery_history("party")
    host = Host(restart(manager), host.relay)
    host.recover_delivery(host.status())
    host.recover_delivery(host.status())
    assert len(host.m.delivery_history("party")) == 1
    assert (
        restart(manager).delivery_history("party")[0]["narration"]
        == "The road turns east."
    )


def test_tied_initiative_locks(manager, monkeypatch):
    from random import Random

    original = Random.randint

    def tied(self, a, b):
        if getattr(self, "name", None) == "initiative":
            return 11
        return original(self, a, b)

    monkeypatch.setattr(Random, "randint", tied)
    actors = [pc(manager), pc(manager, "Flavia")]
    result = turn(
        manager,
        "start",
        op(
            "start_regional_encounter",
            "road",
            player_ids=actors,
            creature_specs=[{"creature_id": "wolf", "rank": "lesser"}],
        ),
    )
    combatants = manager.get_mechanical_encounter("road")["state"]["combatants"]
    locks = {
        r["actor_id"]: r for r in restart(manager).roll_history(query="initiative")
    }
    assert len(locks) == len(combatants) == len(result["public_dice"]) == 3
    for actor in combatants:
        lock = locks[actor["character_id"]]
        assert lock["faces"] == [11]
        assert lock["result"] == 11 + actor["dex_modifier"]


def test_skill_and_discovery_examples(manager):
    import json
    from pathlib import Path
    from dm_engine.agent_operations import EXAMPLES, EXAMPLE_KWARGS

    path = (
        Path(__file__).resolve().parents[1]
        / ".agents/skills/pliny-dm/references/continuity.md"
    )
    ops = json.loads(path.read_text().split("```json")[1].split("```")[0])
    prompts = [
        op(name, *EXAMPLES[name], **EXAMPLE_KWARGS[name])
        for name in (
            "record_claim",
            "record_knowledge",
            "open_decision",
            "respond_decision",
        )
    ]
    turn(manager, "samples", *ops, *prompts)
    assert "prince" not in str(manager.scene_brief(["guard"]))
    assert manager.pending_decisions("actor-1")[0]["responded"]


def test_private_narration_respects_actual_knowledge(manager):
    turn(
        manager,
        "secret",
        claim("truth", "The prince is alive"),
        claim("publicity", "Only for allies", audience="party"),
        claim("alias", "The merchant", "cover"),
        edge("guard", "truth", "must_not_learn", cover_claim_id="alias"),
        edge("friend", "truth"),
    )
    for target, phrase in [
        ("public", "Only for allies"),
        ("actor:guard", "THE PRINCE IS ALIVE"),
    ]:
        with pytest.raises(ValueError, match="restricted"):
            turn(
                manager,
                "unsafe",
                op("draft_narration", "unsafe", "secret", phrase, audience=target),
            )
    turn(
        manager,
        "safe",
        op("draft_narration", "safe", "secret", "The merchant", audience="actor:guard"),
        op(
            "draft_narration",
            "private",
            "secret",
            "The prince is alive",
            audience="actor:friend",
        ),
    )
    assert len(manager.changes_since(0, "guard")) == 1
    assert "prince" not in str(manager.changes_since(0, "guard"))


def test_shell_renewal_and_roll_gate(agent):
    call, _ = agent
    cid = call(
        "create",
        dict(campaign_name="East gate", starting_region="italia", master_seed=79),
        None,
    )["campaign_id"]

    def read(name, *args, **kwargs):
        return call("read", op(name, *args, **kwargs), cid)["result"]

    def commit(k, rev, *ops):
        return call(
            "turn", dict(turn_key=k, expected_revision=rev, operations=ops), cid
        )["result"]

    for term, method in [
        ("who knows", "scene_brief"),
        ("handoff", "context_packet"),
        ("stale intent", "resolve_decision"),
        ("seal replies", "seal_decision"),
    ]:
        assert read("operations", term)["operations"][0]["method"] == method
    actor = commit("pc", 0, op("create_character", **BUILD))["results"][0][
        "character_id"
    ]
    commit(
        "ask",
        1,
        op(
            "open_decision",
            "d",
            "roll_gate",
            "Examine the seal?",
            input_mode="roll",
            eligible_actor_ids=[actor],
        ),
    )
    hint = call("context", {}, cid)["continuity"]
    assert hint["pending_count"] == 1 and hint["before_action"] == "pending_decisions"
    assert "seal" not in str(hint)
    packet = read("context_packet", actor, "renew", 2000)["packet"]
    assert packet["pending"][0]["base_revision"] == 2
    commit(
        "intent",
        2,
        op("respond_decision", "d", 2, "Roll", actor_id=actor),
        op("seal_decision", "d"),
    )
    ops = [op("resolve_decision", "d"), check(actor)]
    result = commit("roll", 3, *ops)
    assert commit("roll", 3, *ops)["already_applied"]
    locked = read("roll_history", audience="public")
    assert result["public_dice"] == locked and len(locked) == 1
    draft = commit(
        "draft", 4, op("draft_narration", "post", "roll", locked[0]["text"])
    )["results"][0]
    commit(
        "delivery",
        5,
        op("deliver_narration", "post", "synthetic", draft["narration_digest"]),
    )
    packet = read("context_packet", "party", "renew", 3000, since_revision=2)["packet"]
    assert packet["scene_tail"] == [locked[0]["text"]]
    assert not read("pending_decisions", actor)
