"""Synthetic field recovery, typed attacks, real receipts and adversarial policy checks."""

import json
import pytest
from dm_engine import rewards as g
from dm_engine.world_danger import individual_tier
from dm_engine.loot import LootGenerator
from dm_engine.loot_integration import add_loot_to_character
from dm_engine.rng import RNGService
from dm_engine.workshops import register_import, check_hands
from scripts.audit_rewards import audit
from test_regional_combat import (
    WORLD as W,
    FACTORY as F,
    DATA,
    new_campaign,
    advance_to,
    EncounterDirector,
)
from test_living_bestiary import CREATURES
from test_combat_magic import replay
from test_build_policy import manager, BUILD  # noqa: F401
from test_workshops import make
from test_agent_skill_contract import agent  # noqa: F401


def samples():
    seen = {}
    for i in range(2000):
        item = g.create(W, "italia", "rare", "cache", f"{i:024x}", "test")
        r = g.rule(W, item["item_id"])
        for k in (r["form"], r["sigil"], r["trait"]):
            seen.setdefault(k, item)
        if set(g.ARMS) | set(g.SLOTS) | set(g.TRAITS) | set(g.SIGILS) <= seen.keys():
            break
    return seen


SAMPLES = samples()


def test_gate_and_negative_control(monkeypatch):
    assert audit()["errors"] == []
    monkeypatch.setattr(g, "SIGILS", {"ash": ("fire", "burn", "dexterity")})
    errors = audit()["errors"]
    assert "impact diversity" in errors and "damage gaps" in errors


def test_all_policies():
    gen = LootGenerator(RNGService(54))
    for cid, c in CREATURES.items():
        reg = c["region_ids"][0]
        reg = "italia" if reg == "all" else reg
        for rank in ("lesser", "typical", "greater"):
            actor = F.creature("test", reg, cid, cid, rank=rank, allow_nonhostile=True)
            assert not gen.roll_creature_loot(
                actor, "x", accessible_remains=False
            ).magic_items
            loot = gen.roll_creature_loot(actor, "t", accessible_remains=True)
            policy = actor.profile["loot"]["policy"]
            high = individual_tier(cid, actor.profile["xp"]) >= 6
            if high:
                (item,) = loot.magic_items
                g.validate(W, item)
                rule = g.rule(W, item["item_id"])
                assert rule["unique"] and rule["sigil"] == cid
                gs = {}
                g.claim_once(gs, loot)
                assert loot.magic_items == [item]
                other = gen.roll_creature_loot(
                    actor, "another", accessible_remains=True
                )
                g.claim_once(gs, other)
                assert not other.magic_items
            elif policy != "carried":
                assert not loot.magic_items and not loot.coins
                assert {x["item_id"] for x in loot.items} <= {
                    x["item_id"] for x in actor.profile["loot"]["exclusive_drops"]
                }
    for cid, forms in g.CARRIED.items():
        c = CREATURES[cid]
        actor = F.creature("test", c["region_ids"][0], cid, cid, allow_nonhostile=True)
        got = {
            x["form"]
            for i in range(160)
            for x in gen.roll_creature_loot(
                actor, str(i), accessible_remains=True
            ).magic_items
            if g.generated(x["item_id"])
        }
        assert got and got <= set(forms)


def fight(item, seed=79):
    item = dict(item, attuned=True)
    camp = new_campaign(level=20, seed=seed)
    uid = item["item_id"]
    camp["characters"]["roster"][0].update(
        equipment=[uid],
        inventory=[
            item,
            dict(item_id="sling_stone_unit", quantity=4),
            dict(item_id="arrow_bundle_unit", quantity=4),
        ],
    )
    d = EncounterDirector(camp, DATA)
    foe = d.start(
        "battle", creature_specs=[dict(creature_id="wolf")], allow_nonhostile=True
    )["enemy_ids"][0]
    target = d.actor(foe)
    target.hp_max = target.hp_current = 500
    target.ac = 1
    d._save_actor(target)
    advance_to(d, "battle", "hero")
    return d, foe, uid


