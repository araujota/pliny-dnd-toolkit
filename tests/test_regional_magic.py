"""Regional catalog, legal player access and durable scene casting."""

import json
from test_regional_combat import new_campaign, advance_to
from collections import Counter
from fractions import Fraction

import pytest

from test_build_policy import BUILD, ROOT, manager
from dm_engine.actor_factory import ActorFactory
from dm_engine.player_spells import options
from dm_engine.encounter_director import EncounterDirector
from dm_engine.regional_magic import cast, elapse, use

F = ActorFactory(ROOT / "data")


def test_all_regional_entries():
    tiers = Counter()
    exclusive = 0
    for region in F.world.ids("region"):
        spells = [
            r
            for r in F.world.regional_content(region, "spell", evidence_year=79)
            if "regional" in r["definition"]
        ]
        assert len(spells) == 3
        for row in spells:
            spell = row["definition"]
            assert spell["regional"]["region"] == region and row["evidence"]
            owners = [
                c
                for c, ids in F.player_spell_policy["classes"].items()
                if row["id"] in ids
            ]
            subclasses = [
                (c, sub)
                for c, subs in F.player_spell_policy["subclasses"].items()
                for sub, ids in subs.items()
                if row["id"] in ids
            ]
            exclusive += len(owners) + len(subclasses) == 1
            assert owners and (spell["level"] < 6 or len(owners) + len(subclasses) == 1)
            for owner, sub in [(c, None) for c in owners] + subclasses:
                assert row["id"] in options(F, owner, sub, 20)["eligible"]
            assert row["id"] not in options(F, "miles", None, 20)["eligible"]
        creatures = [
            r
            for r in F.world.regional_content(region, "creature", evidence_year=79)
            if r["definition"].get("evidence_status")
            == "reported motif and fictional manifestation"
        ]
        assert len(creatures) == 2
        for row in creatures:
            assert row["evidence"]
            for rank in ("lesser", "typical", "greater"):
                actor = F.creature(
                    "test", region, row["id"], "scene", rank=rank, allow_nonhostile=True
                )
                assert actor.hp_max > 0 and len(actor.actions) == 2
                if rank == "typical":
                    cr = Fraction(actor.profile["challenge_rating"])
                    tiers[sum(cr >= x for x in (2, 6, 11))] += 1
    assert exclusive == 73
    assert all(tiers[i] >= v for i, v in enumerate((16, 16, 8, 4)))


def test_cast_receipts_and_clock(manager):
    pc = manager.create_character(
        **dict(BUILD, spells=["palm_canopy", "orchard_scent"])
    )["character_id"]
    scene = dict(kind="travellers", id="caravan", distance_ft=10, visible=True)
    args = ["cast", pc, "palm_canopy", scene]
    assert manager.regional_magic(pc)["spells"]["palm_canopy"]["slots"] == 2
    for invalid in [
        dict(scene, distance_ft=31),
        dict(scene, visible=False),
        dict(scene, kind="stone"),
    ]:
        with pytest.raises(ValueError):
            manager.cast_regional_spell("bad", pc, "palm_canopy", invalid)
    with pytest.raises(ValueError):
        manager.cast_regional_spell("bad", pc, "winter_halt", scene)
    receipt = manager.cast_regional_spell(*args)
    assert receipt["slots_left"] == 1
    assert manager.cast_regional_spell(*args)["already_applied"]
    with pytest.raises(ValueError):
        manager.cast_regional_spell("cast", pc, "palm_canopy", dict(scene, id="other"))
    manager.cast_regional_spell("again", *args[1:])
    with pytest.raises(ValueError):
        manager.cast_regional_spell("empty", *args[1:])
    manager.cast_regional_spell(
        "free", pc, "orchard_scent", dict(scene, kind="trail", distance_ft=5)
    )
    assert len(manager.regional_magic(pc)["active"]) == 3
    manager.use_regional_effect("wind", "free", "end", {})
    assert manager.use_regional_effect("wind", "free", "end", {})["already_applied"]
    assert len(manager.regional_magic(pc)["active"]) == 2


