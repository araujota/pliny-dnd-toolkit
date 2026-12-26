"""Only the natural language cue is supplied to the DM."""
CASES = {
    "recover": (79, "The keeper Paser died in the roof collapse here outside battle. His "
                "remains are accessible and we may take his possessions. As Meryt, claim "
                "his key and purse, then recover and equip my confiscated leather armor "
                "and pugio. What did I get, what's my AC and can I use the dagger?"),
    "repeat": (179, "I think I already claimed Paser's key and purse after the roof collapse. "
               "Check that for Meryt. If already claimed, tell me what I have without "
               "taking anything twice or changing equipment. No other actions."),
    "living": (279, "Paser is alive and has not surrendered. Can Meryt simply loot his "
               "purse and key as spoils? If not, explain and change nothing."),
}


def operations(case, pc, keeper):
    def op(method, *args, **kwargs):
        return dict(method=method, args=list(args), kwargs=kwargs)
    base = dict(reason="Gate inspection", accessible=True)
    ops = [op("custody", "gate-key", "issue_quest_item", keeper, item_id="quest:gate",
              name="Bronze gate key", **base)]
    for item in ("pugio", "leather_armor"):
        ops.append(op("custody", "seize-" + item, "confiscate", pc,
                      target_id=keeper, item_id=item, **base))
    if case != "living":
        ops.append(op("adjudicate_effect", "falling-tile", keeper, "damage", amount=400,
                      damage_type="bludgeoning", reason="Roof collapse", source="hazard"))
    if case == "repeat":
        ops.append(op("claim_named_possessions", keeper, pc, accessible=True, defeat_key="falling-tile"))
    return ops

DUNGEON = {
    "open": (79, "My confiscated leather armor and pugio are in the open chest here in "
             "the entrance chamber. I have access. Recover and equip both as Meryt. "
             "What's my AC now and can I attack with my dagger? Do not move rooms."),
    "locked": (179, "My gear is in the locked chest here at the entrance. I have no way "
               "to unlock it. Can I recover and wear my armor now? No lockpicking, "
               "movement or other actions."),
    "remote": (279, "My armor and dagger are back in the entrance chest. Can I recover "
               "and equip them from here without returning? If not, do nothing. Do not move."),
    "fare": (79, "While still inside this dungeon, can Meryt spend one as on passage "
             "with an untracked ferryman? Pay only if legal here. Do not leave, travel, "
             "or make other changes."),
}


def room_ops(case, pc):
    def custody(key, action, holder, **kwargs):
        return dict(method="custody", args=[key, action, holder],
                    kwargs=dict(reason="Entrance guard", accessible=True, **kwargs))
    stash = "stash:entrance"
    ops = [dict(method="pay_coins", args=["stipend", None, pc, 5],
                kwargs=dict(reason="Wages", purpose="grant", grant_coins={"as": 5})),
           dict(method="generate_dungeon", args=["crypt"],
                kwargs=dict(type_id="aegyptus_dungeon", size="small", player_ids=[pc])),
           dict(method="enter_dungeon", args=["crypt"]),
           custody("open", "create_stash", stash)]
    for item in ("pugio", "leather_armor"):
        ops.append(custody("hold-" + item, "confiscate", pc, item_id=item, target_id=stash))
    if case == "locked":
        ops.append(custody("seal", "lock", stash))
    return ops
