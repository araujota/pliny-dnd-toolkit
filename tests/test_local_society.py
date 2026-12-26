import json

import pytest
from test_agent_skill_contract import agent
from test_build_policy import BUILD,manager

TEMPLE="alexandria_serapeum"
JETTY="nilometer_reed_jetty"
FACTION="nile_petition_scribes"


def test_witness_reporting_scoped_after_restart(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Appeal",starting_region="aegyptus",master_seed=79))["campaign_id"]
    def op(method,*args,**kwargs):
        return dict(method=method,args=list(args),kwargs=kwargs)
    def turn(key,*ops,ok=True):
        rev=call("status",campaign=cid)["revision"]
        r=call("turn",dict(turn_key=key,expected_revision=rev,operations=ops),cid,success=ok)
        if ok:return r["result"]["results"]
        assert call("status",campaign=cid)["revision"]==rev
    def inquiry(**kwargs):
        return call("read",op("local_inquiry",TEMPLE,**kwargs),cid)["result"]
    pc=turn("create",op("create_character",**BUILD))[0]["character_id"]
    def hp():return call("read",op("actor",pc),cid)["result"]["hp_current"]
    initial=hp()
    turn("office",*[op("record_npc",key,dict(name=key,location_id=loc,secret="DO NOT SHARE"))
                    for key,loc in [("chief",TEMPLE),("clerk",TEMPLE),("boatman",JETTY),("visitor",TEMPLE)]],
         op("establish_office","court",TEMPLE,"chief","Keeper",FACTION),
         op("establish_office","desk",TEMPLE,"clerk","Clerk",FACTION,parent_id="court"),
         op("establish_office","dock",JETTY,"boatman","Collector",FACTION),
         op("set_extension","local:"+TEMPLE,"seal",dict(hp=1,text="Wax")),
         op("set_extension","local:"+TEMPLE,"secret","DO NOT SHARE"))
    turn("events",op("record_incident","missing",TEMPLE,"theft",[],account="An empty shelf"),
         op("record_incident","seen",TEMPLE,"theft",["visitor"],account="A missing votive"))
    assert inquiry(entity_id="clerk")["knows"] == []
    for key, people in [("seen", ["visitor"]), ("missing", [])]:
        assert inquiry(incident_id=key, witnesses_only=True) == dict(
            location_id=TEMPLE, incident_id=key, witnesses=people)
    for options in (dict(), dict(incident_id="seen", entity_id="visitor"),
                    dict(incident_id="seen", note_keys=["secret"]), dict(incident_id="unknown"),
                    dict(incident_id="seen", witnesses_only="yes")):
        call("read", op("local_inquiry", TEMPLE, **dict({"witnesses_only": True}, **options)),
             cid, success=False)
    call("read", op("local_inquiry", JETTY, incident_id="seen", witnesses_only=True), cid, success=False)
    revision = call("status", campaign=cid)["revision"]
    for beat in ({"summary": "Asked for news"}, {"beat_id": "visit", "description": " "}):
        invalid = op("record_narrative_beat", beat)
        result = call("read", op("validate_operations", [invalid], expected_revision=revision), cid, success=False)
        assert "beat_id" in result["error"]
        turn("invalid", invalid, ok=False)
    assert inquiry(office_id="desk")["reputation"]==0
    turn("wrong",op("report_incident","seen","visitor","dock"),ok=False)
    turn("unknown",op("report_incident","missing","visitor","desk"),ok=False)
    report=op("report_incident","seen","visitor","desk")
    assert turn("report",report)[0]["guards"]==1
    assert turn("retry",report)[0]["already_applied"]
    result=inquiry(entity_id="clerk",office_id="desk",incident_id="seen",note_keys=["seal"])
    assert result["knows"]==["seen"] and result["office"]["parent_id"]=="court"
    assert result["reputation"]==-10 and result["account"]=="A missing votive"
    assert result["inert_notes"]["seal"]["hp"]==1 and hp()==initial
    assert "DO NOT SHARE" not in json.dumps(result)
    turn("relations",op("set_relationship","clerk","knows","visitor"),op("set_relationship","clerk","knows","boatman"))
    assert inquiry(entity_id="clerk")["knows"]==["seen","visitor"]
    turn("training", *(op("set_relationship", "clerk", "apprentice_of", target)
                       for target in ("chief", "boatman", "seen", "missing-person", "chief")))
    link = dict(entity_id="clerk", relationship_type="apprentice_of")
    assert inquiry(**link) == dict(location_id=TEMPLE, targets=["chief"], **link)
    assert inquiry(entity_id="chief", relationship_type="apprentice_of")["targets"] == []
    for invalid in (dict(relationship_type="apprentice_of"), dict(link, entity_id="boatman"),
                    dict(link, incident_id="seen"), dict(link, relationship_type=[])):
        call("read", op("local_inquiry", TEMPLE, **invalid), cid, success=False)


def test_literacy_and_clearance(manager):
    m=manager
    a=m.create_character(**BUILD)["character_id"]
    b=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    opts=dict(clue="Three lines of ink",translation="The inner door",readers=[a],minimum="fluent")
    r=m.record_inscription("seal",TEMPLE,"aegyptiaca","hieratic",**opts)
    assert "translation" not in r
    def read(i):
        return m.read_inscription("seal",i,TEMPLE)
    assert read(a)==dict(clue=opts["clue"],speech="conversational",literacy="none")
    for actor in (a,b):
        for tier in ("basic","fluent"):
            m.study_script(actor,"aegyptiaca","hieratic",tier,reason="Scribal training")
        assert "translation" not in read(actor)
        m.learn_language("aegyptiaca",character_id=actor,tier="fluent")
    assert read(a)["translation"]==opts["translation"]
    assert "translation" not in read(b) and "readers" not in read(b)
    m.record_inscription("seal2",TEMPLE,"aegyptiaca","demotic",**opts)
    assert "translation" not in m.read_inscription("seal2",a,TEMPLE)
    with pytest.raises(ValueError):m.read_inscription("seal",a,JETTY)
    with pytest.raises(ValueError):m.study_script(a,"latin","hieratic","basic",reason="bad script")
    m.set_current_region("italia")
    with pytest.raises(ValueError):read(a)


def test_resumed_local_interpreter_requires_evidence_and_respects_clearance(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="Scrap", starting_region="aegyptus"))["campaign_id"]

    def turn(key, method, *args, ok=True, **kwargs):
        before = call("status", campaign=cid)["revision"]
        body = dict(turn_key=key, expected_revision=before,
                    operations=[dict(method=method, args=list(args), kwargs=kwargs)])
        call("turn", body, cid, success=ok)
        assert call("status", campaign=cid)["revision"] == before + int(ok)

    def read(key):
        return call("read", dict(method="read_inscription", args=[key, "hori", TEMPLE]), cid)["result"]

    turn("scribe", "record_npc", "hori", dict(name="Hori", role="Scribe", location_id=TEMPLE,
                                              literacy="scholarly", secret="PRIVATE"))
    for key, script, readers in [("scrap", "hieratic", None), ("seal", "hieratic", []),
                                 ("note", "demotic", None)]:
        turn(key, "record_inscription", key, TEMPLE, "aegyptiaca", script,
             clue="Bird", translation="Count", minimum="fluent", readers=readers)
    assert read("scrap") == dict(clue="Bird", speech="unknown", literacy="unknown")
    training = dict(speech="fluent", literacy="fluent", evidence="PRIVATE apprenticeship record")
    for key, place, script, valid in [("remote", JETTY, "hieratic", False),
                                      ("wrong", TEMPLE, "latin", False),
                                      ("trained", TEMPLE, "hieratic", True)]:
        turn(key, "record_local_reader", "hori", place, "aegyptiaca", script, ok=valid, **training)
    turn("conflict", "record_local_reader", "hori", TEMPLE, "aegyptiaca", "hieratic",
         ok=False, **(training | dict(literacy="basic")))
    assert read("scrap") == dict(clue="Bird", speech="fluent", literacy="fluent", translation="Count")
    for key in ("seal", "note"):
        assert "translation" not in read(key)
        assert "PRIVATE" not in json.dumps(read(key))