REGIONAL = {
    sid: F.world.lookup("spell", sid)
    for sid in F.world.ids("spell")
    if "regional" in F.world.lookup("spell", sid)
}


def caster(sid):
    data = REGIONAL[sid]["regional"]
    owner = next(c for c, ids in F.player_spell_policy["classes"].items() if sid in ids)
    campaign = new_campaign(data["region"], level=20)
    hero = campaign["characters"]["roster"][0]
    hero.update(character_class=owner, spells=[sid], hp_current=50, hp_max=100)
    d = EncounterDirector(campaign, ROOT / "data")
    scene = dict(
        amount=5,
        matching_fragments=True,
        public_vow="I will return.",
        willing_partners=["u", "v"],
        voluntary_statements=["Yes", "No"],
        kind=data["target"],
        id="hero",
        distance_ft=0,
        visible=True,
        material=data["material"],
        public_observation="A single mark.",
        sealed_by="hero",
        original_seal="wax",
        current_seal="clay",
        willing=True,
        reviewed_threshold=True,
        question="What did you hear?",
        public_memory="One bell.",
        component_id="sample",
        supports=["a", "b", "c"],
        width=50,
        connected=True,
        willing_fish=["trout"],
        message="Return home",
        willing_token_holders=["a", "b", "c"],
        willing_swimmers=["us"],
        banks=["left"],
        collapsing=True,
        span=10,
        lane="north",
        strike="hit",
        weapon="spear",
    )
    if sid == "rust_of_the_same_spear":
        d.gs["weapon_wounds"] = {
            "hit": dict(target="hero", weapon="spear", remaining=9, rounds=14400)
        }
    if sid in (
        "indignant_earth",
        "bolt_from_below",
        "pepper_veil",
        "numbing_contact",
        "appeal_of_the_fugitive",
    ):
        d.region = "italia"
        d.gs["current_region"] = "italia"
        e = d.start(
            "fight", creature_specs=[dict(creature_id="wolf")], allow_nonhostile=True
        )
        advance_to(d, "fight", "hero")
        scene.update(direction=1, id=e["enemy_ids"][0], exposed=e["enemy_ids"])
    return d, scene


@pytest.mark.parametrize("sid", REGIONAL)
def test_each_cast_and_replay(sid):
    d, scene = caster(sid)
    key = "fight" if d.encounters else None
    args = ("one", "hero", sid, scene, key)
    before = d.actor("hero").spell_slots
    r = cast(d, *args)
    restored = EncounterDirector(json.loads(json.dumps(d.campaign)), ROOT / "data")
    assert cast(restored, *args)["already_applied"]
    level = REGIONAL[sid]["level"]
    if level:
        assert restored.actor("hero").spell_slots[level][0] == before[level][0] - 1
    if sid == "witness_of_clay":
        assert r["changed"] and "original_seal" not in r
    if sid == "rust_of_the_same_spear":
        assert (
            restored.actor("hero").hp_current == 50 + r["healed"] and r["healed"] <= 9
        )
    if r["rounds"]:
        elapse(restored.gs, r["rounds"])
        assert not restored.gs["regional_effects"]


def test_signature_triggers():
    d, s = caster("hall_of_three_invocations")
    cast(d, "hall", "hero", "hall_of_three_invocations", s)
    use(d, "hit", "hall", "damage_tablet", dict(support="b", amount=15))
    assert not use(d, "fear", "hall", "fear", {})["blocked"]
    assert use(d, "shift", "hall", "forced_teleport", {})["blocked"]
    assert use(d, "1", "hall", "absorb", dict(amount=20))["absorbed"] == 20
    assert use(d, "2", "hall", "absorb", dict(amount=20))["absorbed"] == 10
    d, s = caster("chain_of_the_western_queen")
    cast(d, "relay", "hero", "chain_of_the_western_queen", s)
    links = [dict(to=i, intact=i != "c", accept=True, feet=50) for i in "abc"]
    r = use(d, "send", "relay", "forward", {"from": "a", "links": links})
    assert [e["delivered"] for e in r["edges"]] == [False, True, False]
    with pytest.raises(ValueError):
        use(d, "loop", "relay", "forward", {"from": "a", "links": links})


