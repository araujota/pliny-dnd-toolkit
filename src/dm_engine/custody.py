"""Durable custody of actual inventory. Stashes are bound to a region and room."""
from copy import deepcopy

from dm_engine.loot import LootResult
from dm_engine.loot_integration import add_loot_to_character


def scene_key(gs, region):
    cursor = gs.get("active_dungeon") or {}
    return {"region": region, "dungeon": cursor.get("key"), "room": cursor.get("cell_id"),
            "location": gs.get("current_location"), **({"journey": deepcopy(gs["journey"])} if gs.get("journey") else {})}


def scene(d):
    return scene_key(d.gs, d.region)


def local_stashes(gs, region):
    here = scene_key(gs, region)
    return [{"holder": key, "locked": stash["locked"]}
            for key, stash in sorted(gs.get("stashes", {}).items()) if stash["scene"] == here]


def at_scene(d,holder):
    if not isinstance(holder,str) or not holder.strip():
        raise ValueError("Specify a holder")
    if holder.startswith("stash:"):
        stash=d.gs.get("stashes",{}).get(holder)
        if not stash or stash["scene"]!=scene(d):
            raise ValueError("Stash outside this scene")
        return stash
    actor=d.actor(holder)
    if actor.region_id!=d.region:
        raise ValueError("Holder in another region")
    if d.gs.get("active_dungeon"):
        site,_,cell=d.dungeon()._current()
        if holder not in site["party_ids"]+cell["enemy_ids"]:
            raise ValueError("Holder outside current cell")
    elif actor.profile.get("dungeon_key"):
        raise ValueError("Return to the actor's dungeon")
    if actor.character_type=="npc":
        if actor.profile.get("kind")!="named" or actor.hp_current<=0:
            raise ValueError("Use the defeated actor claim for possessions")
        return d.actors[holder]
    return d._pc(holder)


def _local_defeat(d, enemy_id, defeat):
    request = defeat.get("request", {})
    return (request.get("target_id") == enemy_id and request.get("effect") == "damage"
            and request.get("encounter_key") is None and defeat.get("after", {}).get("hp") == 0
            and defeat.get("scene") == scene(d))


