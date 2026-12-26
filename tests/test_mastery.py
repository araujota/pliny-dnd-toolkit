"""Exercise every listed path benefit at the earliest permitted level."""

import json
import pytest
from test_build_policy import manager as manager
from test_class_systems import make, battle, pairs
from test_regional_combat import DATA, FACTORY
from dm_engine.campaign_checks import roll_check
from dm_engine.class_systems import options, use, effects
from dm_engine.encounter_director import EncounterDirector
from dm_engine.wild_shape import transform, tick
from dm_engine.rng import RNGService
from scripts.audit_level_progression import audit


@pytest.mark.parametrize("cls,sub", pairs)
def test_progression(cls, sub):
    rows = list(audit(cls, sub))
    assert len(rows) == 20 and rows[-1][8] == rows[-1][9]
    assert all(row[5] for row in rows)
    assert rows[-1][6]
    data = FACTORY.mastery["paths"][sub]
    titles = [
        (int(k.split("_")[1]), title)
        for k, vs in FACTORY.progression["subclass_definitions"][cls][sub].items()
        if k.endswith("_features")
        for title in vs
    ]
    assert titles == [(x["level"], x["title"]) for x in data]
    for level in set(threshold for threshold, _ in titles):
        d = make(cls, sub, level)
        info = options(d, "hero")
        for item in info["milestones"]:
            assert item["level"] <= level
            if "technique" in item:
                assert item["technique"] in info["techniques"]
            elif "action" in item:
                assert item["action"] in d.actor("hero").actions
            else:
                assert item["passive"]
        earlier = (
            make(
                cls,
                sub if level > FACTORY.subclass_unlock(cls, sub) else None,
                level - 1,
            )
            if level > 1
            else None
        )
        if earlier:
            assert all(
                x["level"] < level for x in options(earlier, "hero")["milestones"]
            )


@pytest.mark.parametrize("cls,sub", pairs)
def test_milestones(cls, sub):
    d = make(cls, sub, 20)
    for name, rule in options(d, "hero")["techniques"].items():
        if not rule.get("rule"):
            continue
        level = rule["minimum_level"]
        early = make(
            cls, sub if level >= FACTORY.subclass_unlock(cls, sub) else None, level
        )
        op = rule["effect"]
        a = early.actor("hero")
        kw = {}
        if op == "heal":
            a.hp_current = 1
        if op in ("cleanse", "escape"):
            kw["choice"] = "poisoned" if op == "cleanse" else "prone"
            a.conditions[kw["choice"]] = {}
        if op in ("slot", "steal"):
            a.spell_slots[1] = (0, a.spell_slots[1][1])
            kw["choice"] = 1
        early._save_actor(a)
        if rule["target"] == "enemy":
            enemy = battle(early)
            kw.update(encounter_key="fight", target_id=enemy, distance_ft=5)
            if op == "steal":
                t = early.actor(enemy)
                t.spell_slots = {1: (1, 1)}
                early._save_actor(t)
        result = use(early, "feature", "hero", name, **kw)
        after = EncounterDirector(json.loads(json.dumps(early.campaign)), DATA)
        assert use(after, "feature", "hero", name, **kw)["already_applied"]
        assert options(after, "hero")["remaining"] == result["remaining"]
        if op == "heal":
            assert after.actor("hero").hp_current > 1
        elif op in ("cleanse", "escape"):
            assert not after.actor("hero").conditions
        elif op in ("slot", "steal"):
            assert after.actor("hero").spell_slots[1][0] == 1
            if op == "steal":
                assert after.actor(enemy).spell_slots[1][0] == 0
        elif op == "blast":
            assert "save" in result["attack"]["rolls"]
        else:
            owner = kw["target_id"] if op == "penalty" else "hero"
            assert effects(after.gs, owner)[op]["value"] > 0
            tick(after.campaign, 600)
            assert op not in effects(after.gs, owner)


