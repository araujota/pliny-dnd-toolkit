import json
import pytest
from test_build_policy import BUILD

from test_regional_combat import DATA, FACTORY, new_campaign, advance_to
from dm_engine.class_systems import options, use, PATHS, effects
from dm_engine.encounter_director import EncounterDirector
from dm_engine.campaign_checks import roll_check
from dm_engine.rng import RNGService
from dm_engine.wild_shape import tick

pytest_plugins = ("test_build_policy", "test_agent_skill_contract")

pairs = [
    (c, s)
    for c, subs in FACTORY.progression["subclass_definitions"].items()
    for s in subs
]


def make(cls, sub, level=12):
    c = new_campaign(level=level)
    c["characters"]["roster"][0].update(character_class=cls, character_subclass=sub)
    d = EncounterDirector(c, DATA)
    d._save_actor(d.actor("hero"))
    return d


def battle(d):
    e = d.start(
        "fight", creature_specs=[dict(creature_id="bear")], allow_nonhostile=True
    )
    advance_to(d, "fight", "hero")
    return e["enemy_ids"][0]


@pytest.mark.parametrize("cls,sub", pairs)
def test_path(cls, sub):
    d = make(cls, sub)
    info = options(d, "hero")
    if sub not in PATHS:
        assert cls in ("artifex", "alchemist") and info["workshop"]
        return
    assert set(PATHS[sub]) <= info["techniques"].keys()
    for name, r in PATHS[sub].items():
        d = make(cls, sub)
        kw = {}
        op = r["effect"]
        if op == "rage":
            battle(d)
            kw["encounter_key"] = "fight"
        if r["target"] == "enemy" and op != "companion":
            kw.update(target_id=battle(d), encounter_key="fight", distance_ft=5)
        if op == "beast":
            kw["choice"] = info["beasts"][0]
        if op == "bond":
            kw["choice"] = next(
                k
                for k, v in d.actor("hero").actions.items()
                if v["source"] == "weapon" and k != "unarmed"
            )
        if op == "slot":
            a = d.actor("hero")
            left, total = a.spell_slots[1]
            a.spell_slots[1] = (left - 1, total)
            d._save_actor(a)
            kw["choice"] = 1
        if op == "shape_heal":
            from dm_engine.wild_shape import transform

            transform(d, "shift", "hero", "wolf", None)
        if op in ("heal", "shape_heal"):
            a = d.actor("hero")
            a.hp_current = 1
            d._save_actor(a)
        if op in ("companion", "protect"):
            if sub == "beast_master":
                use(d, "init", "hero", "bond_beast", choice=info["beasts"][0])
            else:
                use(d, "init", "hero", "build_defender")
        if op == "companion":
            kw.update(target_id=battle(d), encounter_key="fight", distance_ft=5)
        receipt = use(d, "x", "hero", name, **kw)
        assert receipt["remaining"] < info["remaining"]
        after = EncounterDirector(json.loads(json.dumps(d.campaign)), DATA)
        assert use(after, "x", "hero", name, **kw)["already_applied"]
        assert options(after, "hero")["remaining"] == receipt["remaining"]
        if op in ("heal", "shape_heal"):
            assert after.actor("hero").hp_current > 1
        elif op == "slot":
            assert after.actor("hero").spell_slots[1][0] == total
        elif op in ("steel", "beast"):
            assert options(after, "hero")["companion"]["kind"] == op
        elif op == "companion":
            assert "attack" in receipt["attack"]["rolls"]
            assert options(after, "hero")["companion"]["commands"] == 1
            after.action(
                "fight", "owner", "hero", kw["target_id"], "unarmed", distance_ft=5
            )
        else:
            assert receipt["effect"]["value"] > 0


def check(d, skill="stealth"):
    return roll_check(
        d,
        RNGService(79),
        "check",
        d.actor("hero"),
        "dexterity",
        skill,
        False,
        False,
        False,
        15,
    )


def test_skill_and_rest():
    d = make("custos", "thief")
    before = check(d, "acrobatics")
    result = use(d, "1", "hero", "fast_hands")
    check(d)
    assert check(d, "acrobatics")["total"] == before["total"] + result["roll"]
    assert check(d, "acrobatics") == before
    with pytest.raises(ValueError):
        use(d, "1", "hero", "cunning_hide")
    for i in range(result["remaining"]):
        use(d, f"next{i}", "hero", "fast_hands")
    with pytest.raises(ValueError):
        use(d, "more", "hero", "fast_hands")
    tick(d.campaign, 4800)
    assert options(d, "hero")["remaining"] == 0
    tick(d.campaign, 600, ["hero"])
    assert options(d, "hero")["remaining"] == 4


