"""Real catalog builds and disposable campaign transactions only."""

import json
from collections import Counter
import pytest
from test_build_policy import BUILD, ROOT, manager
from test_regional_combat import new_campaign, advance_to
from dm_engine.actor_factory import ActorFactory
from dm_engine.encounter_director import EncounterDirector
from dm_engine.player_guide import PlayerGuide
from dm_engine.workshops import shop, local_kit, recipes, register_import
from scripts.build_workshops import build

F = ActorFactory(ROOT / "data")
GUIDE = PlayerGuide(F.world)


def make(m, cls="artifex", sub=None, level=10, **kwargs):
    data = dict(
        BUILD,
        character_class=cls,
        character_level=level,
        spells=[],
        equipment=[],
        character_subclass=sub,
        wealth={"coins": {"as": 80000}},
    )
    data.pop("patron_id")
    data.update(kwargs)
    return m.create_character(**data)["character_id"]


def test_counts_and_compilation():
    build()
    counts = Counter(F.world.lookup("item", i)["category"] for i in F.world.ids("item"))
    assert sum(n for k, n in counts.items() if k.endswith(("_melee", "_ranged"))) == 112
    assert sum(n for k, n in counts.items() if k.endswith("_armor")) == 50
    assert (
        counts["armor"] == 35
        and counts["trade_good"] == 162
        and counts["adventuring_gear"] == 100
    )
    assert len(F.world.ids("magic_item")) == 308
    assert (
        sum(
            F.world.lookup("magic_item", i)["rarity"] == "legendary"
            for i in F.world.ids("magic_item")
        )
        == 67
    )


@pytest.mark.parametrize("region", F.world.ids("region"))
def test_every_kit_and_all_boss_ranks(region):
    options = GUIDE.choices("item", region_id=region, class_id="miles")["options"]
    assert all(x["local"] for x in options if x["suggested"])
    assert not next(x for x in options if x["id"] == "gladius")["suggested"]
    source = shop(F.world, region)
    for cls in F.generation["classes"]:
        assert set(local_kit(F, region, cls)) <= source["stock"].keys()
    d = EncounterDirector(new_campaign(region, level=20), ROOT / "data")
    for i, level in enumerate([1, 5, 11, 17, 20, 20]):
        key = f"boss{i}"
        e = d.boss(key, level=level, class_id="miles")
        uid = e["enemy_ids"][0]
        boss = d.actor(uid)
        relic = boss.profile["relic_id"]
        assert F.world.lookup("magic_item", relic)["unique"] == (i in (3, 4))
        assert (
            relic in source["relics"]
            and relic in boss.equipment
            and relic in boss.actions
        )
        assert F.world.lookup("magic_item", relic)["minimum_level"] <= level
        before = next(x for x in boss.inventory if x["item_id"] == relic).copy()
        advance_to(d, key, uid)
        receipt = d.action(key, "fire", uid, "hero", relic, distance_ft=5)
        assert receipt["rolls"]["relic"]["remaining"] == before["charges"] - 1
        d = EncounterDirector(json.loads(json.dumps(d.campaign)), ROOT / "data")
        assert d.action(key, "fire", uid, "hero", relic, distance_ft=5)[
            "already_applied"
        ]
        d.finish(key)
    assert len(d.gs["issued_relics"]) == 2


def test_kit_confirmation_and_stock(manager):
    data = dict(BUILD, kit_region="serica_trade", character_class="miles", spells=[])
    del data["equipment"]
    shown = manager.preview_character(data)
    assert shown["sheet"]["equipment"] == local_kit(F, "serica_trade", "miles")
    pc = manager.confirm_character(data, shown)["character_id"]
    stock = manager.regional_workshop(pc)
    assert stock["region"] == "aegyptus" and len(stock["source_notes"]) == 2
    with pytest.raises(ValueError):
        manager.buy_item("work_serica_trade_goods0", character_id=pc)
    with pytest.raises(ValueError):
        manager.buy_item(stock["relics"][0], character_id=pc)
    pc = make(manager)
    key = "work_aegyptus_tool0"
    with pytest.raises(ValueError):
        manager.buy_item(key, 0, character_id=pc)
    for i in range(2):
        manager.buy_item(key, character_id=pc)
    with pytest.raises(ValueError, match="sold out"):
        manager.buy_item(key, character_id=pc)


def supplies(m, pc, *names):
    for name in names:
        m.buy_item("work_aegyptus_" + name, character_id=pc)


