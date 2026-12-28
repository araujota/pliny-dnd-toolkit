"""Contract and adversarial checks through the persisted Pliny encounter director."""
from copy import deepcopy
import json
import pytest

from scripts.audit_bestiary import audit, RANKS
from test_regional_combat import DATA, EncounterDirector, advance_to, new_campaign
from dm_engine import creature_combat as cc

CREATURES = json.loads((DATA/"world/natural_history.json").read_text())["creatures"]
APEX = [k for k,c in CREATURES.items() if c["encounter_profile"]["combat_traits"].get("part")]


def encounter(k, rank="typical", n=1, seed=79):
    region=CREATURES[k]["region_ids"][0]
    c=new_campaign("italia" if region=="all" else region,20,seed)
    roster=c["characters"]["roster"]
    roster[0].update(hp_max=4000,hp_current=4000)
    for j in range(1,n):
        roster.append(dict(deepcopy(roster[0]),character_id=f"p{j}"))
    d=EncounterDirector(c,DATA)
    row=d.start("trial",player_ids=[a["character_id"] for a in roster],
                creature_specs=[dict(creature_id=k,rank=rank)],allow_nonhostile=True,
                **({"action_profiles":True,"lair_miles":{k:0}} if k in APEX else {}))
    return d,row["enemy_ids"][0]


def test_gate_detects_cosmetic_clone_and_missing_mechanics():
    baseline=audit(CREATURES)
    assert not baseline["errors"]
    assert baseline==audit(dict(reversed(list(CREATURES.items()))))
    for name in (*RANKS,"tactics","raw_actions"):
        assert baseline["distinct"][name]==len(CREATURES)
    copy=deepcopy(CREATURES["column_pair"])
    copy.update(name="Different",name_en="Different")
    copy["actions"]={f"x{i}":dict(a,name="Novel",damage_dice="1d4",damage_type="acid")
                     for i,a in enumerate(copy["actions"].values())}
    for rank in RANKS:
        copy["encounter_profile"]["variants"][rank]["hp"]+=10
    errors=audit({**CREATURES,"pretender":copy})["errors"]
    assert any("duplicate tactics" in e and "pretender" in e for e in errors)
    bad=deepcopy(CREATURES)
    bad["column_pair"]["source_refs"]=[]
    bad["column_pair"]["encounter_profile"]["combat_traits"]["interrupts"]={}
    bad["boar"]["actions"]["tusk"]["impact"]="imaginary"
    errors=audit(bad)["errors"]
    for tag in ("missing source","unreachable legendary","undefined impact"):
        assert any(tag in e for e in errors)


@pytest.mark.parametrize("rank", RANKS)
def test_all_moves_all_ranks_persist_and_replay(rank):
    for k,creature in CREATURES.items():
        d,uid=encounter(k,rank,3)
        advance_to(d,"trial",uid)
        snap=json.dumps(d.campaign)
        for name,spec in d.actor(uid).actions.items():
            trial=EncounterDirector(json.loads(snap),DATA)
            feet=min(5,spec["range_ft"])
            kwargs={"distance_ft":feet}
            if spec.get("target_count",1)>1:
                kwargs.update(additional_targets={"p1":feet})
            args=("trial","swing",uid,"hero",name)
            receipt=trial.action(*args,**kwargs)
            if "additional_targets" in kwargs:
                assert "p1" in receipt["rolls"]["additional_targets"]
            old=json.loads(json.dumps(trial.campaign))
            restored=EncounterDirector(deepcopy(old),DATA)
            assert restored.action(*args,**kwargs)["already_applied"]
            assert restored.campaign==old, (k,name,rank)


@pytest.mark.parametrize("cid",APEX)
def test_breakable_part_counter_phase_save_and_replay(cid):
    d,uid=encounter(cid)
    e=d.encounters["trial"]
    actor=d.actor(uid)
    rules=cc.traits(actor)
    assert e["state"]["profiles"][uid]["in_lair"]
    assert cc.attacks(e,actor)>=2
    actor.hp_current=actor.hp_max//2
    assert cc.attacks(e,actor)==actor.attacks_per_turn+int(rules["phase"]=="flurry")
    for _ in range(rules["resolves"]):
        assert not cc.resist(e,actor,True,{})
    assert cc.resist(e,actor,True,{})
    advance_to(d,"trial","hero")
    args=("trial","part","hero","counter_marvel")
    kw=dict(reason=rules["counter"],accessible=True,target_id=uid)
    assert d.tactic(*args,**kw)["broken_part"]==rules["part"]
    d=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA)
    assert d.tactic(*args,**kw)["already_applied"]
    entry=d.encounters["trial"]
    foe=d.actor(uid)
    assert cc.attacks(entry,foe)==(foe.attacks_per_turn if "attacks" in rules["survives"] else 1)
    for feature in ("phase","legendary","lair","resolves"):
        assert cc.enabled(entry,foe,feature)==(feature in rules["survives"])
    advance_to(d,"trial",uid)
    with pytest.raises(ValueError,match="broken"):
        d.action("trial","try",uid,"hero",rules["signature"],distance_ft=5)


