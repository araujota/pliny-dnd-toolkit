"""Attunement follows an owned item through rest, ending only by a legal release."""
from copy import deepcopy


def bound(row,item_id):
    return any(i.get("item_id")==item_id and i.get("attuned") for i in row.get("inventory",[]))


def bond(manager,character_id,item_id,action,*,rest_key=None,caster_id=None):
    manager._quiet(outside=True)
    row=manager._pc_record(character_id)
    if row.get("is_dead") or row.get("captured_by") or row.get("wild_shape") or row["hp_current"]<=0:
        raise ValueError("Cannot change attunement in this state")
    definition=manager.get_world_catalog().lookup("magic_item",item_id)
    item=next((i for i in row["inventory"] if i["item_id"]==item_id and i["quantity"]==1),None)
    if not item or not definition.get("attunement"):
        raise ValueError("An owned attunable item is required")
    if action=="attune":
        if bound(row,item_id) or sum(bool(i.get("attuned")) for i in row["inventory"])>=3:
            raise ValueError("Existing bond or attunement capacity reached")
        if not rest_key or rest_key in manager.active_campaign.get("rest_receipts",{}):
            raise ValueError("Attunement requires a new short rest")
        manager.rest_party(rest_key,player_ids=[character_id],kind="short")
        item["attuned"]=True
        item["cursed"]=bool(definition.get("cursed"))
    elif action in {"release","remove_curse"}:
        if not item.get("attuned"):
            raise ValueError("Item is not attuned")
        if item.get("cursed"):
            if action!="remove_curse" or not caster_id:
                raise ValueError("Remove the curse before releasing the item")
            caster=manager._pc_record(caster_id)
            actor=manager._factory().player(manager.active_campaign_id,caster,manager._region())
            if (actor.class_id not in {"pontifex","rerum_investigator"} or actor.hp_current<=0
                    or actor.is_dead or caster.get("wild_shape") or caster.get("captured_by")):
                raise ValueError("Requires a free priest or natural philosopher")
            from dm_engine.actor_effects import change_slot
            change_slot(actor,3,-1)
            caster["spell_slots"]["3"]=list(actor.spell_slots[3])
        elif action=="remove_curse":
            raise ValueError("The item is not cursed")
        from dm_engine.rewards import LEGACY
        if (definition.get("power") or item_id in LEGACY) and item_id in row.get("equipment",[]):
            row["equipment"].remove(item_id)
        item["attuned"]=False
    else:
        raise ValueError("Use attune, release or remove_curse")
    return dict(character_id=character_id,action=action,item=deepcopy(item),rest_key=rest_key,caster_id=caster_id)
