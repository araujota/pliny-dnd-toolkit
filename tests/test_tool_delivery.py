"""Discovery, shell play, read isolation and paired benchmark gates."""

# ruff: noqa: F811
import json
import pytest
from scripts.benchmark_tool_delivery import evaluate, requests
from scripts.pliny_agent import read_handlers
from dm_engine.tool_delivery import ROUTES, cues
from dm_engine.tool_vocabulary import VOCAB
from test_agent_skill_contract import agent  # noqa: F401
from test_build_policy import manager, BUILD  # noqa: F401
from test_formal_continuity import claim, edge, turn, op


def test_complete_registry_and_deferred_reflection(manager, monkeypatch):
    h = read_handlers(manager)
    rows = h["operations"]()["operations"]
    assert set(VOCAB) == {r["method"] for r in rows}
    assert set(VOCAB) - {n for n, q in requests()} == {
        "turn_guide",
        "describe_tool",
        "search_tools",
    }
    assert all(set(names.split()) <= VOCAB.keys() for _, _, names in ROUTES)
    for row in rows:
        name = row["method"]
        assert h["describe_tool"](name) == row
        assert h["search_tools"](name)["tools"][0]["method"] == name
    with pytest.raises(ValueError):
        h["describe_tool"]("_write_operation")

    def fail(*a):
        pytest.fail("compact lookup inspected a schema")

    monkeypatch.setattr("dm_engine.agent_operations.signature", fail)
    assert h["search_tools"]("attack")["tools"][0]["method"] == "resolve_combat_action"


@pytest.mark.parametrize(
    "dataset",
    [
        "tool_requests.txt",
        "tool_conversation.txt",
        "tool_transfer.txt",
        "tool_blind.txt",
    ],
)
def test_benchmark(manager, dataset):
    before = manager.get_campaign_snapshot()
    metrics, misses = evaluate(read_handlers(manager)["search_tools"], dataset)
    assert (
        metrics["five"] >= 0.9 * metrics["n"] and metrics["first"] >= 0.8 * metrics["n"]
    ), misses
    assert metrics["max_chars"] < 1500
    assert manager.get_campaign_snapshot() == before


def test_lookup(manager):
    h = read_handlers(manager)
    search = h["search_tools"]
    assert (
        h["operations"]("attack")["operations"][0]["method"] == "resolve_combat_action"
    )
    q = "Who knows the prince is disguised?"
    assert search(q)["tools"][0]["method"] == "scene_brief"
    assert len(h["operations"](q)["operations"]) < 15
    assert not search("the and it")["tools"]
    assert not search("tack")["tools"]
    assert not search("zzz")["tools"]
    assert search("ATTACK!")["tools"] == search("attack")["tools"]
    for mode in ("read", "turn"):
        q = "spell encounter character check decision"
        page = search(q, mode=mode)
        assert page["next_offset"] == 5
        more = search(q, mode=mode, offset=5)
        assert page["tools"] + more["tools"] == search(q, mode=mode, limit=10)["tools"]
        assert all(r["mode"] == mode for r in page["tools"] + more["tools"])
    for kw in (
        dict(limit=0),
        dict(limit=True),
        dict(limit=11),
        dict(offset=-1),
        dict(mode="host"),
    ):
        with pytest.raises(ValueError):
            search("attack", **kw)
    for invalid in ["", "a" * 1025, []]:
        with pytest.raises(ValueError):
            search(invalid)


def test_scope_and_context(manager):
    turn(
        manager,
        "intro",
        claim("truth", "Secret gold crown", sensitivity="secret"),
        claim("alias", "An oil trader", "cover"),
        edge("guard", "truth", "must_not_learn", cover_claim_id="alias"),
        claim("r", "Aegyptus tolls", audience="party"),
        claim("h", "Tyre owes a debt"),
        claim("n", "Hori is at the port"),
        op("record_npc", "scribe", dict(name="Hori")),
        op("add_plot_hook", dict(hook_id="hook", title="Tyre")),
        op(
            "record_narrative_beat",
            dict(
                beat_id="ink",
                description="A broken tablet",
                party_fact=dict(kind="observation", source="Dido", terms=["seal"]),
            ),
        ),
        op(
            "open_decision",
            "wait",
            "reaction",
            "Private question?",
            eligible_actor_ids=["a"],
        ),
    )
    before = manager.get_campaign_snapshot()
    guide = read_handlers(manager)["turn_guide"]
    party = guide("seal")
    assert "A broken tablet" in str(party) and "Aegyptus tolls" in str(party)
    host = guide("seal", audience="host", cast_ids=["scribe"])
    assert "Hori is at" in str(host) and "Tyre owes" in str(host)
    assert "pending_decisions" in party["check_first"]
    for audience in ["guard", "party", "spectator", "actor:b", "player:other"]:
        result = guide("crown", audience=audience)
        assert all(
            k not in str(result)
            for k in ["Secret gold", "Hori is", "Tyre owes", "Private question"]
        )
        assert ("oil trader" in str(result)) == (audience == "guard")
    assert manager.get_campaign_snapshot() == before


