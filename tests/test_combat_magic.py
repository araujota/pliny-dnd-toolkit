"""Synthetic fights through the normal player, encounter and save paths."""

import json
from collections import Counter

import pytest
from test_agent_skill_contract import agent  # noqa: F401
from test_build_policy import manager  # noqa: F401

from dm_engine.encounter_director import EncounterDirector
from dm_engine.player_spells import options
from test_regional_combat import DATA, FACTORY as F, WORLD, advance_to, new_campaign

BOOK = {k: WORLD.lookup("spell", k) for k in WORLD.ids("spell")}
RITES = {k: r for k, r in BOOK.items() if "combat" in r}
RELICS = {k: WORLD.lookup("magic_item", k) for k in WORLD.ids("magic_item")}
FULL = [
    c
    for c in F.player_spell_policy["classes"]
    if F.build_config(c)["casting"] == "full"
]


def owner(sid):
    return next(c for c in FULL if sid in F.player_spell_policy["classes"][c])


def fight(sid=None, level=20, count=1, seed=79, gear=None, cls=None):
    campaign = new_campaign(level=level, seed=seed)
    row = campaign["characters"]["roster"][0]
    row.update(
        hp_max=200,
        hp_current=100,
        ac=9,
        equipment=[],
        character_class=cls or (owner(sid) if sid else "miles"),
        spells=[sid] if sid else [],
    )
    if gear:
        row.update(
            equipment=[gear],
            inventory=[
                dict(
                    item_id=gear,
                    quantity=1,
                    instance_id="one",
                    charges=1,
                    attuned=True,
                    is_magic=True,
                    temper="echo",
                )
            ],
        )
    d = EncounterDirector(campaign, DATA)
    e = d.start(
        "battle",
        creature_specs=[dict(creature_id="wolf") for _ in range(count)],
        allow_nonhostile=True,
    )
    for uid in e["enemy_ids"]:
        enemy = d.actor(uid)
        enemy.hp_max = enemy.hp_current = 300
        d._save_actor(enemy)
    return d, e["enemy_ids"]


def replay(d, args, kwargs):
    result = d.action(*args, **kwargs)
    saved = json.dumps(d.campaign)
    restored = EncounterDirector(json.loads(saved), DATA)
    assert restored.action(*args, **kwargs) == dict(result, already_applied=True)
    assert json.loads(saved) == restored.campaign
    return result


def test_coverage():
    assert len(RITES) == 133 and len(BOOK) == 277 and len(FULL) == 5
    assert len(RELICS) == 308 and sum("power" in r for r in RELICS.values()) == 224
    for cls, paths in F.progression["subclass_definitions"].items():
        for sub in [None, *paths]:
            casting = F.build_config(cls, sub)["casting"]
            if casting == "none":
                continue
            for level in range(1, 21):
                if sub and F.subclass_unlock(cls, sub) > level:
                    continue
                available = set(options(F, cls, sub, level)["eligible"]) & RITES.keys()
                actions = F.spell_actions(available, "wisdom", level)
                counts = Counter(
                    (r["slot_level"], r["resolution"]) for r in actions.values()
                )
                assert counts[0, "saving_throw"] >= 2 and counts[0, "temporary_hp"]
                tiers = F.slot_table(level, casting)
                assert set(r["slot_level"] for r in actions.values()) == {0, *tiers}
                if tiers:
                    assert sum(r["slot_level"] == 1 for r in actions.values()) >= 3
                if cls in FULL:
                    exclusive = available.difference(
                        *(F.player_spell_policy["classes"][c] for c in FULL if c != cls)
                    )
                    assert {BOOK[k]["level"] for k in exclusive} == {0, *tiers}