@pytest.mark.parametrize(
    "key", sorted(set(g.SLOTS) | set(g.ARMS) | set(g.SIGILS) | set(g.TRAITS))
)
def test_equipment_in_combat(key):
    item = SAMPLES[key]
    d, foe, uid = fight(item)
    assert uid in d.actor("hero").actions
    if key in g.ARMS:
        hit = replay(
            d, ("battle", "hit", "hero", foe, "strike_" + uid), dict(distance_ft=5)
        )
        assert hit["raw"] and hit["rolls"]["edge"]["applied"]
        next_hit = replay(
            d, ("battle", "again", "hero", foe, "strike_" + uid), dict(distance_ft=5)
        )
        assert "edge" not in next_hit["rolls"]
        assert uid in d.actor("hero").equipment
        d, foe, uid = fight(dict(item, charges=0))
        assert (
            uid not in d.actor("hero").actions
            and "strike_" + uid in d.actor("hero").actions
        )
        return
    for seed in range(12):
        d, foe, uid = fight(dict(item, charges=1), seed)
        result = replay(d, ("battle", "invoke", "hero", foe, uid), dict(distance_ft=5))
        assert (
            uid not in d.actor("hero").actions
            and result["rolls"]["relic"]["remaining"] == 0
        )
        if result["rolls"].get("impact"):
            assert result["rolls"]["impact"] == g.rule(W, uid)["power"]["prize_impact"]
            return
    pytest.fail("no failed save")


def test_identity_and_slots():
    for left, right in (("mask", "helm"), ("amulet", "charm"), ("bow", "orb")):
        with pytest.raises(ValueError):
            check_hands(W, [SAMPLES[left]["item_id"], SAMPLES[right]["item_id"]])
    original = SAMPLES["hammer"]
    with pytest.raises(ValueError):
        register_import({}, W, {"inventory": [dict(original, charges=99)]})
    other = next(
        x
        for i in range(2000, 4000)
        if (x := g.create(W, "italia", "rare", "cache", f"{i:024x}", "test"))["form"]
        == "hammer"
    )
    assert other["instance_id"] != original["instance_id"]
    d, foe, uid = fight(original)
    d._pc("hero")["inventory"].append(other)
    replay(d, ("battle", "spend", "hero", foe, uid), dict(distance_ft=5))
    assert d.actor("hero").inventory[-1] == other


def test_actual_cache_to_sale(manager):  # noqa: F811
    pc = make(manager)
    for n in range(40):
        key = f"chest{n}"
        r = manager.claim_container_loot(key, "hoard_dragon_lair")
        items = [
            x
            for x in r["loot"]["magic_items"]
            if g.generated(x["item_id"]) and not x["cursed"]
        ]
        if items:
            break
    (item,) = items
    uid = item["item_id"]
    assert manager.claim_container_loot(key, "hoard_dragon_lair")["already_claimed"]
    with pytest.raises(ValueError):
        manager.equip_item(uid, character_id=pc)
    manager.attune_item(pc, uid, "attune", rest_key="bond")
    manager.equip_item(uid, character_id=pc)
    assert uid in manager.get_mechanical_actor(pc)["actions"]
    manager.attune_item(pc, uid, "release")
    other = make(manager)
    manager.transfer_item(pc, other, uid)
    manager.sell_item(uid, 0, character_id=other)
    manager.recover_relic(item["instance_id"], character_id=pc)
    assert (
        next(
            x
            for x in manager.get_mechanical_actor(pc)["inventory"]
            if x["item_id"] == uid
        )["charges"]
        == item["charges"]
    )


def test_named_recovery():
    from dm_engine.custody import strip_named

    d = EncounterDirector(new_campaign(), DATA)
    npc = d.actor(d.named("war", level=20, class_id="miles")["id"])
    assert "strike_" + npc.profile["arm_id"] in npc.actions
    uid = npc.profile["arm_id"]
    r = strip_named(d, npc)
    row = d._pc("hero")
    add_loot_to_character(row, r)
    assert any(i["item_id"] == uid and not i["attuned"] for i in row["inventory"])
    assert any("__office_miles__" in i["item_id"] for i in row["inventory"])