def test_forge_and_specialty(manager):
    pc = make(manager, sub="battle_smith")
    supplies(manager, pc, "tool0", "goods0", "goods2")
    r = manager.craft_item("one", pc, "knife")
    uid = r["created"]["item_id"]
    assert manager.craft_item("one", pc, "knife")["already_applied"]
    with pytest.raises(ValueError):
        manager.craft_item("one", pc, "shield")
    with pytest.raises(ValueError):
        manager.craft_item("bad", pc, "line", target_id=uid)
    manager.equip_item(uid, character_id=pc)

    def bonus():
        return manager.get_mechanical_actor(pc)["actions"][uid]["proficiency_bonus"]

    old = bonus()
    manager.craft_item("hone", pc, "hone", target_id=uid)
    assert bonus() == old + 1
    # Battle Smith's level-six tool mastery saves one hour per job.
    assert manager.active_campaign["game_state"]["elapsed_hours"] == 2


def test_alchemy_paths(manager):
    pc = make(manager, "alchemist", "albedo")
    rules = manager.regional_workshop(pc)["craft"]
    assert rules["albedo"]["dc"] <= 13
    supplies(manager, pc, "tool1", "goods0", "goods0", "goods1")
    with pytest.raises(ValueError):
        manager.craft_item("skip", pc, "albedo")
    r = manager.craft_item("experiment", pc, "nigredo", skill="nature")
    assert manager.craft_item("experiment", pc, "nigredo", skill="nature")[
        "already_applied"
    ]
    assert bool(manager.regional_workshop(pc)["project"]) == r["check"]["success"]
    item = manager.craft_item("brew", pc, "elixir")["created"]["item_id"]
    manager.update_character_hp(pc, 2, reason="Synthetic injury")
    assert manager.use_draught("sip", pc, item)["healed"] >= 4
    assert manager.use_draught("sip", pc, item)["already_applied"]
    with pytest.raises(ValueError):
        manager.use_draught("sip2", pc, item)
    other = make(manager, "artifex", "alchemist")
    assert "elixir" in manager.regional_workshop(other)["craft"]
    assert "rubedo" not in manager.regional_workshop(other)["craft"]


def test_claim_recharge_equip_transfer_and_resale(manager):
    pc = make(manager, "alchemist", "citrinitas", 20)
    e = manager.start_named_boss_encounter("court", level=17, class_id="miles")
    enemy = e["enemy_ids"][0]
    boss = manager.get_mechanical_actor(enemy)
    uid = boss["profile"]["relic_id"]
    state = e["state"]
    current = state["combatants"][state["current_turn_index"]]["character_id"]
    if current != enemy:
        manager.advance_combat_turn(
            "court", "next", actor_id=current, round_no=state["current_round"]
        )
    result = manager.resolve_combat_action(
        "court", "cast", enemy, pc, uid, distance_ft=5
    )
    instance = result["rolls"]["relic"]
    manager.adjudicate_effect(
        "fall",
        enemy,
        "damage",
        source="hazard",
        reason="Falling roof",
        amount=400,
        damage_type="force",
        encounter_key="court",
    )
    manager.claim_enemy_loot("court", enemy, accessible_remains=True)
    assert manager.claim_enemy_loot("court", enemy, accessible_remains=True)[
        "already_claimed"
    ]

    def find(owner):
        return next(
            i
            for i in manager.get_mechanical_actor(owner)["inventory"]
            if i["item_id"] == uid
        )

    assert find(pc)["charges"] == instance["remaining"] and not find(pc)["attuned"]
    with pytest.raises(ValueError):
        manager.equip_item(uid, character_id=pc)
    supplies(manager, pc, "tool2", "goods3")
    manager.craft_item("refill", pc, "recharge", target_id=uid)
    assert find(pc)["charges"] == instance["remaining"] + 1
    manager.attune_item(pc, uid, "attune", rest_key="bond")
    manager.equip_item(uid, character_id=pc)
    assert uid in manager.get_mechanical_actor(pc)["actions"]
    manager.attune_item(pc, uid, "release")
    other = make(manager)
    manager.transfer_item(pc, other, uid)
    assert find(other)["instance_id"] == instance["instance_id"]
    manager.sell_item(uid, 0, character_id=other)
    manager.recover_relic(instance["instance_id"], character_id=pc)
    assert find(pc)["instance_id"] == instance["instance_id"]
    with pytest.raises(ValueError):
        manager.recover_relic(instance["instance_id"], character_id=pc)
    with pytest.raises(ValueError):
        register_import(
            manager.active_campaign["game_state"], F.world, {"inventory": [find(pc)]}
        )