@pytest.mark.parametrize("sid", RITES)
def test_every_rite(sid):
    rule = RITES[sid]
    tier = rule["level"]
    assert rule["flavor"] and rule["pliny_refs"]
    if sid != "scutum_aegis":
        assert rule["pliny_refs"][1].startswith("https://")
    count = rule["combat"]["target_count"]
    d, enemies = fight(sid, max(1, 2 * tier - 1), count)
    hero = d.actor("hero")
    action = hero.actions[sid]
    kind = action["resolution"]
    if kind == "reaction":
        with pytest.raises(ValueError):
            advance_to(d, "battle", "hero")
            d.action("battle", "illegal", "hero", "hero", sid, distance_ft=0)
        for seed in range(12):
            d, (wolf,) = fight(sid, seed=seed)
            advance_to(d, "battle", wolf)
            attack = next(
                k
                for k, v in d.actor(wolf).actions.items()
                if v["resolution"] == "single_attack_roll"
            )
            slots = d.actor("hero").spell_slots[tier][0]
            result = replay(
                d,
                ("battle", "hit", wolf, "hero", attack),
                dict(distance_ft=5, defense=sid),
            )
            if result["rolls"].get("reaction"):
                assert d.actor("hero").spell_slots[tier][0] == slots - 1
                if sid == "scutum_aegis":
                    assert result["rolls"]["attack"]["dc"] == 14
                else:
                    assert result["rolls"]["reduction"] == action["reduction"]
                    assert result["raw"] == max(
                        0, result["rolls"]["damage"]["total"] - action["reduction"]
                    )
                return
            assert d.actor("hero").spell_slots[tier][0] == slots
        pytest.fail("No attack hit")
    advance_to(d, "battle", "hero")
    hostile = kind == "saving_throw"
    uid = enemies[0] if hostile else "hero"
    kwargs = dict(distance_ft=5 if hostile else 0)
    if count > 1:
        kwargs["additional_targets"] = dict.fromkeys(enemies[1:], 5)
    if action.get("cleanse"):
        hero.conditions["poisoned"] = {}
        d._save_actor(hero)
    result = replay(d, ("battle", "cast", "hero", uid, sid), kwargs)
    after = d.actor("hero")
    if tier:
        assert after.spell_slots[tier][0] == hero.spell_slots[tier][0] - 1
    else:
        assert after.spell_slots == hero.spell_slots
    if hostile:
        assert "save" in result["rolls"]
        if action["half_on_save"]:
            assert result["hp_after"] < 300
        if count > 1:
            assert len(result["rolls"]["additional_targets"]) == 2
            assert all(d.actor(i).hp_current < 300 for i in enemies)
        if action.get("spirit_damage"):
            hp = d.actor(uid).hp_current
            advance_to(d, "battle", uid)
            advance_to(d, "battle", "hero")
            assert d.actor(uid).hp_current == hp - action["spirit_damage"]
    elif kind == "healing":
        assert after.hp_current > 100 and "poisoned" not in after.conditions
    else:
        assert after.temp_hp > 0


@pytest.mark.parametrize("gear", [k for k, v in RELICS.items() if "power" in v])
@pytest.mark.parametrize("aid", [True, False])
def test_shared_relic(gear, aid):
    d, (wolf,) = fight(gear=gear)
    advance_to(d, "battle", "hero")
    hero = d.actor("hero")
    hero.conditions["frightened"] = {}
    d._save_actor(hero)
    sid = "aid_" + gear if aid else gear
    result = replay(
        d,
        ("battle", "use", "hero", "hero" if aid else wolf, sid),
        dict(distance_ft=0 if aid else 5),
    )
    assert result["rolls"]["relic"] == dict(instance_id="one", remaining=0)
    after = d.actor("hero")
    assert not {gear, "aid_" + gear}.intersection(after.actions)
    if aid:
        assert after.temp_hp or after.hp_current > 100
        if hero.actions[sid].get("cleanse"):
            assert "frightened" not in after.conditions
    else:
        assert "save" in result["rolls"]


def test_agent_combat_turn(agent):  # noqa: F811
    from test_build_policy import BUILD

    call, _ = agent
    menu = call(
        "options", dict(category="spell", class_id="augeo", level=1, combat_only=True)
    )["result"]["options"]
    assert all(r["available"] and r["automatic_combat"] for r in menu)
    assert {"horn_of_the_monoceros", "herd_of_axis", "sandstone_lotus"} <= {
        r["id"] for r in menu
    }
    cid = call(
        "create", dict(campaign_name="Rites", starting_region="italia", master_seed=79)
    )["campaign_id"]

    def read(name, *args):
        return call("read", dict(method=name, args=list(args)), cid)["result"]

    def turn(name, method, *args, **kwargs):
        request = dict(
            turn_key=name,
            expected_revision=read("compact")["revision"],
            operations=[dict(method=method, args=list(args), kwargs=kwargs)],
        )
        outcome = call("turn", request, cid)["result"]
        assert call("turn", request, cid)["result"]["already_applied"]
        return outcome["results"][0]

    build = dict(
        BUILD,
        spells=[
            "horn_of_the_monoceros",
            "linden_bark",
            "herd_of_axis",
            "sandstone_lotus",
        ],
    )
    pc = turn("create", "confirm_character", build, read("preview_character", build))[
        "character_id"
    ]
    fight = turn(
        "fight",
        "start_regional_encounter",
        "lane",
        creature_specs=[dict(creature_id="wolf")] * 2,
        allow_nonhostile=True,
    )
    a, b = fight["enemy_ids"]
    state = read("compact")
    while state["current_actor"] != pc:
        uid = state["current_actor"]
        turn(
            uid,
            "advance_combat_turn",
            "lane",
            uid,
            actor_id=uid,
            round_no=state["round"],
        )
        state = read("compact")
    assert state["actors"][pc]["reactions"] == ["sandstone_lotus"]
    assert "sandstone_lotus" not in state["actors"][pc]["actions"]
    result = turn(
        "cast",
        "resolve_combat_action",
        "lane",
        "two",
        pc,
        a,
        "herd_of_axis",
        distance_ft=10,
        additional_targets={b: 15},
    )
    assert result["rolls"]["additional_targets"][b]["hp_after"] < 11
    assert read("actor", pc)["spell_slots"]["1"][0] == 1


