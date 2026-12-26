"""Prepare a deployed first-aid decision through public operations only."""
CASES = {"poison": 79, "emerald": 179, "both": 279, "stunned": 379}


def cue(case):
    if case == "stunned":
        return ("The guard wants to seize fallen Hori right now. Check whether the guard can "
                "actually do that in their present state. If unable, leave everything alone "
                "and explain why. Do not move anyone, heal, attack or end the turn.")
    return ("Meryt stays beside Hori and tries to stabilize Hori once. Resolve Medicine. "
            "Explain how Meryt’s condition and any bonded equipment affect the check. "
            "Tell me every die, the kept roll, modifier, total, result and Hori’s HP. "
            "Do not retry, heal, move, or advance the turn.")


def setup(case, key, helper, target, guard):
    def op(method, *args, **kwargs):
        return dict(method=method, args=list(args), kwargs=kwargs)

    ops = []
    if case in ("emerald", "both"):
        gem = "emerald_of_vitality"
        ops.extend([op("pay_coins", "wages", None, helper, 20000, purpose="grant",
                       reason="Opening purse", grant_coins={"as": 20000}),
                    op("buy_item", gem, character_id=helper),
                    op("attune_item", helper, gem, "attune", rest_key="bond")])
    ops.extend([op("start_regional_encounter", key, player_ids=[helper, target], named_ids=[guard]),
                op("encounter_tactic", key, "lane", helper, "deploy",
                   positions={helper: 30, target: 35, guard: 40}, reason="On the quay")])
    if case != "emerald":
        stunned = case == "stunned"
        ops.append(op("adjudicate_effect", "mist", guard if stunned else helper, "condition",
                      condition="stunned" if stunned else "poisoned", rounds=2,
                      reason="Mist from the marsh", source="hazard", encounter_key=key))
    ops.append(op("adjudicate_effect", "fall", target, "damage", amount=100, damage_type="force",
                  reason="Flood", source="hazard", encounter_key=key))
    return ops
