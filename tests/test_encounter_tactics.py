import pytest
from test_build_policy import BUILD, manager


def current(m):
    state=m.get_mechanical_encounter("gate")["state"]
    return state["combatants"][state["current_turn_index"]]["character_id"], state["current_round"]


def test_waves_and_exit(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    guards=[m.generate_named_npc(str(i),level=2)["id"] for i in range(3)]
    m.start_regional_encounter("gate",named_ids=guards[:1])
    first=current(m)
    def join(key,who,anchor,access=True):
        return m.encounter_tactic("gate",key,who,"join",reason="Bell",adjacent_to=anchor,accessible=access)
    with pytest.raises(ValueError):join("bad",guards[1],guards[2])
    with pytest.raises(ValueError):join("blocked",guards[1],pc,False)
    rounds={}
    for who in guards[1:]:
        rounds[who]=join(who,who,guards[0])["first_round"]
        assert join(who,who,guards[0])["already_applied"]
        with pytest.raises(ValueError):join("duplicate",who,pc)
        assert current(m)==first
    turns=[]
    while current(m)[1]<=2:
        actor,r=current(m)
        assert (actor,r) not in turns
        turns.append((actor,r))
        if actor==guards[0]:
            m.encounter_tactic("gate","depart",actor,"retreat",reason="Flees")
        else:
            m.advance_combat_turn("gate",str(len(turns)),actor_id=actor,round_no=r)
    assert all((who,r) in turns for who,r in rounds.items())
    assert (guards[0],2) not in turns
    for i,who in enumerate(guards[1:]):
        m.adjudicate_effect("hit"+str(i),who,"damage",amount=400,damage_type="force",
                            reason="Collapse",source="hazard",encounter_key="gate")
        e=m.get_mechanical_encounter("gate")
        assert e["state"]["status"]==("active" if i==0 else "completed")
    assert e["xp_award"]["total_xp"]==sum(e["actors"][i]["profile"]["estimated_xp"] for i in guards[1:])
    with pytest.raises(ValueError):
        m.claim_enemy_loot("gate",guards[0],accessible_remains=True)


def test_only_adjacent_room_can_send_reinforcement():
    from test_procedural_dungeon import campaign,EncounterDirector,DATA
    # Seed 1 puts guards in cells 2–4 on the main path.
    c,ids=campaign("aegyptus",5,2,1)
    director=EncounterDirector(c,DATA)
    service=director.dungeon()
    cells=service.generate("map",type_id="aegyptus_dungeon",size="large",player_ids=ids)["cells"]
    assert all(cells[n]["kind"]=="guard" for n in ("2","3","4"))
    service.enter("map")
    service.move("enter","2")
    service.fight("map")
    key=cells["2"]["encounter_key"]
    def join(room):
        actor=cells[room]["enemy_ids"][0]
        director.tactic(key,"arrival",actor,"join",adjacent_to=ids[0],accessible=True,reason="Alarm")
        return actor
    with pytest.raises(ValueError,match="adjacent"):join("4")
    actor=join("3")
    after=service.sheet("map")["cells"]
    assert actor in after["2"]["enemy_ids"] and actor not in after["3"]["enemy_ids"]
    assert director.actor(actor).profile["dungeon_cell"]=="2"
    assert sum(row["estimated_xp"] for row in after.values())==sum(row["estimated_xp"] for row in cells.values())
    assert actor in director.inspect(key)["enemy_ids"]


def lane(m,*,surprise=False,cover=None):
    pc=m.create_character(**BUILD)["character_id"]
    guard=m.generate_named_npc("gatekeeper",level=3)["id"]
    m.start_regional_encounter("gate",named_ids=[guard])
    a=current(m)[0]
    b=guard if pc==a else pc
    def act(key,action,**options):
        return m.encounter_tactic("gate",key,current(m)[0],action,reason="Pursuit",**options)
    act("setup","deploy",positions={a:30,b:35},difficult=[25,20],cover=cover,surprised=[b] if surprise else [])
    return a,b,act


def advance(m):
    actor,r=current(m)
    return m.advance_combat_turn("gate",f"{actor}:{r}",actor_id=actor,round_no=r)


def test_surprise_terrain_and_dash(manager):
    m=manager
    a,b,act=lane(m,surprise=True)
    with pytest.raises(ValueError):act("far","move",destination=0)
    with pytest.raises(ValueError):act("bad","move",destination=7)
    act("sprint","dash")
    r=act("go","move",destination=0)
    assert "reaction" not in r and r["cost_ft"]==40 and r["remaining_ft"]==20
    assert act("go","move",destination=0)["already_applied"]
    with pytest.raises(ValueError):act("again","dodge")
    advance(m)
    with pytest.raises(ValueError):act("ambushed","move",destination=30)
    with pytest.raises(ValueError):m.resolve_combat_action("gate","hit",b,a,"unarmed",distance_ft=5)
    advance(m)
    assert not m.get_mechanical_encounter("gate")["battlefield"]["surprised"]
    advance(m)
    act("chase","dash")
    assert act("catch","move",destination=5)["cost_ft"]==40


@pytest.mark.parametrize("safe",[True,False])
def test_exposed_exit_and_disengage(manager,safe):
    m=manager
    a,b,act=lane(m)
    if safe:act("protect","disengage")
    result=act("leave","move",destination=25)
    assert ("reaction" in result)==(not safe)
    if not safe:
        assert result["reaction"]["request"]["actor_id"]==b
        assert result["reaction"]["request"]["reaction"]
    assert act("leave","move",destination=25)["already_applied"]
    act("return","move",destination=30)
    assert "reaction" not in act("leave2","move",destination=25)
    advance(m)
    act("normal-action","dash")


def test_cover_range_and_dodge(manager):
    m=manager
    a,b,act=lane(m,cover={"30":"half"})
    act("evade","dodge")
    advance(m)
    with pytest.raises(ValueError):m.resolve_combat_action("gate","fake",b,a,"unarmed",distance_ft=0)
    r=m.resolve_combat_action("gate","strike",b,a,"unarmed",distance_ft=5)
    assert r["rolls"]["tactics"]==dict(cover=2,dodge=True,help=False)
    advance(m)
    assert not m.get_mechanical_encounter("gate")["battlefield"]["dodge"]


def test_contested_maneuvers(manager):
    m=manager
    a,b,act=lane(m)
    with pytest.raises(ValueError):act("self","grapple",target_id=a)
    with pytest.raises(ValueError):act("enemy","help",target_id=b)
    for i in range(20):
        r=act(str(i),"grapple",target_id=b)
        advance(m)
        if r["success"]:break
        advance(m)
    assert r["success"]
    with pytest.raises(ValueError):act("bound","move",destination=40)
    r=act("break","escape",target_id=a)
    assert r["success"]==(r["roll"]>r["opposed"])
    advance(m)
    result=act("push","shove",target_id=b)
    if result["success"]:
        assert result["position"]==40
        assert not m.get_mechanical_encounter("gate")["battlefield"]["grapples"]


def test_help_once(manager):
    m=manager
    pcs=[m.create_character(**dict(BUILD,character_name=n))["character_id"] for n in ("Titus","Hori")]
    guard=m.generate_named_npc("gatekeeper",level=3)["id"]
    m.start_regional_encounter("gate",player_ids=pcs,named_ids=[guard])
    def act(key,action,**opts):
        return m.encounter_tactic("gate",key,current(m)[0],action,reason="Rescue",**opts)
    act("setup","deploy",positions={pcs[0]:30,pcs[1]:30,guard:35})
    if current(m)[0]==guard:advance(m)
    ally=next(x for x in pcs if x!=current(m)[0])
    act("aid","help",target_id=ally)
    advance(m)
    if current(m)[0]==guard:advance(m)
    r=m.resolve_combat_action("gate","strike",ally,guard,"pugio",distance_ft=5)
    assert r["rolls"]["tactics"]["help"] and not m.get_mechanical_encounter("gate")["battlefield"]["help"]


def test_concentration_on_recurring_damage_and_replay(manager):
    m=manager
    pc=m.create_character(**dict(BUILD,character_level=12,character_subclass="circle_of_the_moon"))["character_id"]
    guard=m.generate_named_npc("watch",level=5)["id"]
    m.start_regional_encounter("gate",named_ids=[guard])
    if current(m)[0]!=pc:advance(m)
    opts=dict(reason="Established rite",amount=1,damage_type="fire",rounds=4,target_id=guard,slot_level=1)
    m.encounter_tactic("gate","flame",pc,"concentrate",**opts)
    with pytest.raises(ValueError):m.encounter_tactic("gate","second",pc,"concentrate",**opts)
    m.encounter_tactic("gate","venom",pc,"recurring_hazard",reason="Poisoned spear",
                       target_id=pc,amount=60,damage_type="poison",rounds=1)
    _,r=current(m)
    turn=advance(m)
    assert turn["ticks"][0]["concentration"]["expired"]==["flame"]
    assert turn["ticks"][0]["concentration"]["dc"]==30
    assert not m.get_mechanical_encounter("gate")["ongoing"]
    after=m.get_mechanical_actor(pc)["hp_current"]
    assert after>0
    assert m.advance_combat_turn("gate",f"{pc}:{r}",actor_id=pc,round_no=r)["already_applied"]
    assert m.get_mechanical_actor(pc)["hp_current"]==after
    assert not advance(m).get("ticks")


def test_recurring_defense_expiry_and_victory():
    from test_procedural_dungeon import campaign,EncounterDirector,DATA
    c,ids=campaign("aegyptus",5,1,3)
    d=EncounterDirector(c,DATA)
    guard=d.named("gatekeeper",level=3)["id"]
    d.actors[guard].update(immunities=["poison"],resistances=["fire"])
    d.start("gate",named_ids=[guard])
    def advance_actor():
        s=d.encounters["gate"]["state"]
        a=s["combatants"][s["current_turn_index"]]["character_id"]
        return d.advance("gate",f"{a}:{s['current_round']}",actor_id=a,round_no=s["current_round"])
    def hazard(key,kind,amount,rounds):
        d.tactic("gate",key,guard,"recurring_hazard",reason="Burning vapors",
                 target_id=guard,amount=amount,damage_type=kind,rounds=rounds)
    hazard("ash","fire",5,2)
    hazard("venom","poison",40,1)
    before=d.actor(guard).hp_current
    first=advance_actor()
    if not first.get("ticks"):first=advance_actor()
    assert [t["damage"] for t in first["ticks"]]==[2,0]
    assert d.actor(guard).hp_current==before-2
    advance_actor()
    assert len(advance_actor()["ticks"])==1
    assert not d.encounters["gate"]["ongoing"]
    hazard("collapse","force",400,2)
    advance_actor()
    last=advance_actor()
    assert last["state"]["status"]=="completed" and last["xp_award"]["total_xp"]>0
    assert not d.encounters["gate"]["ongoing"]


def test_surrender_and_morale(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    guard=m.generate_named_npc("watch",level=3)
    g=guard["id"]
    m.start_regional_encounter("gate",named_ids=[g])
    if current(m)[0]!=g:advance(m)
    def act(key,action):
        return m.encounter_tactic("gate",key,g,action,reason="Outmatched")
    with pytest.raises(ValueError):act("test","morale")
    m.adjudicate_effect("fall",g,"damage",source="hazard",amount=guard["hp_current"]-1,
                        reason="Falling stones",encounter_key="gate",damage_type="force")
    result=act("test","morale")
    assert act("test","morale")["already_applied"]
    if result["morale"]["success"]:
        with pytest.raises(ValueError):act("again","morale")
        result=act("yield","surrender")
    assert result["outcome"]=="surrender"
    assert result["xp_award"]["total_xp"]==guard["profile"]["estimated_xp"]
    assert m.get_mechanical_actor(g)["hp_current"]==1
    with pytest.raises(ValueError):m.start_regional_encounter("repeat",named_ids=[g])
    with pytest.raises(ValueError):m.claim_enemy_loot("gate",g,accessible_remains=True,recipient_id=pc)


def test_melee_capture_and_no_body_claim(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    e=m.start_regional_encounter("gate",creature_specs=[dict(creature_id="wolf",rank="typical")])
    wolf=e["enemy_ids"][0]
    hp=m.get_mechanical_actor(wolf)["hp_current"]
    m.adjudicate_effect("rocks",wolf,"damage",amount=hp-1,damage_type="force",source="hazard",
                        reason="Rockfall",encounter_key="gate")
    for i in range(30):
        if current(m)[0]==pc:
            result=m.resolve_combat_action("gate",str(i),pc,wolf,"pugio",distance_ft=5,nonlethal=True)
            if result["defeated"]:break
        advance(m)
    assert result["outcome"]=="capture" and result["xp_award"]["total_xp"]>0
    assert m.resolve_combat_action("gate",str(i),pc,wolf,"pugio",distance_ft=5,nonlethal=True)["already_applied"]
    target=m.get_mechanical_actor(wolf)
    assert target["is_stable"] and not target["is_dead"] and target["profile"]["captured_by"]==pc
    assert not m.get_mechanical_encounter("gate").get("defeated_loot")
    with pytest.raises(ValueError):m.claim_enemy_loot("gate",wolf,accessible_remains=True)


def test_friendly_duel_stops_without_victory_or_losing_the_practice_partner(manager):
    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    partner = m.generate_named_npc("keeper", class_id="pontifex", level=5)["id"]
    before = m.get_campaign_snapshot()["characters"]["roster"][0]["xp_tracker"]
    m.start_regional_encounter("practice", named_ids=[partner])
    stopped = m.finish_mechanical_encounter("practice")
    assert stopped["state"]["status"] != "active" and "xp_award" not in stopped
    assert m.get_campaign_snapshot()["characters"]["roster"][0]["xp_tracker"] == before
    with pytest.raises(ValueError):
        m.claim_enemy_loot("practice", partner, accessible_remains=True, recipient_id=pc)
    again = m.start_regional_encounter("rematch", named_ids=[partner])
    assert again["enemy_ids"] == [partner]


def test_compact_usage_is_limited_to_current_turn(manager):
    from dm_engine.agent_operations import compact

    m = manager
    a, b, act = lane(m, surprise=True)
    assert compact(m)["turn_usage"] == dict(action=None, bonus=None, weapon_limit=1)
    act("sprint", "dash")
    assert compact(m)["turn_usage"]["action"] == dict(mode="dash", count=1)
    advance(m)
    usage = compact(m)["turn_usage"]
    assert usage["action"] == usage["bonus"] == dict(mode="surprise", count=1)
    advance(m)
    assert compact(m)["turn_usage"]["action"] is None
    m.finish_mechanical_encounter("gate")
    assert "turn_usage" not in compact(m, encounter_key="gate")


def test_deployment_cannot_overwrite_bonus_action(manager):
    from copy import deepcopy
    from dm_engine.battlefield import deploy
    from dm_engine.combat import EncounterState

    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    guard = m.generate_named_npc("gatekeeper", level=3)["id"]
    encounter = m.start_regional_encounter("gate", named_ids=[guard])
    state = EncounterState.from_dict(encounter["state"])
    actor = state.current_combatant.character_id
    encounter["bonus_usage"] = {f"1:{actor}": {"mode": "single", "count": 1}}
    prior = deepcopy(encounter)
    with pytest.raises(ValueError, match="before the first action"):
        deploy(encounter, state, actor, {pc: 30, guard: 35}, [], {}, [actor])
    assert encounter == prior


def test_reaction_that_drops_mover_commits_before_any_new_position(manager):
    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    guard = m.generate_named_npc("watch", level=3, class_id="pontifex", race_id="aegyptii")["id"]
    m.update_character_hp(pc, 1, reason="Prior injury")
    from copy import deepcopy
    from dm_engine.encounter_director import EncounterDirector

    snapshot = m.get_campaign_snapshot()
    def interrupted(key):
        director = EncounterDirector(deepcopy(snapshot), m.dm_engine_dir / "data")
        state = director.start(key, named_ids=[guard])["state"]
        if state["combatants"][0]["character_id"] != pc:
            return False
        director.tactic(key, "lane", pc, "deploy", reason="Leave reach", positions={pc: 30, guard: 35})
        return director.tactic(key, "first", pc, "move", reason="Leave reach", destination=25).get("interrupted")

    encounter = next(key for i in range(150) if interrupted(key := f"shore-{i}"))
    m.start_regional_encounter(encounter, named_ids=[guard])

    def tactic(key, action, **kwargs):
        return m.encounter_tactic(encounter, key, pc, action, reason="Leave reach", **kwargs)

    tactic("lane", "deploy", positions={pc: 30, guard: 35})
    hit = tactic("first", "move", destination=25)
    assert hit["interrupted"] and hit["reaction"]["hp_after"] == 0
    m.enter_mode(m.active_campaign_id)
    assert tactic("first", "move", destination=25)["already_applied"]
    with pytest.raises(ValueError):
        tactic("second", "move", destination=20)
    saved = m.get_mechanical_encounter(encounter)
    assert saved["battlefield"]["positions"][pc] == 30
    assert not saved["battlefield"]["movement"]
    assert saved["battlefield"]["reactions"] == {guard: 1}
    assert len(saved["action_receipts"]) == 1
    assert saved["actors"][pc]["hp_current"] == 0


@pytest.mark.parametrize("condition", ["restrained", "stunned", "grapple"])
def test_dodge_ends_immediately_when_immobilized(manager, condition):
    m = manager
    defender, attacker, act = lane(m, cover={"30": "half"})
    for i in range(20):
        act(f"dodge-{i}", "dodge")
        advance(m)
        if condition != "grapple":
            m.adjudicate_effect("snare", defender, "condition", source="hazard",
                                reason="Trap", encounter_key="gate", condition=condition, rounds=2)
            break
        if act(f"hold-{i}", "grapple", target_id=defender)["success"]:
            break
        advance(m)
    else:
        pytest.fail("No successful grapple")
    e = m.get_mechanical_encounter("gate")
    assert defender not in e["battlefield"]["dodge"]
    assert e["battlefield"]["cover"]["30"] == "half"
    if condition != "grapple":
        hit = m.resolve_combat_action("gate", "hit", attacker, defender, "unarmed", distance_ft=5)
        assert hit["rolls"]["tactics"] == dict(cover=2, dodge=False, help=False)
    else:
        advance(m)
        act("escape-hold", "escape", target_id=attacker)
        assert defender not in m.get_mechanical_encounter("gate")["battlefield"]["dodge"]


@pytest.mark.parametrize("departing", ["helper", "ally", "neither"])
def test_help_does_not_outlive_participant_or_next_turn(manager, departing):
    m = manager
    pcs = [m.create_character(**dict(BUILD, character_name=n))["character_id"]
           for n in ("Titus", "Hori")]
    guard = m.generate_named_npc("watch", level=3)["id"]
    m.start_regional_encounter("gate", player_ids=pcs, named_ids=[guard])
    m.encounter_tactic("gate", "setup", current(m)[0], "deploy", reason="Watch",
                       positions={pcs[0]: 30, pcs[1]: 30, guard: 35})
    if current(m)[0] == guard:
        advance(m)
    helper = current(m)[0]
    ally = next(p for p in pcs if p != helper)
    m.encounter_tactic("gate", "aid", helper, "help", target_id=ally, reason="Feint")
    assert m.get_mechanical_encounter("gate")["battlefield"]["help"] == {ally: helper}
    if departing == "neither":
        for _ in range(3):
            advance(m)
        assert current(m)[0] == helper
    else:
        target = helper if departing == "helper" else ally
        m.adjudicate_effect("collapse", target, "damage", source="hazard", reason="Collapse",
                            encounter_key="gate", amount=100, damage_type="force")
    assert not m.get_mechanical_encounter("gate")["battlefield"]["help"]


def test_compact_effects_bounded_and_closed(manager):
    from dm_engine.agent_operations import compact

    m = manager
    lane(m)
    actor, _ = current(m)
    assert compact(m)["ongoing"] == {}
    for i in reversed(range(9)):
        m.encounter_tactic("gate", f"reed-{i}", actor, "recurring_hazard", target_id=actor,
                           amount=1, damage_type="fire", rounds=1, reason="Private reason")
    row = compact(m)
    assert row["ongoing_more"] and list(row["ongoing"]) == [f"reed-{i}" for i in range(8)]
    assert "Private reason" not in str(row)
    advance(m)
    assert not compact(m)["ongoing_more"]
    m.finish_mechanical_encounter("gate")
    assert "ongoing" not in compact(m, encounter_key="gate")