def _claim_status(d, query):
    """Do not expose a person's profile, inventory, purse or unrelated turn siblings."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Use an exact NPC name or ID")
    query = query.strip()
    matches = [(key, row) for key, row in d.actors.items()
               if row["profile"].get("kind") == "named" and not row["profile"].get("dungeon_key")
               and row["region_id"] == d.region
               and (key == query if query in d.actors else row["name"].casefold() == query.casefold())]
    if len(matches) != 1:
        raise ValueError("Ambiguous name. Specify the NPC ID." if matches else "No matching regional named NPC")
    key, row = matches[0]
    claim = d.claims.get(key)
    result = dict(enemy_id=key, name=row["name"], already_claimed=claim is not None)
    if claim is not None:
        result["recipient_id"] = claim["recipient_id"]
        remains = "stash:remains:" + key
        if any(item["holder"] == remains for item in local_stashes(d.gs, d.region)):
            result["remains_holder"] = remains
    elif not row["hp_current"] and not d.gs.get("active_dungeon"):
        for event, defeat in d.gs.get("effect_receipts", {}).items():
            if _local_defeat(d, key, defeat):
                result["defeat_key"] = event
                break
    return result


def inspect(d,holder,*,claim_for=None):
    if claim_for is not None:
        if holder is not None:
            raise ValueError("Inspect a holder or a named claim separately")
        return _claim_status(d, claim_for)
    if holder is None:
        return {"stashes": local_stashes(d.gs, d.region)}
    row=at_scene(d,holder)
    if row.get("locked"):
        return {"holder":holder,"locked":True,"scene":scene(d)}
    return {"holder":holder,"locked":False,"scene":scene(d),
            "inventory":deepcopy(row.get("inventory",[]))}


def take(row,item_id,quantity,*,owner=None):
    stock=row.setdefault("inventory",[])
    moved=[]
    remaining=quantity
    for slot in list(stock):
        if slot.get("item_id")!=item_id or (owner and slot.get("owner_id")!=owner):
            continue
        count=min(remaining,slot.get("quantity",1))
        if count<=0:
            raise ValueError("Invalid stock")
        moved.append({**deepcopy(slot),"quantity":count})
        slot["quantity"]=slot.get("quantity",1)-count
        if not slot["quantity"]:
            stock.remove(slot)
        remaining-=count
        if not remaining:
            return moved
    raise ValueError("Insufficient owned quantity")


def custody(d,key,action,holder,*,reason,target_id=None,item_id=None,quantity=1,name=None,
            accessible=False,encounter_key=None):
    if not all(isinstance(x,str) and x.strip() for x in (key,holder,action,reason)):
        raise ValueError("Specify a stable event, action, holder and reason")
    if type(quantity) is not int or quantity<=0 or accessible is not True:
        raise ValueError("Establish access and a positive quantity")
    req=dict(action=action,holder=holder,reason=reason,target_id=target_id,item_id=item_id,
             quantity=quantity,name=name,encounter_key=encounter_key)
    ledger=d.gs.setdefault("custody_receipts",{})
    if key in ledger:
        if ledger[key]["request"]!=req:
            raise ValueError("Custody event already used")
        return {**deepcopy(ledger[key]),"already_applied":True}
    active=[k for k,e in d.encounters.items() if e["state"]["status"]=="active"]
    if active:
        if active!=[encounter_key] or action!="confiscate":
            raise ValueError("Only a captive's confiscation can change custody in combat")
        e=d.encounters[encounter_key]
        if holder not in e["party_ids"] or not d._pc(holder).get("captured_by"):
            raise ValueError("Requires captured combatant")
        if target_id not in (d._pc(holder)["captured_by"],) and not str(target_id).startswith("stash:"):
            raise ValueError("Use captor or local stash")
    elif encounter_key is not None:
        raise ValueError("No active encounter")
    result={"event_key":key,"request":req,"scene":scene(d),"already_applied":False}
    if action=="create_stash":
        stashes=d.gs.setdefault("stashes",{})
        if not holder.startswith("stash:") or not holder[6:].strip() or holder.startswith("stash:remains:") or holder in stashes:
            raise ValueError("Unique stash: identifier required")
        stashes[holder]=dict(scene=scene(d),inventory=[],locked=False)
    elif action in ("lock","unlock"):
        stash=at_scene(d,holder)
        if not holder.startswith("stash:") or stash["locked"]==(action=="lock"):
            raise ValueError("Invalid stash transition")
        stash["locked"]=action=="lock"
    elif action=="issue_quest_item":
        row=at_scene(d,holder)
        issued=d.gs.setdefault("quest_items",{})
        if (not isinstance(item_id,str) or not item_id.startswith("quest:") or not item_id[6:].strip()
                or not isinstance(name,str) or not name.strip() or quantity!=1 or item_id in issued or row.get("locked")):
            raise ValueError("Unique named quest: item and accessible holder required")
        issued[item_id]={"name":name,"origin":key}
        row.setdefault("inventory",[]).append(dict(item_id=item_id,name=name,quantity=1,origin=key))
    elif action in ("confiscate","deposit","recover","give"):
        src=at_scene(d,holder)
        dst=at_scene(d,target_id)
        if holder==target_id or not item_id or src.get("locked") or dst.get("locked"):
            raise ValueError("Distinct accessible holders and item required")
        if src.get("wild_shape") or dst.get("wild_shape"):
            raise ValueError("Revert before moving merged equipment")
        if action=="recover":
            if target_id in d.actors or target_id.startswith("stash:") or dst.get("captured_by") or dst.get("hp_current",0)<=0:
                raise ValueError("Recovery requires a free living owner")
        else:
            if holder in d.actors or holder.startswith("stash:"):
                raise ValueError("Only owners may recover held goods")
            if action=="give" and target_id.startswith("stash:"):
                raise ValueError("Use deposit for a stash")
            if action in ("confiscate","deposit") and not (target_id.startswith("stash:") or target_id in d.actors):
                raise ValueError("Custodian must be a stash or a named NPC")
            if action!="confiscate" and (src.get("captured_by") or src.get("hp_current",0)<=0):
                raise ValueError("Unavailable owner")
        from dm_engine.attunement import bound
        if bound(src,item_id):
            raise ValueError("Release the bond before moving the item")
        equipped=[x for x in src.get("equipment",[]) if (x if isinstance(x,str) else x.get("item_id"))==item_id]
        if equipped:
            if action!="confiscate":
                raise ValueError("Unequip before moving goods")
            for entry in equipped:
                src["equipment"].remove(entry)
            src.pop("ac",None)
        moved=take(src,item_id,quantity,owner=target_id if action=="recover" else None)
        for entry in moved:
            if action=="recover":
                entry.pop("owner_id")
            elif action in ("confiscate","deposit"):
                entry["owner_id"]=holder
            if entry.get("instance_id"):entry.setdefault("history",[]).append(target_id)
            entry["custody_event"]=key
            dst.setdefault("inventory",[]).append(entry)
        result.update(moved=deepcopy(moved),unequipped=bool(equipped))
    else:
        raise ValueError("Unsupported custody action")
    ledger[key]=deepcopy(result)
    return result


def claim_named(d,enemy_id,recipient_id,*,accessible,defeat_key):
    if accessible is not True or not isinstance(defeat_key,str) or not defeat_key:
        raise ValueError("Establish access and cite the defeat receipt")
    if enemy_id in d.claims:
        prior=d.claims[enemy_id]
        if prior.get("defeat_key")!=defeat_key or prior["recipient_id"]!=recipient_id:
            raise ValueError("Possessions already claimed")
        return {**deepcopy(prior),"already_claimed":True}
    defeat=d.gs.get("effect_receipts",{}).get(defeat_key,{})
    actor=d.actor(enemy_id)
    if (not _local_defeat(d, enemy_id, defeat) or actor.hp_current or actor.profile.get("kind")!="named"
            or actor.profile.get("dungeon_key") or actor.region_id!=d.region):
        raise ValueError("No matching out-of-combat defeat in this scene")
    recipient=d._pc(recipient_id)
    if recipient.get("hp_current",0)<=0 or recipient.get("captured_by"):
        raise ValueError("Recipient cannot access the possessions")
    loot=strip_named(d,actor)
    result=dict(enemy_id=enemy_id,recipient_id=recipient_id,defeat_key=defeat_key,loot=loot.to_dict(),
                summary=add_loot_to_character(recipient,loot),already_claimed=False)
    d.claims[enemy_id]=deepcopy(result)
    return result


def strip_named(d,actor):
    loot=LootResult.from_dict(deepcopy(actor.profile.get("carried_treasure",{})))
    loot.items=[]
    for item in actor.inventory:
        if item.get("is_magic") and item.get("instance_id") and not item.get("owner_id"):
            item["attuned"]=False
            item.setdefault("history",[]).append("recovered")
        if item.get("owner_id"):
            stash_id=f"stash:remains:{actor.id}"
            stashes=d.gs.setdefault("stashes",{})
            stash=stashes.setdefault(stash_id,dict(scene=scene(d),inventory=[],locked=False,remains=actor.id))
            if stash.get("remains")!=actor.id or stash["scene"]!=scene(d):
                raise ValueError("Reserved remains stash unavailable")
            stash["inventory"].append(deepcopy(item))
        else:
            loot.items.append(deepcopy(item))
    actor.inventory=[]
    actor.equipment=[]
    actor.profile["carried_treasure"]={}
    actor.actions={k:v for k,v in actor.actions.items() if not v.get("requires_equipped")}
    d._save_actor(actor)
    return loot