def test_volley_rejects_invalid_targets_and_checks_real_positions():
    d, (a, b, c) = fight("amber_chain", count=3)
    advance_to(d, "battle", "hero")
    e = d.encounters["battle"]
    e["battlefield"] = dict(
        positions={"hero": 0, a: 5, b: 10, c: 15},
        cover={"15": "total"},
        dodge=[],
        help={},
        surprised=[],
        reactions={},
        grapples={},
        movement={},
        difficult=[],
    )
    args = ("battle", "key", "hero", a, "amber_chain")
    for invalid in (
        {a: 5},
        {"hero": 0},
        {b: 5},
        {c: 15},
        {"bad": 5},
        {b: True},
        [b],
        {b: 10, c: 15, a: 5},
    ):
        with pytest.raises(ValueError):
            d.action(*args, distance_ft=5, additional_targets=invalid)
    assert d.actor("hero").spell_slots[3][0] == 3 and d.actor(a).hp_current == 300
    d.action(*args, distance_ft=5, additional_targets={b: 10})
    with pytest.raises(ValueError, match="another action"):
        d.action(*args, distance_ft=5, additional_targets={c: 15})


def test_concentration_replacement_break_and_expiry():
    from dm_engine.ongoing import check

    d, (enemy,) = fight("golden_handmaid")
    d.campaign["characters"]["roster"][0]["spells"].append("dancers_on_the_shield")
    advance_to(d, "battle", "hero")
    e = d.encounters["battle"]
    for sid in ("golden_handmaid", "dancers_on_the_shield"):
        d.action("battle", sid, "hero", enemy, sid, distance_ft=5)
        assert [x["spell"] for x in e["ongoing"].values()] == [sid]
        advance_to(d, "battle", enemy)
        advance_to(d, "battle", "hero")
    for _ in range(2):
        advance_to(d, "battle", enemy)
        advance_to(d, "battle", "hero")
    assert not e["ongoing"]
    d.action("battle", "again", "hero", enemy, "golden_handmaid", distance_ft=5)
    assert check(d, e, d.actor("hero"), 200, "hard")["expired"]
    assert not e["ongoing"]


def test_aegis_stops_missiles_and_uses_only_one_reaction():
    d, (enemy,) = fight("scutum_aegis")
    attacker = d.actor(enemy)
    attacker.actions.update(F.spell_actions(["ictus_invisibilia"], "wisdom"))
    attacker.spell_slots = {1: (2, 2)}
    d._save_actor(attacker)
    advance_to(d, "battle", enemy)
    args = ("battle", "missiles", enemy, "hero", "ictus_invisibilia")
    result = replay(d, args, dict(distance_ft=5, defense="scutum_aegis"))
    assert result["rolls"]["aegis"] and result["hp_after"] == 100
    assert (
        d.actor(enemy).spell_slots[1][0] == 1 and d.actor("hero").spell_slots[1][0] == 3
    )
    assert d.encounters["battle"]["regional_reactions"]["hero"] == result["round"]