def test_training():
    d = make("miles", "champion", 7)

    def select(k, choice):
        return use(d, k, "hero", "train", choice=choice)

    ac = d.actor("hero").ac
    select("one", dict(style="scutum"))
    assert select("one", dict(style="scutum"))["already_applied"]
    with pytest.raises(ValueError):
        select("wrong", dict(second_style="scutum"))
    select("two", dict(second_style="gladius"))
    assert d.actor("hero").ac == ac + 1
    assert any(x.get("style_damage") == 1 for x in d.actor("hero").actions.values())
    with pytest.raises(ValueError):
        select("replace", dict(style="cursus"))
    with pytest.raises(ValueError):
        select("early", dict(specialty="mobility"))

    def check():
        return roll_check(
            d,
            RNGService(1),
            "x",
            d.actor("hero"),
            "strength",
            "athletics",
            False,
            False,
            False,
            10,
        )

    before = check()
    select("skill", dict(discipline="athletics"))
    assert check()["total"] > before["total"]
    d = make("pontifex", None, 1)
    select("faith", dict(subclass="life_domain"))
    assert d.actor("hero").subclass_id == "life_domain"
    with pytest.raises(ValueError):
        select("swap", dict(subclass="light_domain"))


@pytest.mark.parametrize("level", [9, 10, 14, 20])
def test_moon(level):
    d = make("augeo", "circle_of_the_moon", level)
    if level < 10:
        with pytest.raises(ValueError):
            transform(d, "shift", "hero", "wolf", None, "fire")
        return
    transform(d, "shift", "hero", "wolf", None, "fire")
    a = d.actor("hero")
    assert "fire" in a.resistances and a.hp_current == a.hp_max
    assert any(x.get("damage_type") == "fire" for x in a.actions.values())
    if level >= 14:
        assert any(x.get("aspect_damage") == 2 for x in a.actions.values())
    transform(d, "revert", "hero", None, None)
    assert "fire" not in d.actor("hero").resistances


def test_palm_and_control_budget():
    d = make("monachus", "path_of_the_open_hand", 17)
    use(d, "palm", "hero", "l17_quivering_palm")
    foe = battle(d)
    target = d.actor(foe)
    target.ac = 1
    d._save_actor(target)
    receipt = d.action("fight", "one", "hero", foe, "unarmed", distance_ft=5)
    assert "palm_save" in receipt["rolls"]
    assert "palm" not in effects(d.gs, "hero")
    d = make("monachus", "path_of_the_open_hand", 17)
    use(d, "palm", "hero", "l17_quivering_palm")
    use(d, "stun", "hero", "stunning_strike")
    assert "palm" not in effects(d.gs, "hero")
    with pytest.raises(ValueError):
        use(d, "again", "hero", "stunning_strike")
    tick(d.campaign, 3)
    assert not options(d, "hero")["techniques"]["stunning_strike"]["blocks"]


def test_earned_styles_persist_and_do_not_stack():
    d = make("miles", "champion", 20)
    speed = d.actor("hero").speed
    use(d, "train", "hero", "train", choice={"specialty": "mobility"})
    assert d.actor("hero").speed == speed + 5
    d = EncounterDirector(json.loads(json.dumps(d.campaign)), DATA)
    assert d.actor("hero").speed == speed + 5
    use(d, "style", "hero", "train", choice={"style": "sagitta"})
    d._pc("hero")["equipment"] = ["work_italia_ranged"]
    assert d.actor("hero").actions["work_italia_ranged"]["proficiency_bonus"] == 7


def test_level20_surge_limit():
    d = make("miles", "battle_master", 20)
    for n in range(3):
        e = d.start(
            str(n), creature_specs=[dict(creature_id="bear")], allow_nonhostile=True
        )
        from test_regional_combat import advance_to

        advance_to(d, str(n), "hero")
        d.action(str(n), "one", "hero", e["enemy_ids"][0], "unarmed", distance_ft=5)
        if n < 2:
            use(d, str(n), "hero", "action_surge", encounter_key=str(n))
        else:
            with pytest.raises(ValueError):
                use(d, "third", "hero", "action_surge", encounter_key=str(n))
        d.finish(str(n))
    tick(d.campaign, 600, ["hero"])
    assert options(d, "hero")["techniques"]["action_surge"]["uses_left"] == 2