def test_agent_vault_to_battle(agent):  # noqa: F811
    call, _ = agent
    cid = call(
        "create",
        dict(
            campaign_name="The Mouth of Avernus",
            starting_region="italia",
            master_seed=79,
        ),
    )["campaign_id"]

    def read(method, *args, **kwargs):
        return call("read", dict(method=method, args=list(args), kwargs=kwargs), cid)[
            "result"
        ]

    def turn(k, method, *args, **kwargs):
        req = dict(
            turn_key=k,
            expected_revision=read("compact")["revision"],
            operations=[dict(method=method, args=list(args), kwargs=kwargs)],
        )
        result = call("turn", req, cid)["result"]
        assert call("turn", req, cid)["result"]["already_applied"]
        return result["results"][0]

    build = dict(BUILD, equipment=[])
    pc = turn("make", "confirm_character", build, read("preview_character", build))[
        "character_id"
    ]
    for k in ("vault0", "vault10"):
        (item,) = turn(k, "claim_container_loot", k, "hoard_dragon_lair")["loot"][
            "magic_items"
        ]
        uid = item["item_id"]
        turn("bond" + k, "attune_item", pc, uid, "attune", rest_key="rest" + k)
        turn("equip" + k, "equip_item", uid, character_id=pc)
        assert uid in read("actor", pc)["actions"]
        if k == "vault0":
            weapon = uid
    assert "strike_" + weapon in read("actor", pc)["actions"]
    opts = dict(creature_specs=[dict(creature_id="wolf")], allow_nonhostile=True)
    read("assess_danger", "path", options=opts)
    foe = turn("start", "start_regional_encounter", "path", **opts)["enemy_ids"][0]
    now = read("compact")
    if now["current_actor"] != pc:
        turn(
            "wait",
            "advance_combat_turn",
            "path",
            "wolf",
            actor_id=foe,
            round_no=now["round"],
        )
    result = turn(
        "invoke", "resolve_combat_action", "path", "call", pc, foe, uid, distance_ft=5
    )
    assert result["rolls"]["relic"]["remaining"] == item["charges"] - 1
    assert any(
        i["item_id"] == uid and i["charges"] == item["charges"] - 1
        for i in read("actor", pc)["inventory"]
    )


@pytest.mark.parametrize("cid", sorted(W._read("rules/named_rewards.json")))
def test_all_trophies_are_static_and_executable(cid):
    c = CREATURES[cid]
    actor = F.creature(
        "c", c["region_ids"][0], cid, cid, rank="greater", allow_nonhostile=True
    )
    a, b = [
        g.creature_drop(W, RNGService(i).get_stream("award"), actor, str(i))
        for i in [1, 2]
    ]
    assert a["item_id"] != b["item_id"]
    assert a["effect"] == b["effect"]
    for seed in range(18):
        d, foe, uid = fight(a, seed)
        r = replay(d, ("battle", "rite", "hero", foe, uid), dict(distance_ft=5))
        if r["rolls"].get("impact"):
            assert r["rolls"]["impact"] == W._read("rules/named_rewards.json")[cid][3]
            return
    pytest.fail("no failed save")


def test_first_trophy_and_no_duplicate():
    d = EncounterDirector(new_campaign("italia", 20, 79), DATA)
    for n in (1, 2):
        key = "den" + str(n)
        foe = d.start(key, creature_specs=[dict(creature_id="aventine_smoke")])[
            "enemy_ids"
        ][0]
        advance_to(d, key, "hero")
        target = d.actor(foe)
        target.hp_current = 1
        target.ac = 1
        d._save_actor(target)
        for i in range(2):
            d.action(key, str(i), "hero", foe, "gladius", distance_ft=5)
            if not d.actor(foe).hp_current:
                break
        d = EncounterDirector(json.loads(json.dumps(d.campaign)), DATA)
        with pytest.raises(ValueError):
            d.enemy_loot(key, foe, "hero", accessible_remains=False)
        loot = d.enemy_loot(key, foe, "hero", accessible_remains=True)
        assert len(loot["loot"]["magic_items"]) == int(n == 1)
        assert d.enemy_loot(key, foe, "hero", accessible_remains=True)[
            "already_claimed"
        ]
    assert (
        len(
            [
                i
                for i in d._pc("hero")["inventory"]
                if "__aventine_smoke__" in i["item_id"]
            ]
        )
        == 1
    )


def test_travel_with_bonded_gear(manager):  # noqa: F811
    from test_character_portability import new

    pc = make(manager)
    for i in range(32):
        loot = manager.claim_container_loot("port" + str(i), "hoard_dragon_lair")
        prizes = [x for x in loot["loot"]["magic_items"] if g.generated(x["item_id"])]
        if prizes:
            break
    uid = prizes[0]["item_id"]
    manager.attune_item(pc, uid, "attune", rest_key="bind")
    manager.equip_item(uid, character_id=pc)
    passport = manager.export_character(pc)
    other = new(manager.dm_engine_dir, "Port")
    other_id = other.import_character(passport)["character_id"]
    assert uid in other.get_mechanical_actor(other_id)["actions"]


