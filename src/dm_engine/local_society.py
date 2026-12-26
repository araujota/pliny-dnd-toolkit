"""Location-scoped evidence, reporting and literacy. No automatic guilt or combat."""
from copy import deepcopy
import json


def policy(m):
    return json.loads((m.dm_engine_dir/"data/rules/local_society.json").read_text())


def require_ids(*args):
    if not all(isinstance(value,str) and value.strip() for value in args):
        raise ValueError("Supply nonempty identifiers and descriptions")


def place(m,location_id):
    require_ids(location_id)
    campaign=m.active_campaign
    gs=campaign["game_state"]
    world=m.get_world_catalog()
    if location_id in world.ids("location"):
        regions=world.lookup("location",location_id)["region_ids"]
    else:
        regions=[campaign.get("locations",{}).get(location_id,{}).get("region_id")]
    if (m._region() not in regions or gs.get("journey") or gs.get("active_dungeon") or
            gs.get("current_location") not in (None,location_id)):
        raise ValueError("Location outside the current scene")
    return gs


def person(m,key,location_id):
    row=m.active_campaign.get("npc_registry",{}).get(key)
    actors=m.active_campaign["game_state"].get("mechanical_npcs",{})
    npc=actors.get(row.get("actor_id") if row else key)
    if row and row.get("actor_id") and not npc:
        raise ValueError("Missing bound actor")
    if not row and not npc:
        raise ValueError("Unknown witness or officer")
    sites = [site for site in ((row or {}).get("location_id"),
                               (npc or {}).get("profile", {}).get("location_id")) if site is not None]
    if not sites:
        raise ValueError("Establish a local person with a location_id first")
    if any(site != location_id for site in sites) or (row and row.get("region_id",m._region())!=m._region()):
        raise ValueError("Person outside jurisdiction")
    if npc and (npc["region_id"]!=m._region() or npc["hp_current"]<=0 or npc["profile"].get("dungeon_key")
                or npc["profile"].get("captured_by")):
        raise ValueError("Person unavailable")


def freeze(gs,table,key,value):
    require_ids(key)
    records=gs.setdefault(table,{})
    if key in records and records[key]!=value:
        raise ValueError(f"Conflicting {table} key")
    records[key]=deepcopy(value)
    return deepcopy(value)


def office(m,office_id,location_id,officer_id,title,faction_id,parent_id):
    require_ids(office_id,officer_id,title,faction_id)
    gs=place(m,location_id)
    person(m,officer_id,location_id)
    faction=m.get_world_catalog().lookup("faction",faction_id)
    if m._region() not in faction["region_ids"] or location_id not in faction["home_location_ids"]:
        raise ValueError("Faction outside jurisdiction")
    if parent_id is not None:
        parent=gs.get("offices",{}).get(parent_id,{})
        if parent.get("location_id")!=location_id or parent["faction_id"]!=faction_id or parent_id==office_id:
            raise ValueError("Parent office outside jurisdiction")
    return freeze(gs,"offices",office_id,dict(location_id=location_id,officer_id=officer_id,title=title,
                  faction_id=faction_id,parent_id=parent_id,region_id=m._region()))


def incident(m,key,location_id,kind,witnesses,account):
    require_ids(key,kind,account)
    gs=place(m,location_id)
    if kind not in policy(m)["responses"] or not isinstance(witnesses,list):
        raise ValueError("Choose a supported incident and a list of witnesses")
    require_ids(*witnesses)
    for i in witnesses:
        person(m,i,location_id)
    result=freeze(gs,"incidents",key,dict(location_id=location_id,region_id=m._region(),kind=kind,
                  witnesses=sorted(set(witnesses)),account=account))
    for i in witnesses:
        m.set_relationship(i,"knows",key)
    return result


def report(m,key,witness_id,office_id):
    require_ids(key,witness_id,office_id)
    c=m.active_campaign
    gs=c["game_state"]
    fact=gs.get("incidents",{}).get(key)
    office=gs.get("offices",{}).get(office_id)
    if not fact or not office or fact["location_id"]!=office["location_id"] or fact["region_id"]!=office["region_id"]:
        raise ValueError("No incident in this jurisdiction")
    loc=fact["location_id"]
    place(m,loc)
    if witness_id not in fact["witnesses"] or key not in c["relationship_map"][witness_id]["knows"]:
        raise ValueError("Reporter did not witness this incident")
    reports=gs.setdefault("incident_reports",{})
    if key in reports:
        prior=reports[key]
        if prior["witness_id"]!=witness_id or prior["office_id"]!=office_id:
            raise ValueError("Incident already reported")
        return {**deepcopy(prior),"already_applied":True}
    person(m,witness_id,loc)
    person(m,office["officer_id"],loc)
    faction=office["faction_id"]
    response=policy(m)["responses"][fact["kind"]]
    existing=next((r for r in c["story"]["faction_reputation"] if r["faction_name"]==faction),{})
    before=existing.get("reputation",0)
    after=max(-100,before+response["reputation"])
    m.set_relationship(office["officer_id"],"knows",key)
    m.add_faction_reputation(faction,after,existing.get("notes",""))
    reports[key]=dict(witness_id=witness_id,office_id=office_id,incident_id=key,location_id=loc,
                      faction_id=faction,before=before,after=after,response=response["response"],
                      guards=response["guards"],already_applied=False)
    return deepcopy(reports[key])


