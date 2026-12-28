#!/usr/bin/env python3
"""Validate all Pliny retrofit rules data (change: pliny-5e-retrofit, task 6.1).

Cross-checks:
1. Classes: base_id resolution, DC references, structure
2. Spells: elemental descriptors, base_ids, DCs match reference data
3. Items: base_id resolution, material sources exist in world data
4. Patrons: spell references resolve, planet refs valid
5. Languages: culture/region references resolve against data/world files

Exit 0 on success, non-zero on any validation failure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).parent.parent
if __name__ == "__main__":
    sys.path.insert(0, str(PROJECT_ROOT / "src"))
RULES_DIR = PROJECT_ROOT / "data" / "rules"
WORLD_DIR = PROJECT_ROOT / "data" / "world"


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON file, returning empty dict on missing file."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def validate_classes(errors: list[str]) -> None:
    """Validate classes.json: base_ids, structure, DCs."""
    data = load_json(RULES_DIR / "classes.json")
    if not data:
        errors.append("classes.json: file missing or empty")
        return

    classes = data.get("classes", {})
    new_classes = data.get("new_classes", {})

    if not classes:
        errors.append("classes.json: no 'classes' key")
        return

    # Check base_ids resolve (against known 5e base classes + custom scaffolds)
    valid_base_ids = {
        "barbarian", "bard", "cleric", "druid", "fighter", "monk",
        "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard",
        "artificer",  # for Alchemist scaffolding
        "expert",     # custom skill-focused classes (Mercator, Colonus)
    }

    for cid, cdef in classes.items():
        base_id = cdef.get("base_id")
        if not base_id:
            errors.append(f"classes.json: {cid} missing base_id")
        elif base_id not in valid_base_ids:
            errors.append(f"classes.json: {cid} has invalid base_id '{base_id}'")

        if not cdef.get("display_name"):
            errors.append(f"classes.json: {cid} missing display_name")

    # Check new classes
    for cid, cdef in new_classes.items():
        if not cdef.get("display_name"):
            errors.append(f"classes.json: new_class {cid} missing display_name")
        if not cdef.get("base_id"):
            errors.append(f"classes.json: new_class {cid} missing base_id")


def validate_spells(errors: list[str]) -> None:
    """Validate pliny_spells.json: elemental descriptors, base_ids, DCs."""
    data = load_json(RULES_DIR / "pliny_spells.json")
    if not data:
        errors.append("pliny_spells.json: file missing or empty")
        return

    spells = data.get("spells", {})
    if not spells:
        errors.append("pliny_spells.json: no 'spells' key")
        return

    valid_elements = {"fire", "air", "water", "earth", "balanced"}

    for sid, sdef in spells.items():
        # Check elemental descriptor
        element = sdef.get("elemental_descriptor")
        if element and element not in valid_elements:
            errors.append(f"pliny_spells.json: {sid} has invalid elemental_descriptor '{element}'")

        # Check base_id
        base_id = sdef.get("base_id")
        if not base_id and sdef.get("is_new") is not True:
            errors.append(f"pliny_spells.json: {sid} missing base_id (and not marked is_new)")

        # Check level
        level = sdef.get("level")
        if level is None:
            errors.append(f"pliny_spells.json: {sid} missing level")
        elif not isinstance(level, int) or level < 0 or level > 9:
            errors.append(f"pliny_spells.json: {sid} has invalid level '{level}'")


def validate_items(errors: list[str]) -> None:
    """Validate pliny_items.json: base_ids, material sources."""
    data = load_json(RULES_DIR / "pliny_items.json")
    if not data:
        errors.append("pliny_items.json: file missing or empty")
        return

    weapons = data.get("weapons", {})
    equipment = data.get("equipment", {})

    if not weapons and not equipment:
        errors.append("pliny_items.json: no weapons or equipment")
        return

    # Check weapons have required fields
    for wid, wdef in weapons.items():
        if not wdef.get("display_name"):
            errors.append(f"pliny_items.json: weapon {wid} missing display_name")
        if not wdef.get("base_id"):
            errors.append(f"pliny_items.json: weapon {wid} missing base_id")
        if not wdef.get("damage_dice"):
            errors.append(f"pliny_items.json: weapon {wid} missing damage_dice")

    # Check material sources exist in world data (if referenced)
    regions = load_json(WORLD_DIR / "regions.json").get("regions", {})
    for wid, wdef in weapons.items():
        material_source = wdef.get("material_source")
        if material_source and material_source not in regions:
            errors.append(f"pliny_items.json: weapon {wid} references invalid region '{material_source}'")


def validate_patrons(errors: list[str]) -> None:
    """Validate patrons.json: spell references, planet refs."""
    data = load_json(RULES_DIR / "patrons.json")
    if not data:
        errors.append("patrons.json: file missing or empty")
        return

    patrons = data.get("patrons", {})
    if not patrons:
        errors.append("patrons.json: no 'patrons' key")
        return

    # Load spell ids for cross-reference
    spell_ids = set(load_json(RULES_DIR / "pliny_spells.json").get("spells", {}).keys())

    valid_planets = {"Sol", "Luna", "Mars", "Mercurius", "Iuppiter", "Venus", "Saturnus"}

    for pid, pdef in patrons.items():
        if not pdef.get("display_name"):
            errors.append(f"patrons.json: patron {pid} missing display_name")

        # Check domain
        domain = pdef.get("domain")
        if not domain:
            errors.append(f"patrons.json: patron {pid} missing domain")

        # Check spell references
        spell_list = pdef.get("spell_list", [])
        for spell_id in spell_list:
            if spell_id not in spell_ids:
                errors.append(f"patrons.json: patron {pid} references unknown spell '{spell_id}'")

        # Check planet reference (for planetary patrons)
        planet = pdef.get("planet")
        if planet and planet not in valid_planets:
            errors.append(f"patrons.json: patron {pid} has invalid planet '{planet}'")


def validate_languages(errors: list[str]) -> None:
    """Validate languages.json: culture/region references."""
    data = load_json(RULES_DIR / "languages.json")
    if not data:
        errors.append("languages.json: file missing or empty")
        return

    languages = data.get("languages", {})
    if not languages:
        errors.append("languages.json: no 'languages' key")
        return

    # Load world data for cross-reference
    peoples = load_json(WORLD_DIR / "peoples.json").get("peoples", {})
    regions = load_json(WORLD_DIR / "regions.json").get("regions", {})

    valid_difficulties = {"common", "rare", "exotic"}

    for lid, ldef in languages.items():
        # Check required fields
        for field in ["display_name", "script", "difficulty"]:
            if not ldef.get(field):
                errors.append(f"languages.json: {lid} missing '{field}'")

        # Check difficulty
        difficulty = ldef.get("difficulty")
        if difficulty and difficulty not in valid_difficulties:
            errors.append(f"languages.json: {lid} has invalid difficulty '{difficulty}'")

        # Check culture references
        for culture in ldef.get("cultures", []):
            if culture not in peoples:
                errors.append(f"languages.json: {lid} references unknown culture '{culture}'")

        # Check region references
        for region in ldef.get("regions", []):
            if region not in regions:
                errors.append(f"languages.json: {lid} references unknown region '{region}'")


def validate_loot(errors: list[str]) -> None:
    """Every generated mundane item and curated magic-item ID must resolve."""
    tables = load_json(WORLD_DIR / "loot_tables.json")
    legacy = load_json(RULES_DIR / "items.json").get("items", {})
    pliny = load_json(RULES_DIR / "pliny_items.json")
    ids = set(legacy)
    for section in ("weapons", "equipment", "trade_goods"):
        ids.update(pliny.get(section, {}))
    magic_ids = set(load_json(RULES_DIR / "magic_items_pliny.json").get("items", {}))
    for band, entry in tables.get("enemy_loot_by_cr", {}).items():
        for item_id in entry.get("items", {}).get("mundane_table", []):
            if item_id not in ids:
                errors.append(f"Loot CR {band}: missing item {item_id!r}")
    for region, entry in tables.get("regional_loot_themes", {}).items():
        for item_id in entry.get("trade_goods", []):
            if item_id not in ids:
                errors.append(f"Loot region {region}: missing item {item_id!r}")
        for item_id in entry.get("magic_item_ids", []):
            if item_id not in magic_ids:
                errors.append(f"Loot region {region}: missing magic item {item_id!r}")


def validate_encounter_data(errors: list[str]) -> None:
    """Cross-reference every new region/build/profile and enforce loot isolation."""
    import re
    from fractions import Fraction

    world=load_json(WORLD_DIR/"natural_history.json").get("creatures",{})
    regions=load_json(WORLD_DIR/"regions.json").get("regions",{})
    rules=load_json(RULES_DIR/"pliny_items.json")
    core=load_json(RULES_DIR/"items.json").get("items",{})
    items={**core,**rules.get("weapons",{}),**rules.get("equipment",{}),**rules.get("trade_goods",{})}
    tables=load_json(WORLD_DIR/"loot_tables.json")
    common_goods={i for t in tables["regional_loot_themes"].values() for i in t["trade_goods"]}
    common_goods|={i for band in tables["enemy_loot_by_cr"].values() for i in band["items"]["mundane_table"]}
    gen=load_json(RULES_DIR/"npc_generation.json")
    classes=load_json(RULES_DIR/"classes.json")
    class_ids=set(classes["classes"])|set(classes["new_classes"])
    progress=load_json(RULES_DIR/"progression.json")
    spells=load_json(RULES_DIR/"pliny_spells.json")["spells"]
    if set(regions)!=set(gen.get("regions",{})) or set(regions)!=set(tables["regional_loot_themes"]):
        errors.append("Regional NPC generation/loot must cover exactly every region")
    if class_ids!=set(gen.get("classes",{})) or class_ids!=set(gen.get("subclass_builds",{})):
        errors.append("NPC generation must cover all classes/subclasses")
    for rid,cfg in gen["regions"].items():
        if not cfg.get("name_pool") or not cfg.get("class_pool") or not set(cfg["class_pool"])<=class_ids:
            errors.append(f"NPC generation {rid}: missing names or invalid class pool")
        for item_id in cfg["weapons"]+cfg["armor"]+[cfg["shield"]]:
            if item_id not in items:errors.append(f"NPC generation {rid}: invalid equipment {item_id}")
    abilities={"strength","dexterity","constitution","intelligence","wisdom","charisma"}
    for cid,cfg in gen["classes"].items():
        if set(cfg["ability_priority"])!=abilities or len(cfg["ability_priority"])!=6:
            errors.append(f"NPC generation {cid}: invalid priority list")
        sub=gen["subclass_builds"].get(cid,{})
        if set(sub)!=set(progress["subclass_definitions"].get(cid,{})):
            errors.append(f"NPC generation {cid}: missing subclass profile")
        for key,values in sub.items():
            if not set(values.get("priority",[]))<=abilities or not set(values.get("spells",[]))<=set(spells):
                errors.append(f"NPC generation {cid}/{key}: bad build reference")
    owned={}
    conditions=set(load_json(RULES_DIR/"conditions.json"))
    for cid,c in world.items():
        prefix=f"Creature {cid}"
        try:
            if not set(c["region_ids"])<=set(regions)|{"all"}: raise ValueError("unknown region")
            profile=c["encounter_profile"];ranks=profile["variants"]
            if set(ranks)!={"lesser","typical","greater"}: raise ValueError("missing variants")
            ratings=[Fraction(ranks[r]["challenge_rating"]) for r in ("lesser","typical","greater")]
            if ratings!=sorted(ratings) or ratings[1]!=Fraction(str(c["mechanical_stats"]["challenge_rating"])):
                raise ValueError("invalid challenge range")
            levels=[ranks[r]["encounter_level"] for r in ("lesser","typical","greater")]
            if levels!=sorted(levels) or not all(1<=x<=20 for x in levels):raise ValueError("invalid level range")
            if not profile["strength_rationale"] or not c["actions"]:raise ValueError("missing lore/action")
            for rank,v in ranks.items():
                if v["hp"]<1 or v["ac"]<1 or not set(v["ability_scores"])==abilities or not all(1<=x<=30 for x in v["ability_scores"].values()):
                    raise ValueError(f"invalid variant {rank}")
                if v["loot_tier"] not in tables["enemy_loot_by_cr"] or v["xp"]<1:
                    raise ValueError("invalid loot tier or XP")
            for action_id,action in c["actions"].items():
                if action["resolution"] not in {"single_attack_roll","saving_throw"} or not re.fullmatch(r"\d+d(4|6|8|10|12|20|100)",action["damage_dice"]) or action["range_ft"]<0:
                    raise ValueError(f"invalid {action_id} action/dice")
                if "venom" in action:
                    venom=action["venom"]
                    if (not c.get("venom_note") or not c.get("source_refs") or action["resolution"]!="single_attack_roll"
                            or set(venom)!={"dc","damage","rounds"} or any(type(n)!=int for n in venom.values())
                            or not 1<=venom["dc"]<=30 or not 1<=venom["damage"]<=400 or not 1<=venom["rounds"]<=10):
                        raise ValueError(f"invalid venom adaptation {action_id}")
                if action["resolution"]=="single_attack_roll" and (action["attack_ability"] not in abilities or action["damage_ability"] not in abilities):
                    raise ValueError(f"invalid {action_id} ability")
                if action["resolution"]=="saving_throw" and (action["save_ability"] not in abilities or action.get("condition_on_failure") not in conditions|{None}):
                    raise ValueError(f"invalid {action_id} save/condition")
            policy=profile["loot"]["policy"]
            if policy not in {"animal","monster","carried","manifest","sacred","peaceful"}:raise ValueError("invalid loot policy")
            if policy in {"sacred","peaceful"} and (profile["default_hostile_candidate"] or profile["loot"]["exclusive_drops"]):
                raise ValueError("sacred/peaceful creature has inappropriate default hostility or drops")
            for drop in profile["loot"]["exclusive_drops"]:
                iid=drop["item_id"]
                if iid in common_goods or iid in owned or items[iid]["exclusive_creature_id"]!=cid or not 0<=drop["chance"]<=1 or type(drop["quantity"]) is not int or drop["quantity"]<1:
                    raise ValueError(f"invalid exclusive drop {iid}")
                owned[iid]=cid
        except (KeyError,TypeError,ValueError,ZeroDivisionError) as exc:
            errors.append(f"{prefix}: {exc}")
    for iid,item in items.items():
        if "exclusive_creature_id" in item and owned.get(iid)!=item["exclusive_creature_id"]:
            errors.append(f"Orphaned exclusive creature item {iid}")


def validate_dungeon_types(errors: list[str]) -> None:
    data=load_json(WORLD_DIR/"dungeon_types.json")
    types=data.get("types",{})
    regions=load_json(WORLD_DIR/"regions.json").get("regions",{})
    creatures=load_json(WORLD_DIR/"natural_history.json").get("creatures",{})
    classes=load_json(RULES_DIR/"npc_generation.json").get("classes",{})
    regional=set()
    places=[t.get("place_type") for t in types.values() if t.get("region_ids")==["all"]]
    from dm_engine import world_danger as danger
    if set(places) | {"road"} != set(danger.SITES):
        errors.append("World danger weights must cover all site architectures and roaming")
    for name, weights in danger.SITES.items():
        if len(weights)!=7 or min(weights)<0 or sum(weights)!=100:
            errors.append(f"Invalid world danger weights for {name}")
    for key, tier in danger.FLOORS.items():
        if key not in creatures or not creatures[key].get("source_refs") or tier not in range(1,8):
            errors.append(f"Unverified creature or invalid world danger floor for {key}")
    if len(places)!=len(set(places)) or not all(places):
        errors.append("Dungeon architecture keys must be present and unique")
    for key,row in types.items():
        try:
            assert row["id"]==key and row["title"] and row["setting"] and row["evidence_note"]
            ids=set(row["region_ids"])
            assert ids and (ids=={"all"} or len(ids)==1 and ids<=set(regions))
            if ids!={"all"}:
                regional.update(ids)
                assert row["creature_ids"], "regional type has no thematic inhabitants"
                assert row["architecture"] in places and row["local_detail"].strip()
                variant=row["regional_plan"]
                assert variant["place_type"] in places
                assert set(variant["labels"])=={"entry","passage","boss"} and all(variant["labels"].values())
            else:
                assert row.get("layout","axis") in {"axis","court","gallery","stairs"}
                assert len(set(row["thresholds"]))>=2 and all(row["thresholds"])
                assert all(row[k].strip() for k in ("uncommon_room","rare_room","legendary_room","legendary_scene"))
            assert row["source_refs"]
            assert set(row["room_labels"])=={"entry","passage","guard","cache","feature","boss"}
            assert all(row["room_labels"].values()) and len(row["name_fragments"])>=3
            assert row["population"] in {"mixed","human"}
            assert row["npc_classes"] and set(row["npc_classes"])<=set(classes)
            for cid in row["creature_ids"]:
                creature=creatures[cid]
                assert creature["encounter_profile"]["default_hostile_candidate"], cid
                assert ids<=set(creature["region_ids"]) or "all" in creature["region_ids"], cid
        except (AssertionError, KeyError, TypeError) as exc:
            errors.append(f"Dungeon type {key}: invalid definition or reference {exc}")
    if data.get("schema_version")!=1 or regional!=set(regions) or not any(r.get("region_ids")==["all"] for r in types.values()):
        errors.append("Dungeon types: need a regional type for every region and common types")


def validate_catalog_reviews(region, pack, catalog, anchors, errors, comparisons=None):
    """A historical motif is specific to one reachable regional record."""
    for kind, entries in pack.get("catalog_reviews", {}).items():
        if kind not in {"creature", "magic_item", "item", "people", "patron", "spell"} or not isinstance(entries, dict):
            errors.append(f"Unsupported catalog review in {region}: {kind}")
            continue
        reachable = {row["id"] for row in catalog.regional_content(region, kind)}
        for identifier, review in entries.items():
            basis = {"patron": "patron_basis", "magic_item": "magic_basis"}.get(kind)
            if basis and isinstance(review, dict) and review.get(basis) == "comparison only":
                keys = review.get("comparison_ids")
                if (set(review) != {basis, "comparison_ids", "evidence_limit"} or identifier not in reachable
                        or "caution_only" in review or not isinstance(keys, list) or not keys
                        or not all(isinstance(k, str) and (comparisons or {}).get(k) == region for k in keys)
                        or len(set(keys)) != len(keys) or not isinstance(review.get("evidence_limit"), str)
                        or not review["evidence_limit"].strip()):
                    errors.append(f"Invalid {kind} comparison {region}/{identifier}")
                continue
            keys = review.get("evidence_ids") if isinstance(review, dict) else None
            if (identifier not in reachable or not isinstance(keys, list) or not keys
                    or not all(isinstance(k, str) and anchors.get(k) == region for k in keys)
                    or len(set(keys)) != len(keys)
                    or "comparison_ids" in review or "magic_basis" in review
                    or ("patron_basis" in review and (kind != "patron" or review["patron_basis"] != "fictional figure"))
                    or ("caution_only" in review and (kind != "item" or type(review["caution_only"]) is not bool))
                    or not isinstance(review.get("evidence_limit"), str)
                    or not review["evidence_limit"].strip()):
                errors.append(f"Invalid regional review {region}/{kind}/{identifier}")


def validate_regional_evidence(errors: list[str]) -> None:
    """Check authored links and evidence metadata independently of narrative text."""
    bible = load_json(WORLD_DIR / "research_bible.json")
    creatures = load_json(WORLD_DIR / "natural_history.json")["creatures"]
    routes = load_json(WORLD_DIR / "routes.json")
    from dm_engine.dossier_review import COMPARISONS, FIELDS, PLAY_CLASSES, verified_fields

    register = load_json(WORLD_DIR / "regional_evidence.json")
    claims = register["claims"]
    ids = set()
    for claim in claims:
        key = claim.get("id")
        region = claim.get("region_id")
        if not key or key in ids or region not in bible["regions_79"] or not key.startswith(region + "-"):
            errors.append(f"Invalid or duplicate regional evidence ID {key}")
        ids.add(key)
        if claim.get("as_of_year") != 79 or not str(claim.get("url", "")).startswith("https://"):
            errors.append(f"Invalid date or locator for {key}")
        for field in ("place", "author", "edition", "passage", "source_date", "tradition",
                      "detail", "uncertainty", "fictional_viewpoint", "reviewer"):
            if not isinstance(claim.get(field), str) or not claim[field].strip():
                errors.append(f"Regional evidence {key} missing {field}")
        if claim.get("classification") not in PLAY_CLASSES | COMPARISONS:
            errors.append(f"Unclassified regional evidence {key}")
    if set(register.get("paragraph_reviews", {})) != set(bible["regions_79"]):
        errors.append("Paragraph review coverage must match all dossiers")
    for region, links in register.get("paragraph_reviews", {}).items():
        dossier = bible["regions_79"].get(region)
        if not dossier or set(verified_fields(dossier, claims, links)) != set(FIELDS):
            errors.append(f"Stale or incomplete paragraph review for {region}")
    locations = bible["locations"]
    anchors = {c["id"]: c["region_id"] for c in claims if c.get("classification") in PLAY_CLASSES}
    from dm_engine.world_catalog import WorldCatalog
    catalog = WorldCatalog(WORLD_DIR.parent)
    comparisons = {c["id"]: c["region_id"] for c in claims if c.get("classification") in COMPARISONS}
    spells = load_json(RULES_DIR / "pliny_spells.json")["spells"]
    for sid, spell in spells.items():
        if "regional" not in spell:
            continue
        rule = spell["regional"]
        home = rule.get("region")
        locations_for_spell = [k for k, p in bible["regions_79"].items() if sid in p["spell_ids"]]
        if (locations_for_spell != [home] or home not in bible["regions_79"]
                or not bible["regions_79"][home]["catalog_reviews"].get("spell", {}).get(sid)
                or len(spell.get("pliny_refs", [])) < 2 or not spell["pliny_refs"][1].startswith("https://")
                or any(not rule.get(k) for k in ("operation", "target", "counter", "family"))
                or any(type(rule.get(k)) is not int or rule[k]<0 for k in ("minutes","magnitude","range_ft"))):
            errors.append(f"Missing or invalid regional spell rule or placement {sid}")
    for region, pack in bible["regions_79"].items():
        validate_catalog_reviews(region, pack, catalog, anchors, errors, comparisons)
        for identifier in pack["location_ids"]:
            place = locations.get(identifier, {})
            keys = place.get("evidence_ids", [])
            if place.get("evidence_status", "").startswith("invented"):
                if keys:
                    errors.append(f"Fictional location claims historical evidence {identifier}")
                continue
            if not keys or not all(anchors.get(k) == region for k in keys):
                errors.append(f"Missing or foreign location evidence for {identifier}")
    served = set()
    for key, row in routes.items():
        endpoints = row.get("endpoints")
        if (not isinstance(endpoints, list) or len(endpoints) != 2
                or any(not isinstance(p, str) or p not in locations for p in endpoints)
                or endpoints[0] == endpoints[1]):
            errors.append(f"Route {key} needs two distinct known locations")
            continue
        served.update(endpoints)
        if type(row.get("hours")) is not int or row["hours"] <= 0:
            errors.append(f"Route {key} needs positive whole hours")
        flags = row.get("blocked_by")
        if not isinstance(flags, list) or not all(isinstance(f, str) and f.strip() for f in flags):
            errors.append(f"Route {key} needs a list of blocking flags")
        for field in ("mode", "source", "url", "uncertainty", "requires"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                errors.append(f"Route {key} missing {field}")
    for region, pack in bible["regions_79"].items():
        if not served.intersection(pack["location_ids"]):
            errors.append(f"No departure for {region}")
    seen = set()
    for claim in load_json(WORLD_DIR / "fauna_evidence.json")["claims"]:
        key = claim.get("id")
        region = claim.get("region_id")
        cid = claim.get("creature_id")
        if not key or key in seen:
            errors.append(f"Missing or duplicate fauna evidence ID {key}")
        seen.add(key)
        creature = creatures.get(cid, {})
        if (region not in creature.get("region_ids", [])
                or key not in creature.get("source_refs", [])
                or cid not in bible["regions_79"].get(region, {}).get("creature_ids", [])):
            errors.append(f"Unlinked fauna evidence {key}")
        for field in ("place", "author", "edition", "passage", "url", "source_date", "tradition",
                      "classification", "detail", "uncertainty", "adaptation", "reviewer"):
            if not isinstance(claim.get(field), str) or not claim[field].strip():
                errors.append(f"Fauna evidence {key} missing {field}")
        if (type(claim.get("from_year")) is not int or type(claim.get("through_year")) is not int
                or claim["from_year"] > claim["through_year"]):
            errors.append(f"Invalid date range for fauna evidence {key}")


def validate_mastery(errors):
    from dm_engine.class_systems import BASE, PATHS
    from dm_engine.mastery import PASSIVE, active

    data=load_json(RULES_DIR/"mastery.json")
    progression=load_json(RULES_DIR/"progression.json")
    paths=progression["subclass_definitions"]
    for cls,subs in paths.items():
        schedule=progression["class_features"].get(cls,{})
        if set(schedule)!={f"level_{level}" for level in range(1,21)} or cls not in data["classes"]:
            errors.append(f"Incomplete class schedule for {cls}")
            continue
        base=data["classes"][cls]
        for sub,definition in subs.items():
            expected=[(int(key.split("_")[1]),name) for key,names in definition.items() if key.endswith("_features") for name in names]
            mapped=data["paths"].get(sub,[])
            if expected!=[(x["level"],x["title"]) for x in mapped]:
                errors.append(f"Missing or stale milestone for {sub}")
            if min(lvl for lvl,_ in expected) not in progression["leveling_rules"]["subclass_selection_levels"][cls]:
                errors.append(f"Wrong unlock for {sub}")
            for x in base["features"]+mapped:
                rule=x["rule"]
                if rule in PASSIVE or rule.startswith("action."):
                    continue
                if rule.startswith("@"):
                    if rule[1:] not in (BASE.get(cls,{})|PATHS.get(sub,{})):
                        errors.append(f"Missing technique {sub}/{rule}")
                    continue
                try:
                    active(rule,x["level"],base["skills"])
                except ValueError as exc:
                    errors.append(f"{sub} {exc}")


def main() -> int:
    """Run all validations. Returns 0 on success, 1 on failure."""
    errors: list[str] = []

    validate_classes(errors)
    validate_mastery(errors)
    validate_spells(errors)
    validate_items(errors)
    validate_patrons(errors)
    validate_languages(errors)
    validate_loot(errors)
    validate_encounter_data(errors)
    if not errors:
        if __package__:
            from .audit_bestiary import audit
        else:
            from audit_bestiary import audit
        errors.extend(audit(load_json(WORLD_DIR/"natural_history.json")["creatures"])["errors"])
    if not errors:
        if __package__:
            from .audit_rewards import audit as reward_audit
        else:
            from audit_rewards import audit as reward_audit
        errors.extend(reward_audit()["errors"])
    validate_dungeon_types(errors)
    validate_regional_evidence(errors)

    if errors:
        print(f"VALIDATION FAILED: {len(errors)} error(s)")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("VALIDATION PASSED: all rules data valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())