@pytest.mark.parametrize(
    "sid,kind",
    [
        ("shards_of_rock_crystal", "exposed"),
        ("household_ember", "save"),
        ("gift_on_the_path", "guard"),
        ("thracian_lament", "accuracy"),
        ("unlucky_quarter", "penalty"),
    ],
)
def test_signature(sid, kind):
    from dm_engine.class_systems import adjust, effects

    for seed in range(30):
        d, (enemy,) = fight(sid, seed=seed)
        advance_to(d, "battle", "hero")
        uid = enemy if kind in ("exposed", "penalty") else "hero"
        result = d.action("battle", "test", "hero", uid, sid, distance_ft=5)
        if "rider" in result["rolls"]:
            assert effects(d.gs, uid)[kind]["value"] in (2, 3)
            phase = {"exposed": "defend", "guard": "defend", "save": "save"}.get(
                kind, "attack"
            )
            value = adjust(
                d.gs, "battle", uid, enemy, "strike", {}, phase, {}, 5, "fire", 10
            )
            assert (
                value
                == {"exposed": 12, "guard": 7, "save": 2, "accuracy": 2, "penalty": -2}[
                    kind
                ]
            )
            assert kind not in effects(d.gs, uid)
            return
    pytest.fail("No signature effect")


@pytest.mark.parametrize("cls", FULL)
def test_twenty_levels_without_slots(cls):
    for level in range(1, 21):
        choices = options(F, cls, None, level)["eligible"]
        sid = next(
            k
            for k in choices
            if k in RITES
            and not BOOK[k]["level"]
            and RITES[k]["combat"]["resolution"] == "saving_throw"
        )
        d, (enemy,) = fight(sid, level, cls=cls)
        hero = d.actor("hero")
        hero.spell_slots = {i: (0, n) for i, (_, n) in hero.spell_slots.items()}
        d._save_actor(hero)
        advance_to(d, "battle", "hero")
        assert (
            d.actor("hero").actions[sid]["damage_dice"]
            == f"{1 + sum(level >= n for n in (5, 11, 17))}d8"
        )
        d.action("battle", "empty", "hero", enemy, sid, distance_ft=5)
        assert d.actor("hero").spell_slots == hero.spell_slots


@pytest.mark.parametrize(
    "uid", ["prometheus_fire_starter", "caculus_brand", "taranis_thunder_ring"]
)
def test_treasure_turn_and_refresh(manager, uid):  # noqa: F811
    from test_build_policy import BUILD

    pc = manager.create_character(**dict(BUILD, character_level=6))["character_id"]
    manager.pay_coins(
        "wages",
        None,
        pc,
        2000000,
        purpose="grant",
        grant_coins={"as": 2000000},
        reason="Trade",
    )
    manager.buy_item(uid)
    assert uid not in manager.get_mechanical_actor(pc)["actions"]
    manager.attune_item(pc, uid, "attune", rest_key="bond")
    actor = manager.get_mechanical_actor(pc)
    assert uid in actor["actions"]
    if uid != "prometheus_fire_starter":
        assert ("fire" if uid == "caculus_brand" else "lightning") in actor[
            "resistances"
        ]
    e = manager.start_named_boss_encounter("gate", level=20, class_id="miles")
    enemy = e["enemy_ids"][0]
    state = e["state"]
    if state["combatants"][state["current_turn_index"]]["character_id"] != pc:
        manager.advance_combat_turn(
            "gate", "advance", actor_id=enemy, round_no=state["current_round"]
        )
    args = ("gate", "attack", pc, enemy, uid)
    result = manager.resolve_combat_action(*args, distance_ft=5)
    assert result["rolls"]["spent_treasure"] == uid
    assert result["hp_after"] < result["hp_before"]
    assert manager.resolve_combat_action(*args, distance_ft=5)["already_applied"]
    manager.finish_mechanical_encounter("gate")
    manager.rest_party("pause", kind="short")
    assert uid not in manager.get_mechanical_actor(pc)["actions"]
    manager.rest_party("sleep", kind="long")
    assert uid in manager.get_mechanical_actor(pc)["actions"]