def test_incident_accounts_require_attribution_not_just_a_matching_key(manager):
    m = manager
    for who in ("clerk", "visitor", "chief", "shelf", "dock"):
        m.record_npc(who, dict(name=who, location_id=TEMPLE, secret="private"))
    m.establish_office("desk", TEMPLE, "clerk", "Clerk", FACTION)
    m.record_incident("shelf", TEMPLE, "theft", ["visitor", "dock"], account="The seal fell")
    m.record_incident("dock", JETTY, "theft", [], account="Hidden cargo")
    m.record_incident("jar", TEMPLE, "theft", [], account="Hidden coin")
    for key in ("shelf", "dock", "jar"):
        m.set_relationship("chief", "knows", key)
        with pytest.raises(ValueError, match="attributed"):
            m.local_inquiry(TEMPLE, entity_id="chief", incident_id=key)
    assert m.local_inquiry(TEMPLE, entity_id="chief")["knows"] == ["shelf", "dock"]
    assert m.local_inquiry(TEMPLE, entity_id="chief")["testimony"] == {}
    m.report_incident("shelf", "visitor", "desk")
    overview = m.local_inquiry(TEMPLE, entity_id="clerk")
    assert overview["report_sources"] == {"shelf": "visitor"}
    assert "The seal fell" not in str(overview) and "report" not in overview
    assert m.local_inquiry(TEMPLE, entity_id="dock")["report_sources"] == {}
    for person, basis in [("visitor", "witness"), ("clerk", "report")]:
        result = m.local_inquiry(TEMPLE, entity_id=person, incident_id="shelf")
        assert result["testimony"] == {"shelf": basis}
        assert result["account"] == "The seal fell"
        assert result["report"]["witness_id"] == "visitor"
    with pytest.raises(ValueError):
        m.report_incident("shelf", "clerk", "desk")