def test_disarm_and_replay():
    for seed in range(1, 30):
        d = EncounterDirector(new_campaign(level=20, seed=seed), ROOT / "data")
        e = d.boss("bridge", level=20, class_id="miles")
        uid = e["enemy_ids"][0]
        relic = d.actor(uid).profile["relic_id"]
        state = e["state"]
        cur = state["combatants"][state["current_turn_index"]]["character_id"]
        d.tactic(
            "bridge",
            "field",
            cur,
            "deploy",
            positions={"hero": 0, uid: 5},
            reason="Meet in melee",
        )
        advance_to(d, "bridge", "hero")
        args = ("bridge", "claim", "hero", "disarm_relic")
        r = d.tactic(*args, target_id=uid, reason="Catch the wrist")
        if not r["success"]:
            continue
        assert d.tactic(*args, target_id=uid, reason="Catch the wrist")[
            "already_applied"
        ]
        assert relic not in d.actor(uid).actions and relic not in d.actor(uid).equipment
        assert sum(x["item_id"] == relic for x in d.actor("hero").inventory) == 1
        assert not any(x["item_id"] == relic for x in d.actor(uid).inventory)
        return
    pytest.fail("No successful opposed check")


@pytest.mark.parametrize(
    "sub,name", [("albedo", "aegis"), ("nigredo", "veil"), ("citrinitas", "flash")]
)
def test_specialty_has_early_combat_preparation(manager, sub, name):
    pc = make(manager, "alchemist", sub, 3)
    rules = manager.regional_workshop(pc)["craft"]
    assert set(rules) & {"veil", "aegis", "flash"} == {name}
    for k in ("tool", "material"):
        manager.buy_item(rules[name][k], character_id=pc)
    item = manager.craft_item("mix", pc, name)["created"]["item_id"]
    assert item in manager.get_mechanical_actor(pc)["actions"]
    npc = manager.generate_named_npc("spar", level=4, class_id="miles")["id"]
    e = manager.start_regional_encounter("court", named_ids=[npc])
    s = e["state"]
    if s["combatants"][s["current_turn_index"]]["character_id"] != pc:
        manager.advance_combat_turn("court", "next", actor_id=npc, round_no=1)
    target = pc if name == "aegis" else npc
    args = ("court", "use", pc, target, item)
    assert manager.resolve_combat_action(*args, distance_ft=0 if target == pc else 5)[
        "rolls"
    ]["consumed"]
    assert manager.resolve_combat_action(*args, distance_ft=0 if target == pc else 5)[
        "already_applied"
    ]
    assert item not in manager.get_mechanical_actor(pc)["actions"]


def test_project_follows_all_stages_and_rollback(manager, monkeypatch):
    from dm_engine.rng import RNGService

    pc = make(manager, "alchemist", "nigredo", 10)
    supplies(manager, pc, "tool1", "goods0", "goods0", "goods1", "goods2", "goods3")
    monkeypatch.setattr(RNGService, "roll_d20", lambda *a: 1)
    r = manager.craft_item("loss", pc, "nigredo")
    assert r["backlash"]["after"]["hp"] == r["backlash"]["before"]["hp"] - 1
    monkeypatch.setattr(RNGService, "roll_d20", lambda *a: 20)
    for stage in ["nigredo", "albedo", "citrinitas", "rubedo"]:
        r = manager.craft_item(stage, pc, stage)
        assert r["check"]["success"]
    assert r["created"]["perfected"] and not manager.regional_workshop(pc)["project"]
    assert manager.use_draught("drink", pc, r["created"]["item_id"])["healed"] == 1


def test_workshop_atomic_batch_and_reentry(manager):
    pc = make(manager, sub="armorer")
    supplies(manager, pc, "tool0", "goods1", "goods1")
    revision = manager.get_campaign_snapshot()["revision"]
    op = dict(method="craft_item", args=["make", pc, "coat"])
    with pytest.raises(ValueError):
        manager.apply_turn(
            "bad", revision, [op, dict(method="craft_item", args=["bad", pc, "hone"])]
        )
    assert revision == manager.get_campaign_snapshot()["revision"]
    result = manager.apply_turn("good", revision, [op])
    uid = result["results"][0]["created"]["item_id"]
    manager.equip_item(uid, character_id=pc)
    old = manager.get_mechanical_actor(pc)["ac"]
    manager.craft_item("line", pc, "line", target_id=uid)
    assert manager.get_mechanical_actor(pc)["ac"] == old + 1
    cid = manager.active_campaign_id
    manager.exit_mode()
    manager.enter_mode(cid)
    assert manager.craft_item("line", pc, "line", target_id=uid)["already_applied"]
    assert manager.get_mechanical_actor(pc)["ac"] == old + 1
