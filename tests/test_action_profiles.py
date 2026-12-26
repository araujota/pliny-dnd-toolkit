import json
import pytest
from dm_engine.action_profiles import boundary, initialize, select, expend
from dm_engine.combat import EncounterState, CombatantState
from dm_engine.encounter_director import EncounterDirector
from dm_engine.rng import RNGService
from test_regional_combat import WORLD, DATA, new_campaign


def test_count_twenty_loses_ties_and_points_refresh_after_interrupt():
    state = EncounterState("test","campaign",combatants=[
        CombatantState("a",18,2), CombatantState("b",17), CombatantState("boss",12)])
    p = initialize(WORLD.lookup("creature","sphinx_of_giza")["action_profile"],0)
    state.profiles["boss"]=p
    rng=RNGService(42)
    boundary(state,rng)
    assert not p["lair_window"]
    state.current_turn_index=1
    boundary(state,rng,"a",1)
    assert select(state,"boss","legendary",2)["cost"]==2
    with pytest.raises(ValueError):
        select(state,"boss","legendary",0)
    assert select(state,"boss","lair",0)["window"]==1
    state.current_turn_index=2
    boundary(state,rng,"b",1)
    assert p["points"]==3 and not p["lair_window"]
    with pytest.raises(ValueError,match="Insufficient"):
        select(state,"boss","legendary",2)
    select(state,"boss","legendary",1)
    assert p["points"]==3


def test_recharge_is_deterministic_and_rest_does_not_reset_on_turn():
    state=EncounterState("test","campaign",combatants=[CombatantState("boss",12)])
    p=initialize(WORLD.lookup("creature","serpent_of_tiamat")["action_profile"],7)
    state.profiles["boss"]=p
    assert not p["regional_effect"]
    expend(p,"chaotic_breath")
    expend(p,"shape_reality")
    with pytest.raises(ValueError):
        expend(p,"chaotic_breath")
    for turn in range(2,30):
        state.current_round=turn
        saved=EncounterState.from_dict(state.to_dict())
        for snapshot in (state,saved):
            boundary(snapshot,RNGService(17),"boss",turn-1)
        assert state.profiles==saved.profiles
        if p["rolls"]["chaotic_breath"]["roll"]>=5:
            break
        assert "chaotic_breath" in p["spent"]
    assert p["spent"]==["shape_reality"]


def test_chimera_lair_through_persistent_loot():
    d=EncounterDirector(new_campaign("asia_minor",20),DATA)
    cid="chimera_of_lycia"
    e=d.start("hunt",creature_specs=[dict(creature_id=cid)],action_profiles=True,lair_miles={cid:0})
    boss=e["enemy_ids"][0]
    used=False
    breathed=False
    for i in range(150):
        d=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA)
        state=d.inspect("hunt")["state"]
        if state["status"]=="completed":
            break
        p=state["profiles"][boss]
        assert "volcanic heat" in p["regional_effect"]
        if p["lair_window"] and not used:
            args=("hunt","eruption",boss,"lair",0)
            assert d.profile_option(*args)["requires_dm_adjudication"]
            assert d.profile_option(*args)["already_applied"]
            used=True
        actor=state["combatants"][state["current_turn_index"]]["character_id"]
        if actor==boss and not breathed:
            d.action("hunt","breath",boss,"hero","fire_breath",distance_ft=5)
            assert "fire_breath" in d.inspect("hunt")["state"]["profiles"][boss]["spent"]
            breathed=True
        if actor=="hero":
            d.action("hunt",str(i),actor,boss,"gladius",distance_ft=5)
            if d.inspect("hunt")["state"]["status"]=="completed":
                break
        d.advance("hunt",str(i),actor_id=actor,round_no=state["current_round"])
    assert used and breathed
    assert not d.enemy_loot("hunt",boss,"hero",accessible_remains=True)["already_claimed"]
    resumed=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA)
    assert resumed.enemy_loot("hunt",boss,"hero",accessible_remains=True)["already_claimed"]