def test_region_or_name_alone_does_not_place_a_witness(manager):
    m = manager
    m.record_npc("wanderer", dict(name="Wanderer", region_id="aegyptus"))
    guard = m.generate_named_npc("watch", name="Paser", level=2)["id"]
    before = m.get_campaign_snapshot()
    for key in ("wanderer", guard):
        with pytest.raises(ValueError, match="location"):
            m.record_incident("theft", TEMPLE, "theft", [key], account="Lost seal")
        with pytest.raises(ValueError, match="location"):
            m.establish_office("desk", TEMPLE, key, "Clerk", FACTION)
        with pytest.raises(ValueError, match="location"):
            m.local_inquiry(TEMPLE, entity_id=key)
    assert m.get_campaign_snapshot() == before
    m.record_npc("watch", dict(name="Paser", location_id=TEMPLE))
    m.record_incident("theft", TEMPLE, "theft", ["watch"], account="Lost seal")
    assert m.local_inquiry(TEMPLE, entity_id="watch")["testimony"] == {"theft": "witness"}


@pytest.mark.parametrize("case", ["both", "report", "direct", "neither"])
def test_one_incident_attribution(agent, case):
    from scripts.witness_trial_fixture import attribution
    call, _ = agent
    cid = call("create", dict(campaign_name="Test", starting_region="aegyptus", master_seed=79))["campaign_id"]
    call("turn", dict(turn_key="fixture", expected_revision=0, operations=attribution(case, "hidden")), cid)
    def snapshot():
        return call("read", dict(method="snapshot"), cid)["result"]
    before = snapshot()
    def inquire(site=TEMPLE, ok=True, **kwargs):
        return call("read", dict(method="local_inquiry", args=[site], kwargs=kwargs), cid, success=ok)
    args = dict(entity_id="clerk", incident_id="votive", source_only=True)
    testimony = {} if case == "neither" else {"votive": "report" if case == "report" else "witness"}
    sources = {"votive": "visitor"} if case in ("both", "report") else {}
    assert inquire(**args)["result"] == dict(location_id=TEMPLE, entity_id="clerk", incident_id="votive",
                                             testimony=testimony, report_sources=sources)
    overview = inquire(entity_id="clerk")["result"]
    assert overview["testimony"] == {**testimony, "private-lamp-dispute": "witness"}
    assert overview["report_sources"] == sources
    if case == "both":
        assert "copper ibis" in str(inquire(entity_id="clerk", incident_id="votive")["result"])
        inquire(JETTY, False, **args)
        for extra in [dict(entity_id=None), dict(incident_id=None), dict(entity_id="boatman"),
                      dict(source_only=1), dict(office_id="desk"), dict(note_keys=[]),
                      dict(relationship_type="knows"), dict(witnesses_only=True)]:
            inquire(ok=False, **(args | extra))
    assert before == snapshot()
