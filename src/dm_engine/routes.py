"""Travel and rest share a monotonic hour counter and ordered event ledger."""
import json
from copy import deepcopy

from dm_engine.rng import RNGService

LONG_TRIP_HOURS = 72

DAYS=("Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday")


def advance(gs,hours):
    if type(hours)!=int or hours<0:
        raise ValueError("Elapsed hours must be nonnegative integers")
    before=gs.get("elapsed_hours",0)
    after=gs["elapsed_hours"]=before+hours
    gt=gs.get("game_time") or {}
    if type(gt.get("hour"))==int and 1<=gt["hour"]<=24:
        absolute=gt["hour"]-1+hours
        if gt.get("day_of_week") in DAYS:
            gt["day_of_week"]=DAYS[(DAYS.index(gt["day_of_week"])+absolute//24)%7]
        gt["hour"]=absolute%24+1
    crossed=[]
    for key,clock in gs.get("deadlines",{}).items():
        for i,entry in enumerate(clock["thresholds"]):
            due=clock["start"]+entry["after_hours"]
            if before<due<=after:
                crossed.append(dict(clock_id=key,hour=due,stage=i+1,flag=entry["flag"]))
    crossed.sort(key=lambda t:(t["hour"],t["clock_id"],t["stage"]))
    for event in crossed:
        clock=gs["deadlines"][event["clock_id"]]
        clock["stage"]=event["stage"]
        if clock["stage"]==len(clock["thresholds"]):
            clock["status"]="complete"
        gs.setdefault("world_flags",{})[event["flag"]]=True
        gs.setdefault("clock_events",[]).append(deepcopy(event))
    return crossed


def deadline(gs,key,thresholds,reason):
    if not all(isinstance(x,str) and x.strip() for x in (key,reason)):
        raise ValueError("Stable clock ID and reason required")
    if not isinstance(thresholds,list) or not 1<=len(thresholds)<=24:
        raise ValueError("Specify 1–24 thresholds")
    prior=0
    for step in thresholds:
        if (not isinstance(step,dict) or set(step)!={"after_hours","flag"}
                or type(step["after_hours"])!=int or step["after_hours"]<=prior
                or not isinstance(step["flag"],str) or not step["flag"].strip()):
            raise ValueError("Thresholds require increasing positive hour offsets and flags")
        prior=step["after_hours"]
    clocks=gs.setdefault("deadlines",{})
    if key in clocks:
        if clocks[key]["thresholds"]!=thresholds or clocks[key]["reason"]!=reason:
            raise ValueError("Deadline key already used")
        return deepcopy(clocks[key])
    clocks[key]=dict(reason=reason,start=gs.get("elapsed_hours",0),stage=0,status="active",
                     thresholds=deepcopy(thresholds))
    return deepcopy(clocks[key])


def network(m):
    return json.loads((m.dm_engine_dir/"data/world/routes.json").read_text())


def routes(m):
    gs=m.active_campaign["game_state"]
    world=m.get_world_catalog()
    here=gs.get("current_location")
    leg=gs.get("journey")
    available=[]
    for key,row in network(m).items():
        if leg and leg["route_id"]!=key:
            continue
        for origin in row["endpoints"]:
            if here and origin!=here or m._region() not in world.lookup("location",origin)["region_ids"]:
                continue
            dest=next(x for x in row["endpoints"] if x!=origin)
            blocked=[flag for flag in row["blocked_by"] if gs.get("world_flags",{}).get(flag)]
            available.append(dict(route_id=key,origin=origin,destination=dest,blocked=blocked,**row))
    if leg and leg["route_id"] == "custom":
        available.append(dict(leg["itinerary"], route_id="custom", origin=leg["origin"],
                              destination=leg["destination"],
                              blocked=[f for f in leg["itinerary"]["blocked_by"]
                                       if gs.get("world_flags", {}).get(f)]))
    return deepcopy(dict(region=m._region(),location=here,journey=leg,routes=available,
                         elapsed_hours=gs.get("elapsed_hours",0),deadlines=gs.get("deadlines",{}),
                         events=gs.get("clock_events",[]),chases=gs.get("chases",{})))


def _regions(m, site):
    world = m.get_world_catalog()
    if site in world.ids("location"):
        return world.lookup("location", site)["region_ids"]
    region = m.active_campaign.get("locations", {}).get(site, {}).get("region_id")
    if region not in world.ids("region"):
        raise ValueError("Use a catalog site or record_location with a valid region_id")
    return [region]


def _itinerary(m, origin, destination, mode, total_hours):
    gs = m.active_campaign["game_state"]
    if (origin == destination or gs.get("current_location") not in (None, origin)
            or m._region() not in _regions(m, origin)
            or any(not s.isprintable() or len(s) > 64 for s in (origin, destination))):
        raise ValueError("Use distinct locations starting from the party's site, with IDs up to 64 characters")
    if (not isinstance(mode, str) or not mode.strip() or len(mode) > 64 or not mode.isprintable()
            or type(total_hours) is not int or total_hours <= 0):
        raise ValueError("Custom travel needs a mode and positive whole total_hours")
    flags = sorted({flag for row in network(m).values()
                    if set(row["endpoints"]) == {origin, destination} for flag in row["blocked_by"]})
    return dict(mode=mode, hours=total_hours, blocked_by=flags, endpoints=[origin, destination],
                destination_region=_regions(m, destination)[0],
                requires="Agreed passage", source="DM itinerary", uncertainty="Game estimate")


def _schedule(gs, leg, total):
    if total <= LONG_TRIP_HOURS or "encounter" in leg:
        return
    serial = gs["journey_sequence"] = gs.get("journey_sequence", 0) + 1
    identity = f"journey-{serial}"
    rng = RNGService(gs["master_seed"]).get_stream("travel:" + identity)
    left = leg["remaining"]
    margin = min(24, left // 2)
    offset = rng.randint(margin, left - max(1, margin))
    leg["encounter"] = dict(id=identity, state="scheduled", at_remaining=left - offset)


def resolve_encounter(m, encounter_id, kind, outcome):
    gs = m.active_campaign["game_state"]
    if not all(isinstance(v, str) and v.strip() and v.isprintable() for v in (encounter_id, kind, outcome)):
        raise ValueError("Provide a travel encounter ID, kind and public outcome")
    if len(kind) > 64 or len(outcome) > 320:
        raise ValueError("Use a short kind and at most 320 characters of public outcome")
    result = dict(id=encounter_id, kind=kind, outcome=outcome)
    records = gs.setdefault("journey_outcomes", {})
    if encounter_id in records:
        if records[encounter_id] != result:
            raise ValueError("Different travel outcome already recorded")
        return dict(result, already_applied=True)
    m._quiet(outside=True)
    leg = gs.get("journey") or {}
    scene = leg.get("encounter", {})
    if scene.get("id") != encounter_id or scene.get("state") != "pending":
        raise ValueError("No matching pending travel encounter")
    m.record_narrative_beat(dict(beat_id="travel:" + encounter_id, description=outcome,
                                 party_fact=dict(kind="observation", source="Travelling party",
                                                 terms=["travel", kind, leg["origin"], leg["destination"]])))
    records[encounter_id] = result
    scene.update(state="resolved", kind=kind, outcome=outcome)
    return dict(result, already_applied=False)


def travel(m,key,route_id,origin,destination,hours,accessible,reason,mode=None,total_hours=None):
    if (not all(isinstance(x,str) and x.strip() for x in (key,route_id,origin,destination,reason))
            or type(hours)!=int or hours<=0 or accessible is not True):
        raise ValueError("Establish passage, endpoints, reason and positive whole hours")
    gs=m.active_campaign["game_state"]
    request=dict(route_id=route_id,origin=origin,destination=destination,hours=hours,reason=reason)
    if mode is not None or total_hours is not None:
        if route_id != "custom" or type(total_hours) is not int or not isinstance(mode, str):
            raise ValueError("Specify both mode and total_hours only for custom passage")
        request.update(mode=mode, total_hours=total_hours)
    ledger=gs.setdefault("travel_receipts",{})
    if key in ledger:
        if ledger[key]["request"]!=request:
            raise ValueError("Travel event key already used")
        return {**deepcopy(ledger[key]),"already_applied":True}
    m._quiet(outside=True)
    if any(c["status"]=="active" for c in gs.get("chases",{}).values()):
        raise ValueError("Finish active pursuit first")
    route=next((r for r in routes(m)["routes"] if (r["route_id"],r["origin"],r["destination"])==
                (route_id,origin,destination)),None)
    if route_id == "custom":
        if not gs.get("journey"):
            route = _itinerary(m, origin, destination, mode, total_hours)
            route["blocked"] = [f for f in route["blocked_by"] if gs.get("world_flags", {}).get(f)]
        elif route and mode is not None and (mode, total_hours) != (route["mode"], route["hours"]):
            raise ValueError("Cannot change the active itinerary")
        if route and (route["destination_region"] != _regions(m, destination)[0]
                      or m._region() not in _regions(m, origin)):
            raise ValueError("The active itinerary's region changed. Restore the registered locations.")
    if not route or route["blocked"]:
        raise ValueError("Route unavailable from this location or blocked by conditions")
    leg=gs.get("journey") or dict(route_id=route_id,origin=origin,destination=destination,remaining=route["hours"])
    if hours>leg["remaining"]:
        raise ValueError("Travel exceeds remaining duration")
    if any(x.get("captured_by") for x in m.active_campaign["characters"]["roster"]):
        raise ValueError("Resolve custody before party travel")
    if route_id == "custom" and "itinerary" not in leg:
        leg["itinerary"] = {k:v for k,v in route.items() if k != "blocked"}
    _schedule(gs, leg, route["hours"])
    scene = leg.get("encounter", {})
    if scene.get("state") == "pending":
        raise ValueError("Play the pending travel encounter and record its outcome before continuing")
    gs["current_location"]=origin
    requested=hours
    now=gs.get("elapsed_hours",0)
    for clock in gs.get("deadlines",{}).values():
        for step in clock["thresholds"]:
            offset=clock["start"]+step["after_hours"]-now
            if 0<offset<hours and step["flag"] in route["blocked_by"]:
                hours=offset
    if scene.get("state") == "scheduled":
        hours = min(hours, leg["remaining"] - scene["at_remaining"])
    leg["remaining"]-=hours
    if scene.get("state") == "scheduled" and leg["remaining"] == scene["at_remaining"]:
        scene["state"] = "pending"
    from dm_engine.wild_shape import tick
    tick(m.active_campaign,hours*600)
    events=advance(gs,hours)
    if not leg["remaining"]:
        gs["current_location"]=destination
        gs["current_region"]=_regions(m, destination)[0]
        gs.pop("journey",None)
    else:
        gs["journey"]=leg
    result=dict(request=request,hours=hours,interrupted=hours<requested,remaining=leg["remaining"],arrived=not leg["remaining"],
                region=m._region(),location=gs["current_location"],events=events,already_applied=False)
    if scene.get("state") == "pending":
        result.update(interrupted=True, encounter=dict(id=scene["id"], state="pending",
                      instruction="DM chooses a scene. Offer a choice, then use resolve_travel_encounter."))
    ledger[key]=deepcopy(result)
    return result