@pytest.mark.parametrize(
    "cls,sub,sid",
    [
        *[
            ("artifex", s, "shoulders_of_atlas")
            for s in ("battle_smith", "armorer", "alchemist")
        ],
        *[
            ("sagittarius", s, "appeal_of_the_fugitive")
            for s in ("hunter", "beast_master", "fm")
        ],
        ("custos", "arcane_trickster", "unbroken_filament"),
        ("sagittarius", "hunter", "bough_without_ground"),
    ],
)
def test_upper_slot_cast(cls, sub, sid):
    from test_regional_magic import caster
    from dm_engine.regional_magic import cast

    d, scene = caster(sid)
    d._pc("hero").update(character_class=cls, character_subclass=sub, spells=[sid])
    tier = d.world.lookup("spell", sid)["level"]
    before = d.actor("hero").spell_slots[tier][0]
    args = ("cast", "hero", sid, scene, "fight" if d.encounters else None)
    cast(d, *args)
    assert cast(d, *args)["already_applied"]
    assert d.actor("hero").spell_slots[tier][0] == before - 1


def test_training_round_trip_and_rollback(manager):  # noqa: F811  pytest fixture
    from test_build_policy import BUILD

    m = manager
    pc = m.create_character(
        **dict(BUILD, character_level=20, character_subclass="circle_of_the_lands")
    )["character_id"]
    assert "discipline" in m.class_options(pc, view="decisions")["decisions"]
    assert "exercitatio" not in m.class_options(pc, view="ready")["techniques"]
    choice = dict(discipline="nature")
    m.use_class_feature("study", pc, "train", choice=choice)
    assert m.export_character(pc)["sheet"]["training"] == choice
    assert "exercitatio" in m.class_options(pc, view="ready")["techniques"]
    assert (
        m.class_options(pc, technique="exercitatio")["techniques"]["exercitatio"]["die"]
        == "1d12"
    )
    choice["discipline"] = "animal_handling"
    with pytest.raises(ValueError):
        m.use_class_feature("study", pc, "train", choice=choice)
    assert m.class_options(pc)["training"] == dict(discipline="nature")


def test_plot_and_compounding_limits():
    d = make("colonus", "farmer", 20)
    r = use(d, "seed", "hero", "lay_plot")
    assert r["plot"]["ready_hour"] == 75 * 24
    d.gs["elapsed_hours"] = 75 * 24
    assert use(d, "reap", "hero", "gather_yield")["rations"] == 14
    d = make("mercator", "merchant", 20)
    assert 20 < use(d, "premium", "hero", "broker")["effect"]["value"] <= 26
    d = make("augur", "chaldean_omen", 20)
    assert use(d, "read", "hero", "l20_voice_of_fate")["effect"]["value"] >= 16


@pytest.mark.parametrize(
    "cls,path,level,sid,tier",
    [
        ("auctor_bardus", "college_of_lore", 13, "name_a_second_home", 7),
        ("augur", "egyptian_decan", 15, "heart_on_the_scale", 8),
    ],
)
def test_higher_ritual_slot(cls, path, level, sid, tier):
    from test_regional_magic import caster
    from dm_engine.regional_magic import cast, status

    d, scene = caster(sid)
    d._pc("hero").update(
        character_class=cls,
        character_subclass=path,
        character_level=level,
        spells=[sid],
    )
    scene["slot_tier"] = tier
    before = d.actor("hero").spell_slots
    assert tier in status(d, "hero")["spells"][sid]["available_tiers"]
    with pytest.raises(ValueError):
        cast(d, "bad", "hero", sid, dict(scene, slot_tier=1))
    result = cast(d, "higher", "hero", sid, scene)
    assert result["slot_tier"] == tier
    assert cast(d, "higher", "hero", sid, scene)["already_applied"]
    assert d.actor("hero").spell_slots[tier][0] == before[tier][0] - 1
    assert d.actor("hero").spell_slots[tier - 1] == before[tier - 1]