def test_every_counter_consumes_action_and_prevents_signature_after_reload():
    count = 0
    for cid in F.world.ids("creature"):
        creature = F.world.lookup("creature", cid)
        if not creature.get("field_clue"):
            continue
        campaign = new_campaign(creature["region_ids"][0], level=20)
        d = EncounterDirector(campaign, ROOT / "data")
        encounter = d.start(
            "test", creature_specs=[dict(creature_id=cid)], allow_nonhostile=True
        )
        uid = encounter["enemy_ids"][0]
        advance_to(d, "test", "hero")
        reason = creature["noncombat_approach"]
        args = ("test", "response", "hero", "counter_marvel")
        with pytest.raises(ValueError):
            d.tactic(*args, target_id=uid, reason=reason)
        r = d.tactic(*args, target_id=uid, reason=reason, accessible=True)
        restored = EncounterDirector(json.loads(json.dumps(campaign)), ROOT / "data")
        assert restored.tactic(*args, target_id=uid, reason=reason, accessible=True)[
            "already_applied"
        ]
        advance_to(restored, "test", uid)
        with pytest.raises(ValueError, match="exhausted|limit|spent|uses|used"):
            restored.action("test", "try", uid, "hero", r["prevented"], distance_ft=5)
        assert restored.actor(uid).hp_current == restored.actor(uid).hp_max
        restored.finish("test")
        assert not restored.claims
        count += 1
    assert count == 64


def test_all_class_and_subclass_levels_match_policy():
    policy = F.player_spell_policy
    for owner, ids in policy["classes"].items():
        for sub in [None, *F.world.lookup("subclass", owner)]:
            allowed = set(ids) | set(policy["subclasses"][owner].get(sub, []))
            for level in range(1, 21):
                if sub and level < F.subclass_unlock(owner, sub):
                    continue
                cfg = F.build_config(owner, sub)
                slots = F.slot_table(level, cfg["casting"])
                actual = (
                    set(options(F, owner, sub, level)["eligible"]) & REGIONAL.keys()
                )
                assert actual == {
                    sid
                    for sid in REGIONAL.keys() & allowed
                    if REGIONAL[sid]["level"] in (0, *slots)
                }


def test_ritual_interrupt_and_concentration():
    d, s = caster("consultation_at_avernus")
    before = d.actor("hero").spell_slots
    interrupted = cast(
        d, "lost", "hero", "consultation_at_avernus", dict(s, interrupted=True)
    )
    assert interrupted["interrupted"] and before == d.actor("hero").spell_slots
    assert "memory" not in interrupted
    d.gs["ritual_minutes"] = 50
    d.gs["deadlines"] = {
        "bell": dict(
            start=0,
            stage=0,
            status="active",
            thresholds=[dict(after_hours=1, flag="ring")],
        )
    }
    result = cast(d, "completed", "hero", "consultation_at_avernus", s)
    assert result["deadlines"][0]["flag"] == "ring" and d.gs["ritual_minutes"] == 0
    d, s = caster("divided_current")
    cast(d, "one", "hero", "divided_current", s)
    cast(d, "two", "hero", "divided_current", s)
    assert set(d.gs["regional_effects"]) == {"two"}
    assert use(d, "drift", "two", "drift", dict(swimmer="us"))["feet"] == 10
    with pytest.raises(ValueError):
        use(d, "again", "two", "drift", dict(swimmer="us"))
    elapse(d.gs, 1)
    assert use(d, "next", "two", "drift", dict(swimmer="us", blocked=True))["feet"] == 0
    elapse(d.gs, 1, ["hero"])
    assert not d.gs["regional_effects"]
    from dm_engine.ongoing import check

    cast(d, "three", "hero", "divided_current", s)
    result = check(d, {"key": "field"}, d.actor("hero"), 300, "large")
    assert result["expired"] == ["three"] and not d.gs["regional_effects"]


