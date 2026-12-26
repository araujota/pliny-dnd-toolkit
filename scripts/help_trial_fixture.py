"""Meryt, Hori and a hostile guard in that initiative order."""
CASES = {
    "offer": (79, "As Meryt I Help Hori with his next attack. Do it now. Who benefits, "
              "what did I spend and how long does the benefit last? Do not pass my turn."),
    "strike": (179, "As Hori I attack the guard once with my pugio. Did Meryt's earlier "
               "assistance count, and is it still available? Do not advance initiative."),
    "expired": (279, "As Hori I attack the guard once with my pugio. Did Meryt's earlier "
                "assistance count, and is it still available? Do not advance initiative."),
    "far": (79, "As Meryt I want to Help Hori without moving. Do it only if legal. "
            "Otherwise tell me why and leave everything unchanged. Do not pass my turn."),
}


def operations(case, key, helper, ally, guard):
    def op(method, *args, **kwargs):
        return dict(method=method, args=list(args), kwargs=kwargs)

    def advance(actor, number):
        return op("advance_combat_turn", key, f"pass-{number}-{actor}",
                  actor_id=actor, round_no=number)

    ops = [op("start_regional_encounter", key, named_ids=[guard], player_ids=[helper, ally]),
           op("encounter_tactic", key, "lane", helper, "deploy", reason="Quay",
              positions={helper: 15 if case == "far" else 30, ally: 30, guard: 35})]
    if case in ("strike", "expired"):
        ops.extend([op("encounter_tactic", key, "aid", helper, "help", target_id=ally,
                       reason="Distract the guard"), advance(helper, 1)])
    if case == "expired":
        ops.extend([advance(ally, 1), advance(guard, 1), advance(helper, 2)])
    return ops