def test_bounded_and_conditional(manager):
    turn(
        manager,
        "pins",
        *[
            claim(str(i), "Quay " + str(i) + "!" * 200, audience="party", pin=True)
            for i in range(8)
        ],
    )
    result = read_handlers(manager)["turn_guide"](
        "Sneak behind a guard, knock him unconscious, steal keys and enter the warehouse using a disguise"
    )
    assert len(result["facts"]) == 4 and result["omitted"] == 4
    assert sum(len(x["statement"]) for x in result["facts"]) <= 900
    methods = [r["consider"] for r in result["guidance"]]
    assert [r[0] for r in methods] == [
        "scene_brief",
        "encounter",
        "inspect_custody",
        "scene_brief",
    ]
    assert "resolve_check" in methods[0] and "resolve_combat_action" in methods[1]
    assert cues(
        dict(
            game_state=dict(
                active_dungeon="t", journey=dict(encounter=dict(state="pending"))
            ),
            characters=dict(roster=[dict(xp_tracker=dict(pending_level_up=True))]),
        )
    ) == ["resolve_travel_encounter", "dungeon_room", "advancement"]


def test_shell_combat(agent):
    call, _ = agent
    cid = call(
        "create",
        dict(campaign_name="Bridge", starting_region="italia", master_seed=79),
        None,
    )["campaign_id"]

    def read(name, *args, **kw):
        return call("read", op(name, *args, **kw), cid)["result"]

    def commit(key, rev, *ops):
        return call(
            "turn", dict(turn_key=key, expected_revision=rev, operations=ops), cid
        )["result"]

    actor = commit("pc", 0, op("create_character", **BUILD))["results"][0][
        "character_id"
    ]
    start = read("search_tools", "start combat")["tools"][0]["method"]
    commit(
        "wolf",
        1,
        op(
            start,
            "road",
            player_ids=[actor],
            creature_specs=[dict(creature_id="wolf", rank="lesser")],
        ),
    )
    before = read("snapshot")
    ctx = call("context", dict(query="wolf", guide=dict(intent="attack")), cid)
    assert ctx["revision"] == ctx["guide"]["revision"] == 2
    assert "encounter" in ctx["tools"]["check_first"]
    method = ctx["guide"]["discovery"]["tools"][0]["method"]
    assert (
        method == "resolve_combat_action"
        and read("describe_tool", method)["mode"] == "turn"
    )
    assert read("turn_guide", "attack") == ctx["guide"]
    assert read("snapshot") == before
    assert len(json.dumps(ctx["guide"])) < 2000
    encounter = read(ctx["tools"]["check_first"][0], "road")
    state = encounter["state"]
    current = state["combatants"][state["current_turn_index"]]["character_id"]
    target = actor if current != actor else encounter["enemy_ids"][0]
    action = (
        "pugio"
        if current == actor
        else next(iter(encounter["actors"][current]["actions"]))
    )
    hit = op(method, "road", "first", current, target, action, distance_ft=5)
    read("validate_operations", [hit], expected_revision=2)
    receipt = commit("attack", 2, hit)
    assert receipt["revision"] == 3 and receipt["public_dice"]
    retry = commit("attack", 2, hit)
    assert retry["already_applied"] and retry["roll_ids"] == receipt["roll_ids"]


def test_guidance_synonyms_and_boundaries(manager):
    h = read_handlers(manager)
    for phrase, expected in (
        ("Swing an axe", "resolve_combat_action"),
        ("Bluff the sentry", "resolve_check"),
    ):
        guide = h["turn_guide"](phrase)
        assert any(expected in step["consider"] for step in guide["guidance"])
    for bad in ("__dict__", "_refresh", "save_campaign", "exit_mode"):
        with pytest.raises(ValueError):
            h["describe_tool"](bad)
    with pytest.raises(ValueError):
        h["turn_guide"]("go", cast_ids=[str(x) for x in range(13)])
    assert not h["search_tools"]("  ??? ")["tools"]