def test_maw_pull_tick_and_terrain():
    for seed in range(1,30):
        d,uid=encounter("strait_maw",n=2,seed=seed)
        row=d.encounters["trial"]
        st=row["state"]
        cur=st["combatants"][st["current_turn_index"]]["character_id"]
        d.tactic("trial","deploy",cur,"deploy",reason="reef",positions={uid:30,"hero":55,"p1":60})
        advance_to(d,"trial",uid)
        r=d.action("trial","wave",uid,"hero","alternating_pull",distance_ft=25,additional_targets={"p1":30})
        if "movement" not in r["rolls"]:
            continue
        assert row["battlefield"]["positions"]["hero"]==40
        assert 40 in row["battlefield"]["difficult"]
        advance_to(d,"trial","hero")
        before=d.actor("hero").hp_current
        tick=d.advance("trial","tick",actor_id="hero",round_no=row["state"]["current_round"])
        assert tick["ticks"] and d.actor("hero").hp_current<before
        return
    pytest.fail("No failed save")


def test_automatic_apex_and_protection():
    for region in ("achaea","india_trade","magna_graecia","mesopotamia_rome"):
        for seed in range(50):
            d=EncounterDirector(new_campaign(region,1,seed),DATA)
            site=d.dungeon().generate("den",type_id=region+"_dungeon",size="large",danger_tier=7)
            boss=site["cells"][site["boss_cell"]]
            if boss["planned_enemies"][0]["kind"]=="creature":
                actor=d.actor(boss["enemy_ids"][0])
                assert actor.profile["creature_id"] in APEX
                assert CREATURES[actor.profile["creature_id"]]["encounter_profile"]["default_hostile_candidate"]
                assert actor.profile["xp"]==boss["budget"]
                break
        else:
            pytest.fail(region)


def test_apex_windows_are_executable_and_receipted():
    d,uid=encounter("column_pair")
    trial=d.encounters["trial"]
    used=set()
    for n in range(12):
        state=trial["state"]
        actor=state["combatants"][state["current_turn_index"]]["character_id"]
        profile=state["profiles"][uid]
        for kind in ("legendary","lair"):
            if kind in used or not profile.get(kind+"_window"):
                continue
            args=("trial","use-"+kind,uid,kind,0)
            receipt=d.profile_option(*args)
            assert not receipt["requires_dm_adjudication"]
            if kind=="legendary":
                assert d.actor(uid).temp_hp==receipt["applied"]["temp_hp"]>0
            else:
                assert "restrained" in d.actor("hero").conditions
            restored=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA)
            assert restored.profile_option(*args)["already_applied"]
            with pytest.raises(ValueError,match="window"):
                restored.profile_option("trial","again",uid,kind,0)
            used.add(kind)
            break
        if len(used)==2:
            return
        d.advance("trial",f"next-{n}",actor_id=actor,round_no=state["current_round"])
    pytest.fail(str(used))


def test_part_budget_and_damage_split():
    d,uid=encounter("column_pair")
    actor=d.actor(uid)
    row=d.encounters["trial"]
    assert cc.intercept(row,actor,20,{})==10
    remaining=actor.hp_max//5-10
    assert row["part_hp"][uid]==remaining
    assert cc.intercept(row,actor,999,{})==999-remaining
    assert cc.broken(row,actor)
    assert cc.intercept(row,actor,20,{})==20


def test_invalid_volley_and_illegal_counter_do_not_spend():
    d,uid=encounter("serpent_of_tiamat",n=2)
    e=d.encounters["trial"]
    st=e["state"]
    cur=st["combatants"][st["current_turn_index"]]["character_id"]
    d.tactic("trial","lane",cur,"deploy",reason="river",positions={uid:30,"hero":20,"p1":50})
    advance_to(d,"trial","hero")
    with pytest.raises(ValueError,match="Reach"):
        d.tactic("trial","counter","hero","counter_marvel",accessible=True,reason="crest",target_id=uid)
    assert not e.get("broken_parts")
    advance_to(d,"trial",uid)
    before=deepcopy(e)
    with pytest.raises(ValueError,match="direction"):
        d.action("trial","cone",uid,"hero","chaotic_breath",distance_ft=10,additional_targets={"p1":20})
    assert e==before


def test_legacy_snapshot_without_traits():
    d,uid=encounter("boar")
    actor=d.actor(uid)
    actor.profile.pop("combat_traits")
    actor.actions["tusk"].pop("impact",None)
    d._save_actor(actor)
    restored=EncounterDirector(json.loads(json.dumps(d.campaign)),DATA)
    advance_to(restored,"trial",uid)
    result=restored.action("trial","old",uid,"hero","tusk",distance_ft=5)
    assert not {"impact","instinct"}.intersection(result["rolls"])


