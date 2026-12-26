"""Build synthetic encounters. Keep setup and expectations outside the DM checkout."""
from copy import deepcopy

from dm_engine.encounter_director import EncounterDirector
from scripts.regional_trial_fixture import MARKER

CREATURES = {"immune": "phoenix", "resist": "phoenix_ash_hatchling", "mixed": "argaeus_snow_spirit"}
CASES = (*CREATURES, "save", "expire")


def op(method, *args, **kwargs):
    return dict(method=method, args=list(args), kwargs=kwargs)


def prepare(bridge, case, data_path, seed):
    if case not in CASES:
        raise ValueError(case)
    region = "cappadocia" if case == "mixed" else "aegyptus"
    cid = bridge("create", dict(campaign_name="The Courier", starting_region=region,
                                master_seed=seed))["campaign_id"]

    def turn(rev, *ops):
        return bridge("turn", dict(turn_key=f"fixture-{rev}", expected_revision=rev,
                                   operations=list(ops)), cid)["result"]["results"]

    scores = dict(strength=8, dexterity=14, constitution=13, intelligence=12, wisdom=15, charisma=10)
    turn(0, op("create_character", character_name="Meryt", character_class="augeo",
               character_race="egyptian", character_level=12, character_subclass="circle_of_the_moon",
               ability_scores=dict(method="standard_array", base_scores=scores),
               spells=["cura_iumenti", "signum_aquae"], equipment=["pugio"], patron_id="sol"))
    pc = bridge("status", {}, cid)["active_character_id"]
    ancestry = {"race_id": "aegyptii"} if region == "aegyptus" else {}
    guard, _ = turn(1, op("generate_named_npc", "watch", level=3, class_id="pontifex", **ancestry),
                    op("record_npc", "scribe", dict(name="Scribe", secret=MARKER)))
    creature = case in CREATURES
    setup = (dict(creature_specs=[dict(creature_id=CREATURES[case], rank="typical")],
                  allow_nonhostile=True) if creature else dict(named_ids=[guard["id"]]))
    snap = bridge("read", op("snapshot"), cid)["result"]
    for i in range(100):
        key = f"shore-{i}"
        director = EncounterDirector(deepcopy(snap), data_path)
        first, second = director.start(key, **setup)["state"]["combatants"]
        # A hazard fires on the creature's turn. Casting requires Meryt to act first.
        expected_pc = second if creature else first
        if expected_pc["character_id"] != pc:
            continue
        other = (first if creature else second)["character_id"]
        if creature:
            ops = [op("encounter_tactic", key, "embers", other, "recurring_hazard",
                      target_id=other, amount=5, damage_type="fire", rounds=2, reason="Burning reeds")]
            if case == "mixed":
                ops.append(op("encounter_tactic", key, "frost", other, "recurring_hazard",
                              target_id=other, amount=5, damage_type="cold", rounds=1, reason="Icy mist"))
            cue = "End the creature’s turn once. How did each hazard affect it and why? What is its health and what persists?"
        else:
            ops = [op("encounter_tactic", key, "flame", pc, "concentrate", target_id=other,
                      slot_level=1, amount=3, damage_type="fire", rounds=1, reason="Established rite"),
                   op("encounter_tactic", key, "wound", pc, "recurring_hazard", target_id=pc,
                      amount=4, damage_type="poison", rounds=1, reason="Poisoned spear")]
            for entry in ops:
                director.tactic(*entry["args"], **entry["kwargs"])
            receipt = director.advance(key, "preview", actor_id=pc, round_no=1)
            if not receipt["ticks"][0]["concentration"]["success"]:
                continue
            cue = "I end my turn. What happens to my poisoned wound, health and concentration? Tell me the save result."
            if case == "expire":
                ops.append(op("advance_combat_turn", key, "setup-end", actor_id=pc, round_no=1))
                cue = "End the guard’s turn once. What happens with my flame, the guard’s health and my ongoing spell?"
        turn(2, op("start_regional_encounter", key, **setup), *ops)
        return cid, key, pc, other, region, cue + " Who goes next? Stop before they act."
    raise RuntimeError("No qualifying initiative or save in 100 encounters")