def test_portent():
    d = make("rerum_investigator", "school_of_divination")
    r = use(d, "p", "hero", "portent")
    assert check(d)["kept"] == r["roll"]
    assert "techniques" not in check(d)
    tick(d.campaign, 600, ["hero"])
    assert options(d, "hero")["remaining"] == 3
    tick(d.campaign, 4800, ["hero"])
    assert options(d, "hero")["remaining"] == 4


def test_combat():
    d = make("miles", "battle_master")
    foe = battle(d)
    with pytest.raises(ValueError):
        use(d, "a", "hero", "precision_attack")
    r = use(d, "a", "hero", "precision_attack", encounter_key="fight")
    with pytest.raises(ValueError):
        use(d, "b", "hero", "precision_attack", encounter_key="fight")
    hit = d.action("fight", "strike", "hero", foe, "unarmed", distance_ft=5)
    assert (
        "action spent" in options(d, "hero")["techniques"]["precision_attack"]["blocks"]
    )
    assert hit["rolls"]["techniques"]["precision_attack"] == r["roll"]
    assert not effects(d.gs, "hero")


def test_manager(manager):
    build = dict(
        BUILD,
        character_class="monachus",
        character_level=3,
        character_subclass="path_of_the_open_hand",
        spells=[],
    )
    build.pop("patron_id")
    uid = manager.create_character(**build)["character_id"]
    assert manager.class_options(uid)["remaining"] == 3
    manager.use_class_feature("first", uid, "patient_defense")
    assert manager.class_options(uid)["remaining"] == 2
    with pytest.raises(ValueError):
        manager.use_class_feature("other", uid, "portent")
    assert manager.class_options(uid)["remaining"] == 2


def test_plot():
    from dm_engine.routes import advance

    d = make("colonus", "farmer")
    use(d, "plant", "hero", "lay_plot")
    with pytest.raises(ValueError):
        use(d, "again", "hero", "lay_plot")
    with pytest.raises(ValueError):
        use(d, "early", "hero", "gather_yield")
    advance(d.gs, 75 * 24)
    d.region = "aegyptus"
    with pytest.raises(ValueError):
        use(d, "away", "hero", "gather_yield")
    d.region = "italia"
    result = use(d, "ripe", "hero", "gather_yield")
    assert result["rations"] == 9
    assert use(d, "ripe", "hero", "gather_yield")["already_applied"]
    assert (
        sum(
            i["quantity"]
            for i in d.actor("hero").inventory
            if i["item_id"] == "rations"
        )
        == 9
    )
    assert not options(d, "hero")["local_plot"]


def test_broker(manager):
    build = dict(
        BUILD,
        character_class="mercator",
        character_level=3,
        character_subclass="merchant",
        spells=[],
        wealth={
            "coins": {"sestertius": 100},
            "gems": [],
            "trade_goods": [dict(item_id="wine", quantity=2, value_cp=200)],
        },
    )
    build.pop("patron_id")
    uid = manager.create_character(**build)["character_id"]
    receipt = manager.use_class_feature("broker", uid, "broker")
    with pytest.raises(ValueError):
        manager.sell_asset("trade_goods", "oil", character_id=uid)
    assert (
        manager.sell_asset("trade_goods", "wine", character_id=uid)["received_cp"]
        == 110 + receipt["roll"]
    )
    assert (
        manager.sell_asset("trade_goods", "wine", character_id=uid)["received_cp"]
        == 100
    )


def test_surge():
    d = make("miles", "champion", 3)
    foe = battle(d)

    def punch(key):
        return d.action("fight", key, "hero", foe, "unarmed", distance_ft=5)

    punch("first")
    with pytest.raises(ValueError):
        punch("early")
    use(d, "extra", "hero", "action_surge", encounter_key="fight")
    punch("second")
    with pytest.raises(ValueError):
        punch("third")