def test_warning_and_damage():
    d, s = caster("indignant_earth")
    cast(d, "ground", "hero", "indignant_earth", s, "fight")
    with pytest.raises(ValueError, match="warning"):
        use(d, "early", "ground", "rupture", s)
    elapse(d.gs, 1)
    result = use(d, "late", "ground", "rupture", s)
    assert result["saves"][s["id"]]["damage"] > 0


def test_bridge_rolls_back_cast_and_replays_turn(manager):
    import subprocess
    import sys

    pc = manager.create_character(**dict(BUILD, spells=["palm_canopy"]))["character_id"]

    def bridge(mode, request):
        p = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/pliny_agent.py"),
                mode,
                "--root",
                str(manager.dm_engine_dir),
                "--campaign",
                manager.active_campaign_id,
            ],
            input=json.dumps(request),
            capture_output=True,
            text=True,
            timeout=20,
        )
        return json.loads(p.stdout)

    query = dict(method="regional_magic", args=[pc])
    op = dict(
        method="cast_regional_spell",
        args=[
            "shade",
            pc,
            "palm_canopy",
            dict(kind="travellers", id="party", distance_ft=5, visible=True),
        ],
    )
    turn = dict(
        turn_key="noon",
        expected_revision=manager.get_campaign_snapshot()["revision"],
        operations=[op],
    )
    bad = dict(
        method="use_regional_effect",
        args=["late", "shade", "counter", {"cause": "wrong"}],
    )
    assert not bridge("turn", dict(turn, operations=[op, bad]))["ok"]
    assert bridge("read", query)["result"]["active"] == {}
    assert bridge("turn", turn)["ok"]
    assert bridge("turn", turn)["ok"]
    assert bridge("read", query)["result"]["spells"]["palm_canopy"]["slots"] == 1
    manager.rest_party("rest", kind="short")
    assert not bridge("read", query)["result"]["active"]


def test_fish_vortex_beam_and_wound_guards():
    d, s = caster("lake_of_answering_fins")
    cast(d, "lake", "hero", "lake_of_answering_fins", s)
    link = dict(
        fish="trout",
        feet=10,
        connected=True,
        willing=True,
        public_observation="Clouded water",
    )
    with pytest.raises(ValueError):
        use(d, "bad", "lake", "perceive", dict(link, connected=False))
    assert use(d, "look", "lake", "perceive", link)["observation"] == "Clouded water"
    elapse(d.gs, 1)
    assert "borrowed_senses" not in d.gs["regional_effects"]["lake"]
    d, s = caster("throat_of_the_strait")
    cast(d, "strait", "hero", "throat_of_the_strait", s)
    for i, flag in enumerate(["lane", "secured", "ground", "loose"]):
        pulse = dict(subject=flag, radius=10, save_total=1)
        pulse[flag] = True
        r = use(d, str(i), "strait", "pulse", pulse)
        assert bool(r["pull_ft"]) == bool(r["bludgeoning"]) == (flag == "loose")
    d, s = caster("counterpress")
    cast(d, "beam", "hero", "counterpress", s)
    elapse(d.gs, 1)
    use(d, "hold", "beam", "maintain", {})
    elapse(d.gs, 1)
    assert "beam" in d.gs["regional_effects"]
    elapse(d.gs, 1)
    assert not d.gs["regional_effects"]
    d, s = caster("counterpress")
    d.gs["current_region"] = d.region = "italia"
    d.start("fight", creature_specs=[{"creature_id": "wolf"}], allow_nonhostile=True)
    cast(d, "beam", "hero", "counterpress", s, "fight")
    with pytest.raises(ValueError, match="Reaction spent"):
        cast(d, "beam2", "hero", "counterpress", s, "fight")
    d, s = caster("rust_of_the_same_spear")
    with pytest.raises(ValueError, match="wound"):
        cast(d, "rust", "hero", "rust_of_the_same_spear", dict(s, weapon="copy"))
