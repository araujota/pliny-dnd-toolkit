from copy import deepcopy
from types import SimpleNamespace
import pytest
from test_agent_skill_contract import agent as agent
from test_build_policy import BUILD, ROOT
from test_class_systems import make, pairs
from dm_engine.muse import status_card
from dm_engine.wild_shape import transform


def fake(d):
    return SimpleNamespace(
        active_campaign=d.campaign, dm_engine_dir=ROOT, _refresh=lambda: None
    )


@pytest.mark.parametrize("cls,sub", pairs)
def test_all_paths(cls, sub):
    d = make(cls, sub, 20)
    row = d._pc("hero")
    row.update(
        character_name="<img src=x onerror=evil()>",
        secrets={"plot": "spy"},
        inventory=[dict(item_id="rations", quantity=3, notes="spy")],
    )
    before = deepcopy(d.campaign)
    private = status_card(fake(d), "hero", audience="owner")
    shared = status_card(fake(d), "hero", audience="party")
    assert "<img" not in private + shared and "spy" not in private + shared
    assert "&lt;img" in private and "×3" in private and "STR" in private
    assert "HP" in shared and "AC" in shared
    assert all(
        s not in shared
        for s in (
            "details",
            "Rations",
            "Inventory",
            "STR",
            "class",
            "Level",
            "Known spells",
            "Gladius",
            "XP",
        )
    )
    assert d.campaign == before


def test_unconscious_and_form():
    d = make("augeo", "circle_of_the_moon", 14)
    transform(d, "shift", "hero", "wolf", None, "fire")
    assert "Base HP" in status_card(fake(d), "hero", audience="owner")
    transform(d, "back", "hero", None, None)
    d._pc("hero").update(hp_current=0, death_save_failures=2)
    assert "2 failed" in status_card(fake(d), "hero", audience="owner", format="text")
    with pytest.raises(ValueError):
        status_card(fake(d), "hero", audience="unknown")
    with pytest.raises(ValueError):
        status_card(fake(d), "wolf", audience="owner")


def test_bridge(agent):  # noqa: F811
    call, _ = agent
    cid = call(
        "create",
        dict(campaign_name="Canopic", starting_region="aegyptus", master_seed=79),
    )["campaign_id"]

    def turn(rev, op):
        return call(
            "turn",
            dict(turn_key=f"post{rev}", expected_revision=rev, operations=[op]),
            cid,
        )["result"]["results"][0]

    pc = turn(
        0,
        dict(
            method="create_character",
            kwargs=dict(
                BUILD, character_level=3, character_subclass="circle_of_the_moon"
            ),
        ),
    )["character_id"]

    def read(audience):
        return call(
            "read",
            dict(
                method="status_card",
                args=[pc],
                kwargs=dict(audience=audience, format="text"),
            ),
            cid,
        )

    before = read("owner")
    assert before["revision"] == 1 and "Tier 1" in before["result"]
    turn(
        1,
        dict(
            method="update_character_hp",
            args=[pc, 3],
            kwargs=dict(reason="Synthetic test"),
        ),
    )
    assert "HP 3/" in read("party")["result"]
    assert "Pugio" in read("owner")["result"] and "Pugio" not in read("party")["result"]
    assert read("party")["revision"] == 2


def test_card_resources_and_pending_increase():
    from test_class_systems import battle
    from dm_engine.class_systems import use

    d = make("miles", "champion", 3)
    d._pc("hero")["xp_total"] = d.factory.progression["xp_thresholds"]["level_4"]
    battle(d)
    use(d, "rally", "hero", "rally", encounter_key="fight")
    card = status_card(fake(d), "hero", audience="owner")
    assert "2 ability points to assign" in card
    assert (
        "bonus spent" in card and "Discipline 1/2" in card and "Second wind 1/1" in card
    )