@pytest.mark.parametrize("uid", sorted(g.LEGACY))
def test_legacy_weapon(uid):
    d, foe, _ = fight(dict(item_id=uid, is_magic=True, quantity=1))
    a = d.actor("hero")
    assert a.actions["strike_" + uid]["weapon_bonus"] == int(
        uid == "golden_sickle_of_gaul"
    )
    if uid == "galli_eunuch_dagger":
        r = replay(d, ("battle", "suggest", "hero", foe, uid), dict(distance_ft=5))
        assert r["raw"] == 0 and uid not in d.actor("hero").actions


@pytest.mark.parametrize("trait", g.TRIGGERS)
def test_conditional_edge(trait):
    d, foe, uid = fight(SAMPLES[trait])
    actor = d.actor("hero")
    target = d.actor(foe)
    attack = actor.actions["strike_" + uid]
    if trait == "pierce":
        assert attack["proficiency_bonus"] == actor.proficiency_bonus + 1
        return
    from types import SimpleNamespace

    state = SimpleNamespace(current_round=1)
    target.ac = 17
    actor.hp_current = 2
    log = {}
    assert g.on_hit({}, state, actor, target, attack, log, True, 10, 5) > 0
    assert log["edge"]["trigger"] == trait
    state.current_round = 3
    actor.hp_current = actor.hp_max
    target.ac = 10
    target.profile["creature_type"] = "construct"
    g.on_hit({}, state, actor, target, attack, log, False, target.hp_max, 5)
    assert log["edge"]["trigger"] is None


def test_disarm_generated_sidearm():
    from dm_engine.custody import strip_named

    for seed in range(1, 40):
        d = EncounterDirector(new_campaign(level=20, seed=seed), DATA)
        npc = d.named("watch", level=20, class_id="miles")
        uid = npc["id"]
        prize = npc["profile"]["arm_id"]
        e = d.start("gate", named_ids=[uid], creature_specs=[])
        state = e["state"]
        current = state["combatants"][state["current_turn_index"]]["character_id"]
        d.tactic(
            "gate",
            "field",
            current,
            "deploy",
            positions={"hero": 0, uid: 5},
            reason="Gate",
        )
        advance_to(d, "gate", "hero")
        r = d.tactic(
            "gate",
            "catch",
            "hero",
            "disarm_relic",
            target_id=uid,
            reason="Catch the wrist",
        )
        if not r["success"]:
            continue
        after = d.actor(uid)
        assert prize not in after.actions and "strike_" + prize not in after.actions
        assert sum(i["item_id"] == prize for i in d.actor("hero").inventory) == 1
        assert not any(i["item_id"] == prize for i in strip_named(d, after).items)
        return
    pytest.fail("no contested disarm")


def test_wardrobe_passives():
    for trait in ("guard", "fleet", "resistance"):
        item = SAMPLES[trait]
        d, _, uid = fight(item)
        equipped = d.actor("hero")
        d._pc("hero")["equipment"] = []
        plain = d.actor("hero")
        if trait == "guard":
            assert equipped.ac > plain.ac
        if trait == "fleet":
            assert equipped.speed == plain.speed + 5
        if trait == "resistance":
            assert g.rule(W, uid)["power"]["damage_type"] in equipped.resistances
    for form in ("shield", "cuirass", "staff"):
        d, _, uid = fight(SAMPLES[form])
        ac = d.actor("hero").ac
        d._pc("hero")["equipment"] = []
        assert ac > d.actor("hero").ac


def test_reactive_charge_and_retaliation():
    from types import SimpleNamespace

    d, foe, uid = fight(dict(SAMPLES["renewal"], charges=0))
    a = d.actor("hero")
    target = d.actor(foe)
    state = SimpleNamespace(current_round=1)
    e = {}
    for _ in range(2):
        g.on_hit(e, state, a, target, {}, {}, False, 40, 5)
    assert a.inventory[0]["charges"] == 1
    d, foe, uid = fight(SAMPLES["retort"])
    for _ in range(2):
        g.on_hit(e, state, d.actor(foe), d.actor("hero"), {}, {}, False, 40, 5)
    assert len(e["ongoing"]) == 1
    assert e["ongoing"]["retort:hero"]["target"] == foe