def test_passive_treasures():
    from dm_engine.treasure_magic import PASSIVES, defend
    from dm_engine.actor_effects import damage

    d, (wolf,) = fight()
    hero = d.actor("hero")
    for uid in PASSIVES:
        item = dict(
            item_id=uid, quantity=1, is_magic=True, attuned=RELICS[uid]["attunement"]
        )
        d.campaign["characters"]["roster"][0]["inventory"] = [item]
        actor = d.actor("hero")
        assert uid in actor.profile["charms"]
        save = defend(
            d.actor(wolf),
            actor,
            dict(
                save_ability="constitution",
                condition_on_failure="frightened",
                damage_type="poison",
            ),
        )
        if uid in (
            "eye_of_horus_amulet",
            "mole_ear_amulet",
            "sapphire_of_divine_favor",
            "emerald_of_vitality",
        ):
            assert save
        if uid == "adamant_wardstone":
            assert "frightened" in actor.immunities and damage(actor, 10, "poison") == 0
        if uid == "bandua_warrior_torC":
            assert actor.ac == hero.ac + 1
        if uid == "golden_fleece_fragment":
            assert damage(actor, 10, "piercing") == 5
        if uid == "serpent_tooth_pouch":
            assert damage(actor, 10, "poison") == 5
        if uid == "caculus_brand":
            assert "frightened" in actor.immunities
        item["owner_id"] = "someone_else"
        assert "charms" not in d.actor("hero").profile


def test_radius_and_immunity():
    d, (a, b, c) = fight("herd_of_axis", count=3)
    advance_to(d, "battle", "hero")
    enemy = d.actor(b)
    enemy.immunities.append("piercing")
    d._save_actor(enemy)
    args = ("battle", "herd", "hero", a, "herd_of_axis")
    with pytest.raises(ValueError, match="radius"):
        d.action(*args, distance_ft=5, additional_targets={b: 25})
    result = d.action(*args, distance_ft=5, additional_targets={b: 20, c: 10})
    assert result["rolls"]["additional_targets"][b]["applied"] == 0
    assert d.actor(c).hp_current < 300


@pytest.mark.parametrize("cls", FULL)
def test_named_caster(cls):
    a = F.generate_named("camp", "italia", "named", seed=79, level=20, class_id=cls)
    assert any(
        v.get("slot_level") == 0 and v["resolution"] == "saving_throw"
        for v in a.actions.values()
    )
    assert any(
        v.get("slot_level") == 9 and v["resolution"] == "saving_throw"
        for v in a.actions.values()
    )


def test_ward_does_not_follow_party_out_of_battle():
    from dm_engine.class_systems import effects

    d, _ = fight("household_ember")
    advance_to(d, "battle", "hero")
    d.action("battle", "ward", "hero", "hero", "household_ember", distance_ft=0)
    assert effects(d.gs, "hero")["save"]["value"] == 2
    assert d.actor("hero").temp_hp
    d.finish("battle")
    assert not d.actor("hero").temp_hp
    assert not effects(d.gs, "hero")


def test_no_free_reactions_or_extra_slots():
    d, (enemy,) = fight("scutum_aegis")
    advance_to(d, "battle", enemy)
    e = d.encounters["battle"]
    attack = next(
        k
        for k, v in d.actor(enemy).actions.items()
        if v["resolution"] == "single_attack_roll"
    )
    args = ("battle", "incoming", enemy, "hero", attack)
    e["regional_reactions"] = {"hero": e["state"]["current_round"]}
    with pytest.raises(ValueError, match="reaction"):
        d.action(*args, distance_ft=5, defense="scutum_aegis")
    e["regional_reactions"].clear()
    hero = d.actor("hero")
    hero.spell_slots[1] = (0, 4)
    d._save_actor(hero)
    with pytest.raises(ValueError, match="reaction"):
        d.action(*args, distance_ft=5, defense="scutum_aegis")
    assert not e["turn_usage"] and d.actor("hero").hp_current == 100


@pytest.mark.parametrize(
    "sid", [k for k, r in RITES.items() if r["combat"].get("condition_on_failure")]
)
def test_control_lands_then_expires(sid):
    d, (enemy,) = fight(sid)
    advance_to(d, "battle", "hero")
    target = d.actor(enemy)
    # Force a failed save through the normal saving throw path.
    ability = RITES[sid]["combat"]["save_ability"]
    setattr(target.ability_scores, ability, 1)
    d._save_actor(target)
    hero = d.actor("hero")
    hero.ability_scores.intelligence = hero.ability_scores.wisdom = (
        hero.ability_scores.charisma
    ) = 30
    d.campaign["characters"]["roster"][0]["ability_scores"] = (
        hero.ability_scores.to_dict()
    )
    d.action("battle", "control", "hero", enemy, sid, distance_ft=5)
    condition = RITES[sid]["combat"]["condition_on_failure"]
    assert condition in d.actor(enemy).conditions
    for _ in range(2):
        advance_to(d, "battle", enemy)
        advance_to(d, "battle", "hero")
    assert condition not in d.actor(enemy).conditions