def inquiry(m,location_id,entity_id,office_id,incident_id,note_keys,relationship_type=None,witnesses_only=False,source_only=False):
    gs=place(m,location_id)
    c=m.active_campaign
    result={"location_id":location_id}
    incidents = gs.get("incidents", {})
    reports = gs.get("incident_reports", {})
    if type(witnesses_only) is not bool:
        raise ValueError("witnesses_only must be a boolean")
    if type(source_only) is not bool:
        raise ValueError("source_only must be a boolean")
    if source_only:
        require_ids(entity_id, incident_id)
        if witnesses_only or any(x is not None for x in (office_id, note_keys, relationship_type)):
            raise ValueError("Request attribution separately from other inquiry filters")
    if incident_id is not None or witnesses_only:
        require_ids(incident_id)
        incident_record = incidents.get(incident_id, {})
        if incident_record.get("location_id") != location_id or incident_record.get("region_id") != m._region():
            raise ValueError("No attributed account in scope")
    if witnesses_only:
        if any(x is not None for x in (entity_id, office_id, note_keys, relationship_type)):
            raise ValueError("Request the witness list separately")
        return dict(location_id=location_id, incident_id=incident_id,
                    witnesses=list(incident_record["witnesses"]))
    if relationship_type is not None:
        require_ids(entity_id, relationship_type)
        if any(x is not None for x in (office_id, incident_id, note_keys)):
            raise ValueError("Request a relationship separately from testimony, offices or notes")
        registry = c.get("npc_registry", {})
        if registry.get(entity_id, {}).get("location_id") != location_id:
            raise ValueError("A relationship requires a registered source at this location")
        person(m, entity_id, location_id)
        targets = []
        for key in c.get("relationship_map", {}).get(entity_id, {}).get(relationship_type, []):
            if registry.get(key, {}).get("location_id") != location_id:
                continue
            try:
                person(m, key, location_id)
            except ValueError:
                continue
            targets.append(key)
        return dict(location_id=location_id, entity_id=entity_id, relationship_type=relationship_type,
                    targets=targets)
    if office_id is not None:
        office=gs.get("offices",{}).get(office_id,{})
        if office.get("location_id")!=location_id:
            raise ValueError("Office outside scope")
        result["office"]=office
        result["reputation"]=next((r["reputation"] for r in c["story"]["faction_reputation"]
                                   if r["faction_name"]==office["faction_id"]),0)
    if entity_id is not None:
        person(m,entity_id,location_id)
        edges=c.get("relationship_map",{}).get(entity_id,{}).get("knows",[])
        result["knows"] = []
        testimony = result["testimony"] = {}
        sources = result["report_sources"] = {}
        for k in edges:
            if source_only and k != incident_id:
                continue
            fact = incidents.get(k, {})
            related = c.get("npc_registry", {}).get(k, {})
            if fact.get("location_id") == location_id and fact.get("region_id") == m._region():
                report_record = reports.get(k, {})
                recipient = gs.get("offices", {}).get(report_record.get("office_id"), {})
                if entity_id in fact["witnesses"]:
                    testimony[k] = "witness"
                if (recipient.get("officer_id") == entity_id
                        and recipient.get("location_id") == location_id
                        and recipient.get("region_id") == m._region()
                        and report_record.get("location_id") == location_id
                        and report_record.get("incident_id") == k
                        and report_record.get("witness_id") in fact["witnesses"]):
                    testimony.setdefault(k, "report")
                    sources[k] = report_record["witness_id"]
            if k in testimony or related.get("location_id") == location_id or k == location_id:
                result["knows"].append(k)
    if source_only:
        return dict(location_id=location_id, entity_id=entity_id, incident_id=incident_id,
                    testimony=testimony, report_sources=sources)
    if incident_id is not None:
        if incident_id not in result.get("testimony", {}):
            raise ValueError("No attributed account in scope")
        result["account"] = incident_record["account"]
        result["report"] = reports.get(incident_id)
    if note_keys is not None:
        if not isinstance(note_keys,list):
            raise ValueError("Request local note keys")
        require_ids(*note_keys)
        notes=c.get("extensions",{}).get("local:"+location_id,{})
        result["inert_notes"]={k:notes[k] for k in note_keys if k in notes}
    return deepcopy(result)