def test_focus_preserves_one_slot():
    item = dict(SAMPLES["focus"], attuned=True)
    d, foe, uid = fight(item)
    d._pc("hero").update(
        character_class="rerum_investigator", spells=["pearl_in_vinegar"]
    )
    slots = d.actor("hero").spell_slots[1][0]
    for index in range(2):
        advance_to(d, "battle", "hero")
        hit = replay(
            d,
            ("battle", str(index), "hero", foe, "pearl_in_vinegar"),
            dict(distance_ft=5),
        )
        assert bool(hit["rolls"].get("preserved_slot")) == (index == 0)
        assert d.actor("hero").spell_slots[1][0] == slots - index
        d.advance(
            "battle",
            "end" + str(index),
            actor_id="hero",
            round_no=d.encounters["battle"]["state"]["current_round"],
        )


def test_cursed_cost_and_release(manager):  # noqa: F811
    pc = make(manager, "pontifex", None, 1)
    for n in range(150):
        result = manager.claim_container_loot("treasury" + str(n), "hoard_dragon_lair")
        items = [
            i
            for i in result["loot"]["magic_items"]
            if g.generated(i["item_id"]) and i["cursed"]
        ]
        if items:
            break
    assert items
    uid = items[0]["item_id"]
    manager.attune_item(pc, uid, "attune", rest_key="bond")
    manager.equip_item(uid, character_id=pc)
    with pytest.raises(ValueError, match="curse"):
        manager.attune_item(pc, uid, "release")
    priest = make(manager, "rerum_investigator", "school_of_evocation", 10)
    manager.attune_item(pc, uid, "remove_curse", caster_id=priest)
    assert uid not in manager.get_mechanical_actor(pc)["equipment"]


@pytest.mark.parametrize(
    "uid",
    [
        k
        for k in W.ids("magic_item")
        if W.lookup("magic_item", k).get("form") in {"Blade", "Staff"}
    ],
)
def test_old_workshop_weapon_strikes_empty(uid):
    d, foe, _ = fight(
        dict(
            item_id=uid,
            instance_id="unique",
            charges=0,
            is_magic=True,
            quantity=1,
            temper="reach",
        )
    )
    assert uid not in d.actor("hero").actions
    r = replay(d, ("battle", "hit", "hero", foe, "strike_" + uid), dict(distance_ft=5))
    assert "attack" in r["rolls"]


def test_every_office_and_consistent_ranks():
    assert set(g.OFFICES) == set(F.generation["classes"])
    for region in W.ids("region"):
        for office in g.OFFICES:
            item = g.create(
                W, region, "very_rare", "office_" + office, "0" * 24, "trial"
            )
            g.validate(W, item)
            assert (
                W._read("rules/workshops.json")[region]["motif"] in item["display_name"]
            )
            assert item["form"] in g.SLOTS
    for level in range(1, 21):
        d = EncounterDirector(new_campaign(level=level), DATA)
        actor = d.actor(d.named("marshal", level=level, class_id="miles")["id"])
        tier = individual_tier(None, actor.profile["estimated_xp"])
        assert any("__office_" in x["item_id"] for x in actor.inventory) == (tier >= 6)
        exempt = d.actor(
            d.named("exempt", level=level, class_id="miles", treasure_policy="none")[
                "id"
            ]
        )
        assert not any(g.generated(i["item_id"]) for i in exempt.inventory)


def test_reproducible_across_party_levels_and_corpse_exclusion():
    for region in W.ids("region"):
        cache = []
        for level in (1, 20):
            d = EncounterDirector(new_campaign(region, level, 79), DATA)
            cache.append(
                d.loot.roll_container_loot(
                    "large_chest",
                    region,
                    "lair",
                    "box",
                    strict_region=True,
                    planned_rarity="legendary",
                ).to_dict()
            )
            assert cache[-1]["magic_items"][0]["rarity"] == "legendary"
            for n in range(8):
                corpse = d.loot.roll_container_loot(
                    "corpse", region, "outdoor", str(n), strict_region=True
                )
                assert all(not g.generated(i["item_id"]) for i in corpse.magic_items)
        assert cache[0] == cache[1]


def test_director_gear_search():
    from dm_engine.procedures import procedures

    for query in (
        "recovered trophy mask",
        "generated cache gear",
        "wearable slots attunement",
    ):
        result = procedures(query=query, budget=48000)
        assert "rewards" in [s["id"] for s in result["sections"]]