def test_battle_context_preserves_terrain():
    from dm_engine.context_assembler import assemble_region_context
    regions=json.loads((DATA/"world/regions.json").read_text())["regions"]
    for region,info in regions.items():
        terrain=info.get("terrain")
        if terrain:
            expected=terrain if isinstance(terrain,str) else ", ".join(terrain)
            assert "Terrain: "+expected in assemble_region_context(region)


@pytest.mark.parametrize("impact",sorted(cc.RIDERS))
def test_each_effect_changes_real_state(impact):
    # New effects must be reachable in authored data and have a mechanical consequence.
    from dm_engine.combat import EncounterState
    cid,action=next((key,move) for key,c in CREATURES.items() for move in c["actions"].values()
                    if move.get("impact")==impact)
    d,uid=encounter(cid)
    e=d.encounters["trial"]
    st=EncounterState.from_dict(e["state"])
    d.tactic("trial","field",st.current_combatant.character_id,"deploy",
             reason="open ground",positions={"hero":50,uid:40})
    actor,target=d.actor(uid),d.actor("hero")
    actor.hp_current-=2
    target.temp_hp=10
    before=deepcopy((actor.to_dict(),target.to_dict(),e))
    info={}
    cc.apply(e,st,actor,target,action,info,5)
    assert info["impact"]==impact
    assert before!=(actor.to_dict(),target.to_dict(),e)
    if impact in {"pull","push","withdraw","rush","vortex","scatter"}:
        assert info["movement"]["start"]!=info["movement"]["end"]
    if impact in {"vortex","scatter","snare"}:
        assert e["battlefield"]["difficult"]
    if impact in {"bleed","burn","chill","drench","shock","vortex"}:
        assert e["ongoing"][info["ongoing_key"]]["target"]=="hero"


def test_instincts_have_active_and_inactive_states():
    from dm_engine.combat import EncounterState, CombatantState
    seen=set()
    for cid,c in CREATURES.items():
        rule=c["encounter_profile"]["combat_traits"]["instinct"]
        if rule in seen:
            continue
        seen.add(rule)
        d,uid=encounter(cid)
        actor,target=d.actor(uid),d.actor("hero")
        results=set()
        for phase in range(3):
            st=EncounterState("test","camp",combatants=[CombatantState(uid,20,side="npc"),
                CombatantState("hero",10,side="pc")],current_round=phase+1)
            if phase==1:
                st.combatants.extend([CombatantState("ally",8,side="npc"),CombatantState("other",7,side="pc")])
                actor.hp_current=target.hp_current=1
                target.conditions={"prone":{}}
            field={"positions":{uid:0,"hero":5,"ally":5},"movement":{f"2:{uid}":15}}
            results.add(cc.offensive_bonus({"battlefield":field},st,actor,target,5 if phase else 20,{}))
        assert results=={0,actor.proficiency_bonus}, rule
    assert seen==cc.INSTINCTS


@pytest.mark.parametrize("cid",APEX)
def test_apex_generation_reaches_only_eligible_regional_actors(cid):
    from dm_engine import world_danger
    from dm_engine.rng import RNGService
    creature=CREATURES[cid]
    region=creature["region_ids"][0]
    native=EncounterDirector(new_campaign(region,1,79),DATA)
    roster=native.world.region_creatures(region)
    template=region+"_dungeon"
    allowed=native.dungeon().available_types()[template]["creature_ids"]
    if not creature["encounter_profile"]["default_hostile_candidate"]:
        assert cid not in allowed
        with pytest.raises(ValueError):
            native.start("hostile",creature_specs=[dict(creature_id=cid)])
        return
    assert cid in allowed
    for place in ("road","dungeon"):
        for n in range(100):
            key=f"{place}-{n}"
            rng=(RNGService(native.seed).get_stream(f"encounter-apex:{region}:{key}")
                 if place=="road" else native.dungeon().rng(key,"apex"))
            selected=world_danger.apex(rng,roster,"standard",None if place=="road" else allowed)
            if selected and selected[0]==cid:
                break
        else:
            pytest.fail((cid,place))
        samples=[]
        for level in (1,20):
            d=EncounterDirector(new_campaign(region,level,79),DATA)
            if place=="road":
                row=d.start(key,danger_tier=7)
            else:
                site=d.dungeon().generate(key,type_id=template,danger_tier=7,size="large")
                row=site["cells"][site["boss_cell"]]
            uid,=row["enemy_ids"]
            a=d.actor(uid)
            assert a.profile["creature_id"]==cid
            samples.append((a.id,a.actions,a.hp_max,a.ac,a.ability_scores.to_dict(),row["budget"]))
        assert samples[0]==samples[1]