def script(m,language_id,script_id):
    cfg=policy(m)
    m.get_world_catalog().lookup("language",language_id)
    if script_id not in cfg["scripts"].get(language_id,[]):
        raise ValueError("Unsupported language and script combination")
    return cfg


def study(m,character_id,language_id,script_id,tier,reason):
    require_ids(character_id,language_id,script_id,tier,reason)
    cfg=script(m,language_id,script_id)
    row=m._pc_record(character_id)
    levels=row.setdefault("literacy",{}).setdefault(language_id,{})
    old=levels.get(script_id,"none")
    if tier not in cfg["tiers"] or cfg["tiers"].index(tier)!=cfg["tiers"].index(old)+1:
        raise ValueError("Advance one literacy tier per established study outcome")
    levels[script_id]=tier
    return dict(character_id=character_id,language_id=language_id,script_id=script_id,tier=tier,reason=reason)


def inscription(m,key,location_id,language_id,script_id,clue,translation,minimum,readers):
    cfg=script(m,language_id,script_id)
    require_ids(key,clue,translation)
    if minimum not in cfg["tiers"][1:] or readers is not None and not isinstance(readers,list):
        raise ValueError("Choose a reading tier and optional permitted reader list")
    for i in readers or []:
        require_ids(i)
        m._pc_record(i)
    freeze(place(m,location_id),"inscriptions",key,dict(location_id=location_id,language_id=language_id,
           script_id=script_id,clue=clue,translation=translation,minimum=minimum,readers=readers))
    return dict(inscription_id=key,clue=clue)


def local_reader(m, npc_id, location_id, language_id, script_id, speech, literacy, evidence):
    require_ids(npc_id, location_id, language_id, script_id, evidence)
    cfg = script(m, language_id, script_id)
    gs = place(m, location_id)
    person(m, npc_id, location_id)
    record = m.active_campaign.get("npc_registry", {}).get(npc_id, {})
    if record.get("location_id") != location_id:
        raise ValueError("An established local NPC is required")
    if speech not in cfg["speech"][1:] or literacy not in cfg["tiers"][1:]:
        raise ValueError("Specify documented speech and literacy tiers")
    by_location = gs.setdefault("local_readers", {}).setdefault(location_id, {})
    by_language = by_location.setdefault(npc_id, {})
    return freeze(by_language, language_id, script_id,
                  dict(speech=speech, literacy=literacy, evidence=evidence))


def read(m,key,character_id,location_id):
    require_ids(key,character_id,location_id)
    entry=place(m,location_id).get("inscriptions",{}).get(key,{})
    if entry.get("location_id")!=location_id:
        raise ValueError("Inscription outside scope")
    language=entry["language_id"]
    cfg=policy(m)
    campaign = m.active_campaign
    npc = character_id in campaign.get("npc_registry", {})
    if npc:
        if any(c["character_id"] == character_id for c in campaign["characters"]["roster"]):
            raise ValueError("Ambiguous reader identity")
        person(m, character_id, location_id)
        if campaign["npc_registry"][character_id].get("location_id") != location_id:
            raise ValueError("Reader outside this location")
        proof = (campaign["game_state"].get("local_readers", {}).get(location_id, {})
                 .get(character_id, {}).get(language, {}).get(entry["script_id"]))
        if not proof:
            return dict(clue=entry["clue"], speech="unknown", literacy="unknown")
        speech, literacy = proof["speech"], proof["literacy"]
    else:
        row=m._pc_record(character_id)
        speech=next((x["tier"] for x in row.get("languages",[]) if isinstance(x,dict) and x["language_id"]==language),"none")
        literacy=row.get("literacy",{}).get(language,{}).get(entry["script_id"],"none")
    threshold=cfg["tiers"].index(entry["minimum"])
    result=dict(clue=entry["clue"],speech=speech,literacy=literacy)
    if (cfg["speech"].index(speech)>=threshold and cfg["tiers"].index(literacy)>=threshold
            and (entry["readers"] is None or (not npc and character_id in entry["readers"]))):
        result["translation"]=entry["translation"]
    return result
