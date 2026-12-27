# ruff: noqa: F811
"""Synthetic DM presentation and portable procedure contracts."""

import re

import pytest

from scripts.benchmark_procedures import ROOT, coverage, measure
from scripts.pliny_multiplayer import dispatch
from dm_engine.dm_reply import compose, panel
from dm_engine.procedures import ROWS, STATE, fetch, package_root, procedures
from test_agent_skill_contract import agent as agent
from test_build_policy import manager as manager
from test_formal_continuity import pc, turn, op
from test_multiplayer_guard import Host, FakeRelay


def test_index():
    coverage()
    package = package_root(ROOT)
    index = (package.parent / "SKILL.md").read_text()
    assert 400 <= len(index.split()) <= 600
    assert {p.stem for p in package.glob("*.md")} == {r["file"] for r in ROWS.values()}
    for file in [package.parent / "SKILL.md", *package.glob("*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            if not link.startswith("https://"):
                assert (file.parent / link.split("#")[0]).is_file(), (file, link)
    for key, row in ROWS.items():
        for mode in row["modes"]:
            result = procedures(section=key, mode=mode, budget=48000)
            assert not result["overflow"] and key in result["required"]
            assert fetch(key) in result["sections"]
            assert set(row["requires"]) <= set(result["required"])


@pytest.mark.parametrize("dataset", ["requests", "indirect", "frozen", "validation"])
def test_retrieval(dataset):
    result = measure(ROOT / f"tests/fixtures/procedure_{dataset}.txt")
    n = result["total"]
    assert result["mandatory"] == n
    assert result["first"] >= 0.9 * n and result["five"] >= 0.98 * n, result
    assert result["unnecessary_full"] < 0.05 * n


@pytest.mark.parametrize("mode", ["solo", "host", "guest"])
@pytest.mark.parametrize("surface", ["chat", "muse", "telegram"])
def test_mandatory(mode, surface):
    params = dict(
        query="attack then cast", mode=mode, surface=surface, state=list(STATE)
    )
    r = procedures(**params, budget=48000)
    required = {"voice", "footer"}
    if mode != "solo":
        required.add(mode)
    if surface == "muse":
        required.add("muse")
    if mode != "guest":
        required.update(STATE.values())
        required.add("privacy")
    assert set(r["required"]) == required
    budget = r["mandatory_chars"]
    short = procedures(**params, budget=budget - 1)
    assert short["overflow"] and short["sections"] == []
    exact = procedures(**params, budget=budget)
    assert (
        exact["used_chars"]
        == budget
        == sum(len(row["body"]) for row in exact["sections"])
    )
    assert {row["id"] for row in exact["sections"]} == required
    assert all(mode in row["modes"] for row in r["sections"])


def test_shell(agent):
    call, _ = agent
    for args in [
        dict(section="../host"),
        dict(section="host", mode="guest"),
        dict(query="roll", budget=True),
        dict(section="journal", mode="host"),
    ]:
        call("procedures", args, success=False)
    packet = call("procedures", dict(query="start solo game", budget=6000))["result"]
    assert packet["ranked"][0] == "session"
    draft = call(
        "reply",
        dict(body="What name do you give?", audience="draft", draft="Home · Tyre"),
    )["result"]
    assert draft.endswith("Character Status · Draft\nHome · Tyre")
    cid = call("create", dict(campaign_name="Post", starting_region="italia"), None)[
        "campaign_id"
    ]
    ctx = call(
        "context",
        dict(
            query="alias",
            guide=dict(cast_ids=["guard"], surface="muse", procedure_budget=8000),
        ),
        cid,
    )
    assert {"voice", "footer", "belief", "privacy", "muse"} <= set(
        ctx["guide"]["procedures"]["required"]
    )
    assert ctx["revision"] == 0
    call(
        "reply",
        dict(body="Hello", audience="owner", character_ids=["ghost"], revision=0),
        cid,
        success=False,
    )


@pytest.mark.parametrize("fmt", ["html", "text"])
def test_final_cards(manager, fmt):
    a, b = pc(manager, "Meryt"), pc(manager, "Hori")
    before = manager.get_campaign_snapshot()

    def send(audience, pcs):
        return compose(
            manager,
            "Here & now?",
            character_ids=pcs,
            audience=audience,
            revision=before["revision"],
            format=fmt,
        )

    party = send("party", [a, b])
    private = send("owner", [a])
    assert "Pugio" in private and "Pugio" not in party
    assert "Meryt" in private and "Hori" not in private
    assert party.count("Character Status") == 2
    assert "HP " in party and "AC " in party
    if fmt == "html":
        assert (
            private.endswith("</section>")
            and "Here &amp; now?" in party
            and "<details>" not in party
        )
    for audience in ("private", "waiting", "draft"):
        assert compose(None, "Wait.", audience=audience, format=fmt).endswith(
            panel(audience, fmt)
        )
    with pytest.raises(ValueError):
        send("owner", [a, b])
    assert manager.get_campaign_snapshot() == before
    turn(manager, "injury", op("update_character_hp", a, 3, reason="test"))
    with pytest.raises(ValueError):
        send("owner", [a])


@pytest.mark.parametrize(
    "bad",
    [
        "revision 44",
        "resolve_combat_action",
        "campaigns/secret",
        "Character Status",
        "<script>",
        "StateConflict",
        '{"xp":5}',
        "tool call",
        "saving state",
    ],
)
def test_technical_leaks(bad):
    with pytest.raises(ValueError):
        compose(None, bad, audience="waiting")


def test_telegram_boundary(manager):
    actor = pc(manager)
    host = Host(manager, FakeRelay())
    host.enable(actor)
    window = dict(window_id="river", prompt="Which bank?")
    dispatch(host, "open", window)
    assert host.status()["window"]["prompt"].endswith(panel("private", "text"))
    dispatch(host, "open", window)
    host.owner_reply("river", "West")
    host.step(
        "river",
        "go",
        host.status()["window"]["baseRevision"],
        [op("set_world_flag", "west", True)],
    )
    revision = host.snapshot()["revision"]

    def post(scope):
        return compose(
            manager,
            "You turn west.",
            audience=scope,
            revision=revision,
            character_ids=[actor],
        )

    with pytest.raises(ValueError):
        dispatch(host, "publish", dict(window_id="river", outcome=post("owner")))
    shared = post("party")
    with pytest.raises(ValueError):
        dispatch(host, "publish", dict(window_id="river", outcome=shared + "\nMore?"))
    for _ in range(2):
        dispatch(host, "publish", dict(window_id="river", outcome=shared))
    assert [row["narration"] for row in manager.delivery_history("party")] == [shared]


def test_integrated_ranking(manager):
    from scripts.benchmark_procedures import cross_catalog
    from scripts.pliny_agent import read_handlers

    search = read_handlers(manager)["search_tools"]
    sets = [
        measure(path, search)
        for path in (ROOT / "tests/fixtures").glob("procedure_*.txt")
    ]
    n = sum(s["total"] for s in sets)
    assert n >= 96 and sum(s["mandatory"] for s in sets) == n
    assert sum(s["unnecessary_full"] for s in sets) < 0.05 * n
    assert sum(s["first"] for s in sets) >= 0.90 * n
    assert sum(s["five"] for s in sets) >= 0.98 * n
    result = cross_catalog(search)
    assert (
        result["total"] >= 240
        and result["first"] >= 0.90 * result["total"]
        and result["five"] >= 0.98 * result["total"]
    )


def test_reply_screens_literal_secrets(manager):
    from test_formal_continuity import claim, edge

    hero = pc(manager)
    result = turn(
        manager,
        "secret",
        claim("x", "The queen lives", sensitivity="secret"),
        edge(hero, "x"),
    )
    for audience in ("party", "owner"):
        if audience == "owner":
            assert "queen" in compose(
                manager,
                "The queen lives.",
                audience=audience,
                character_ids=[hero],
                revision=result["revision"],
            )
        else:
            with pytest.raises(ValueError, match="restricted"):
                compose(
                    manager,
                    "The queen lives.",
                    audience=audience,
                    character_ids=[hero],
                    revision=result["revision"],
                )
    with pytest.raises(ValueError, match="restricted"):
        compose(manager, "THE QUEEN LIVES", audience="private")


def test_directory_forward_pass(agent):
    call, _ = agent
    directory = call("procedures", dict(directory=True))["result"]
    assert set(directory) == set(ROWS)
    assert all(
        fetch(uid)["title"] in title and "\n" not in title
        for uid, title in directory.items()
    )
    guest = call("procedures", dict(directory=True, mode="guest"))["result"]
    assert "guest" in guest and "host" not in guest and "commit" not in guest
    cid = call("create", dict(campaign_name="Hori", starting_region="aegyptus"), None)[
        "campaign_id"
    ]
    guide = dict(
        section="belief",
        intent="What does Hori know?",
        cast_ids=["hori"],
        procedure_budget=6000,
    )
    ctx = call("context", dict(query="Hori", guide=guide), cid)
    section = ctx["guide"]["procedures"]
    assert not section["overflow"] and section["ranked"] == ["belief"]
    assert {s["id"] for s in section["sections"]} == {
        "voice",
        "footer",
        "privacy",
        "belief",
    }
    fail = call(
        "context", dict(query="Hori", guide=dict(guide, procedure_budget=100)), cid
    )
    assert fail["guide"]["procedures"]["overflow"]
    call(
        "context",
        dict(query="Hori", guide=dict(guide, section="host")),
        cid,
        success=False,
    )


def test_trial_transcripts():
    from dm_engine.dm_reply import check_prose

    trial = (ROOT / "specs/013-dm-procedures/table-trials.md").read_text()
    samples = re.findall(r"```text\n(.*?)\n```", trial, re.S)
    assert len(samples) == 11
    for sample in samples:
        assert sample.count("Character Status") == 1
        prose, card = sample.split("Character Status")
        check_prose(prose)
        assert "?" not in card and not re.search("prince|queen", sample, re.I)
    assert "14 + 3 = 17" in samples[2] and "Damage · 4" in samples[2]
    assert "11 + 4 = 15" in samples[7] and "Damage · 5" in samples[7]
    for i in (1, 6, 9):
        assert "Private sheet" in samples[i] and "HP" not in samples[i]
    for i in (2, 7):
        assert (
            samples[i].split("Character Status")[1]
            == samples[i + 1].split("Character Status")[1]
        )