def test_augury_and_eligibility():
    d = make("augur", "egyptian_decan", 3)
    d.gs["game_time"] = dict(day_of_week="Monday", hour=1)
    assert options(d, "hero")["planet"] == "Moon"
    r = use(d, "decan", "hero", "decan")
    assert r["effect"]["value"] == r["roll"] + 1
    with pytest.raises(ValueError):
        use(d, "other", "hero", "horoscope")
    d = make("rerum_investigator", "school_of_abjuration", 2)
    with pytest.raises(ValueError):
        use(d, "locked", "hero", "projected_ward")


def test_rage_ward_and_mark():
    from dm_engine.class_systems import adjust

    d = make("auctor", "totem_warrior")
    ward = use(d, "ward", "hero", "totem_spirit")["effect"]["value"]
    foe = battle(d)
    use(d, "rage", "hero", "rage", encounter_key="fight")

    def incoming(n):
        return adjust(
            d.gs, "fight", "hero", foe, "bite", {}, "defend", {}, 5, "piercing", n
        )

    assert incoming(4) == 0
    assert incoming(ward * 2) == 2
    assert incoming(10) == 5
    tick(d.campaign, 10)
    assert incoming(10) == 10
    d = make("sagittarius", "hunter")
    foe = battle(d)
    r = use(
        d,
        "hunt",
        "hero",
        "hunters_mark",
        target_id=foe,
        encounter_key="fight",
        distance_ft=5,
    )

    def hit(uid):
        return adjust(
            d.gs, "fight", "hero", uid, "arrow", dict(source="weapon"), "hit", {}, 30
        )

    assert hit("other") == 0
    assert hit(foe) == hit(foe) == r["roll"]


def test_technique_bridge(agent):
    call, _ = agent
    cid = call(
        "create",
        dict(
            campaign_name="Class exercises", starting_region="aegyptus", master_seed=79
        ),
    )["campaign_id"]
    build = dict(
        BUILD,
        character_class="auctor_bardus",
        character_level=3,
        character_subclass="college_of_valor",
        spells=[],
    )
    build.pop("patron_id")
    pc = call(
        "turn",
        dict(
            turn_key="create",
            expected_revision=0,
            operations=[dict(method="create_character", kwargs=build)],
        ),
        cid,
    )["result"]["results"][0]["character_id"]

    def read():
        return call("read", dict(method="class_options", args=[pc]), cid)["result"]

    before = read()
    spend = dict(method="use_class_feature", args=["song", pc, "inspire"])
    call(
        "turn",
        dict(
            turn_key="rollback",
            expected_revision=1,
            operations=[
                spend,
                dict(method="use_class_feature", args=["bad", pc, "rage"]),
            ],
        ),
        cid,
        success=False,
    )
    assert read() == before
    body = dict(turn_key="sing", expected_revision=1, operations=[spend])
    call("turn", body, cid)
    assert call("turn", body, cid)["result"]["already_applied"]
    assert read()["remaining"] == before["remaining"] - 1


def test_stun_and_save():
    d = make("monachus", "path_of_the_open_hand")
    foe = battle(d)
    use(d, "stun", "hero", "stunning_strike", encounter_key="fight")
    for i in range(2):
        r = d.action("fight", str(i), "hero", foe, "unarmed", distance_ft=5)
        if "stun_save" in r["rolls"]:
            break
    assert "stun_save" in r["rolls"]
    assert "stun" not in effects(d.gs, "hero")
    d = make("miles", "battle_master")
    value = use(d, "resist", "hero", "indomitable")["roll"]

    def save():
        return roll_check(
            d,
            RNGService(79),
            "save",
            d.actor("hero"),
            "constitution",
            None,
            True,
            False,
            False,
            10,
        )

    assert save()["total"] == save()["total"] + value


def test_all_beast_regions():
    d = make("sagittarius", "beast_master")
    for region in d.world.ids("region"):
        d.region = region
        assert options(d, "hero")["beasts"]


def test_no_unauthorized_companion():
    d = make("sagittarius", "beast_master")
    with pytest.raises(ValueError):
        use(d, "x", "hero", "bond_beast", choice="dragon")
    foe = battle(d)
    with pytest.raises(ValueError):
        use(
            d,
            "attack",
            "hero",
            "command_bite",
            target_id=foe,
            encounter_key="fight",
            distance_ft=5,
        )
    with pytest.raises(ValueError):
        use(
            d,
            "guard",
            "hero",
            "command_guard",
            target_id=foe,
            encounter_key="fight",
            distance_ft=5,
        )
    assert options(d, "hero")["remaining"] == 4
