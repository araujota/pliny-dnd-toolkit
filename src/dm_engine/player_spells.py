"""Explicit player selections. NPC generation pools never confer player eligibility."""
from collections import Counter
import json


def options(factory, class_id, subclass_id, level):
    policy = factory.player_spell_policy
    cfg = factory.build_config(class_id, subclass_id)
    casting = cfg["casting"]
    slots = factory.slot_table(level, casting)
    limits = policy["limits"][casting]
    pool = set(policy["classes"][class_id])
    pool.update(policy["subclasses"][class_id].get(subclass_id, []))
    secrets=0
    if subclass_id=="college_of_lore":
        if level>=6:pool.add("frigus_salamandrae");secrets+=1
        if level>=14:pool.add("lapis_ignis");secrets+=1
    cantrip=int(subclass_id in ("light_domain","circle_of_the_lands","circle_of_the_sea") and level>=factory.subclass_unlock(class_id,subclass_id))
    grants = policy["grants"].get(class_id, {}).get(subclass_id, [])
    allowed = sorted(s for s in pool.union(grants)
                     if factory.world.lookup("spell", s)["level"] in (0, *slots))
    return {"version":policy["version"], "eligible":allowed,
            "granted":sorted(set(grants).intersection(allowed)),
            "cantrips":limits["cantrips"]+cantrip, "leveled":limits["leveled"][level-1]+secrets}


def assess(factory, class_id, subclass_id, level, entries, *, strict=False):
    """Keep conflicts visible to old saves, without granting disputed actions."""
    choices = options(factory, class_id, subclass_id, level)
    known, conflicts, counts = [], [], Counter()
    if not isinstance(entries, list):
        raise ValueError("Spell choices must be a list")
    if entries:
        ids = set(factory.world.ids("spell"))
        aliases = {factory.world.lookup("spell", k).get("base_id"):k for k in ids
                   if factory.world.lookup("spell", k).get("base_id")}
    for index, entry in enumerate(entries):
        raw = entry.get("spell_id") if isinstance(entry, dict) else entry
        sid = aliases.get(raw, raw) if isinstance(raw,str) else None
        if sid not in ids:
            error = "unknown spell"
        elif sid in known:
            error = "duplicate spell or alias"
        elif sid not in choices["eligible"]:
            error = "unavailable for class, subclass or level"
        else:
            bucket = "leveled" if factory.world.lookup("spell",sid)["level"] else "cantrips"
            if sid not in choices["granted"]:
                counts[bucket] += 1
            if counts[bucket] <= choices[bucket] or sid in choices["granted"]:
                known.append(sid)
                continue
            error = f"{bucket} selection limit {choices[bucket]} exceeded"
        conflicts.append({"index":index, "spell":raw, "reason":error})
    if strict and conflicts:
        raise ValueError(f"Invalid spell choices: {conflicts}. Eligible: {choices['eligible']}")
    known += [sid for sid in choices["granted"] if sid not in known]
    ability = factory.build_config(class_id,subclass_id)["spellcasting_ability"]
    return {**choices, "known":known, "executable":sorted(factory.spell_actions(known,ability)),
            "regional_casts":sorted(s for s in known if factory.world.lookup("spell",s).get("regional")),
            "conflicts":conflicts}
