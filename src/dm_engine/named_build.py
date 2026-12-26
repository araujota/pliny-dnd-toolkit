"""Validate established facts before projecting a named actor's combat options."""
from dm_engine.actor_factory import modifier, SIMPLE, MARTIAL


ARMOR=("none","light","medium","heavy")


def validate(request,pack):
    for field in ("role","clothing","motive"):
        text=request.get(field)
        if text is not None and (not isinstance(text,str) or not text.strip()):
            raise ValueError(f"{field} must be nonempty text")
    for field in ("patron_id","faction_id"):
        if request.get(field) is not None and request[field] not in pack.get(field+"s",[]):
            raise ValueError(f"{field} unavailable here. Choose from {pack.get(field+'s',[])}")
    if request.get("armor_cap") not in (None,*ARMOR):
        raise ValueError("armor_cap must be none, light, medium or heavy")
    if request.get("treasure_policy","regional") not in ("none","regional"):
        raise ValueError("treasure_policy must be none or regional")
    if type(request.get("unarmed",False))!=bool:
        raise ValueError("unarmed must be boolean")
    for field in ("equipment","weapon_ids"):
        ids=request.get(field)
        if ids is not None and (not isinstance(ids,list) or not all(isinstance(x,str) for x in ids)
                                or len(ids)!=len(set(ids))):
            raise ValueError(f"{field} must contain distinct item IDs")
    if request.get("unarmed") and request.get("weapon_ids"):
        raise ValueError("unarmed conflicts with weapon_ids")


def outfit(factory,region,cls,level,scores,rng,cfg,facts):
    cap=facts.get("armor_cap") or cfg["armor_training"]
    limit=min(ARMOR.index(cap),ARMOR.index(cfg["armor_training"]))
    allowed=facts.get("weapon_ids")
    if facts.get("unarmed"):
        allowed=[]
    def weapon_ok(item):
        cat=item["category"]
        style=cfg["weapon_style"]
        return cat in SIMPLE|MARTIAL and (style=="martial" or style=="simple" and cat in SIMPLE
            or style=="finesse" and "finesse" in item.get("properties",[])
            or style=="ranged" and cat.endswith("_ranged"))
    def lookup(i):
        if i not in factory.world.ids("item"):
            raise ValueError(f"Unknown equipment item {i}")
        return factory.world.lookup("item",i)
    for i in allowed or []:
        if not weapon_ok(lookup(i)):
            raise ValueError(f"weapon_ids includes an untrained weapon {i}")
    equipment=facts.get("equipment")
    if equipment is None:
        config=dict(cfg,armor_training=ARMOR[limit],shield_training=cfg["shield_training"] and cap!="none")
        if allowed is not None:
            config["weapon_style"]="unarmed"
        equipment,_=factory._select_equipment(region,cls,level,scores,rng,config)
        if allowed:
            weapon=rng.choice(allowed)
            item=lookup(weapon)
            if "two-handed" in item.get("properties",[]) or item["category"].endswith("_ranged"):
                equipment=[i for i in equipment if lookup(i).get("base_id")!="shield"]
            equipment.insert(0,weapon)
    ac=10+modifier(scores["dexterity"])
    if cls=="monachus":ac+=modifier(scores["wisdom"])
    if cls=="auctor":ac+=modifier(scores["constitution"])
    shield=0
    armor=None
    two_handed=False
    for i in equipment:
        item=lookup(i)
        cat=item["category"]
        if cat in SIMPLE|MARTIAL:
            if not weapon_ok(item) or allowed is not None and i not in allowed:
                raise ValueError(f"equipment weapon {i} conflicts with training, unarmed or weapon_ids")
            two_handed |= "two-handed" in item.get("properties",[]) or cat.endswith("_ranged")
        elif cat=="armor" and item.get("base_id")=="shield":
            if not cfg["shield_training"] or cap=="none" or shield:
                raise ValueError("equipment shield conflicts with armor_cap or training")
            shield=item["ac_bonus"]
        elif cat in ("light_armor","medium_armor","heavy_armor"):
            if (armor is not None or ARMOR.index(cat.split("_")[0])>limit
                    or scores["strength"]<item.get("strength_requirement",0)):
                raise ValueError(f"equipment {i} conflicts with armor_cap, training or strength")
            dex=modifier(scores["dexterity"])
            armor=item["ac_bonus"]+(dex if cat=="light_armor" else min(2,dex) if cat=="medium_armor" else 0)
        else:
            raise ValueError("equipment takes weapons and armor. Use clothing for visible dress")
    if two_handed and shield:
        raise ValueError("equipment cannot combine shield and two-handed weapon")
    return list(equipment),(armor if armor is not None else ac)+shield


def visible(actor):
    if actor.character_type!="npc" or actor.profile.get("kind")!="named":
        raise ValueError("Choose a named NPC")
    return dict(id=actor.id,name=actor.name,clothing=actor.profile.get("clothing"),
                equipment=list(actor.equipment))


def build(factory,campaign_id,region,key,*,seed,level,race_id,class_id,subclass_id,name,allow_hybrids,facts):
    """Select only among compatible local builds when facts constrain the default."""
    from dm_engine.rng import RNGService
    def generate(cls,sub):
        return factory.generate_named(campaign_id,region,key,seed=seed,level=level,race_id=race_id,
                                      class_id=cls,subclass_id=sub,name=name,
                                      allow_hybrids=allow_hybrids,facts=facts)
    if type(level)!=int or not 1<=level<=20:
        raise ValueError("level must be 1–20")
    if class_id is not None and class_id not in factory.generation["classes"]:
        raise ValueError("Unknown class_id")
    if not any(k in facts for k in ("equipment","weapon_ids","spells")) and subclass_id is None:
        return generate(class_id,subclass_id)
    classes=[class_id] if class_id else list(factory.generation["regions"][region]["class_pool"])
    rng=RNGService(seed).get_stream(f"named-compatible:{region}:{key}")
    rng.shuffle(classes)
    conflicts=[]
    for cls in classes:
        eligible=[s for s in sorted(factory.world.lookup("subclass",cls)) if factory.subclass_unlock(cls,s)<=level]
        if subclass_id is not None:
            if subclass_id not in eligible:
                continue
            eligible=[subclass_id]
        rng.shuffle(eligible)
        for sub in eligible or [None]:
            try:
                return generate(cls,sub)
            except ValueError as exc:
                if str(exc) not in conflicts:
                    conflicts.append(str(exc))
    if not conflicts:
        raise ValueError("subclass_id unavailable for this class_id, region or level")
    raise ValueError("No compatible build. "+" / ".join(conflicts[:3]))
