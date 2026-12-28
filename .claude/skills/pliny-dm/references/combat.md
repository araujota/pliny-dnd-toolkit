# Encounter decisions

Before outdoor initiative read `{"method":"assess_danger","args":["ford"],"kwargs":{"options":{"player_ids":["pc-id"]}}}` with the real key and exact intended start options. Set boss=true alongside options for a named boss. Reuse that key and those options for the matching start. Never fish for kinder rolls. Use danger_tier 1–7 only for established fiction. Sacred beings require an actual cause for hostility.

If warn_before_commitment, signal the danger plainly in the fiction before a player commits. A single blow can threaten the frail even when the group is strong. Allow scouting, detour, parley or withdrawal where possible. Honor informed risks and consequences. Let easy victories be quick, including credible flight or surrender. Never mint rewards by replaying a scene. Keep estimates private.

For combat spells, multiple targets, concentration and defensive reactions see [magic](magic.md). For charged alternatives see [workshops](workshops.md).

For friendly sparring or a mutual stop outdoors, use `finish_mechanical_encounter` with the encounter key, even if someone says “I yield” in practice. Check the closed encounter and unchanged XP. A hostile surrender awards victory XP and marks that opponent as surrendered. Use it only for genuine defeat. For a resumed scene read compact first and wait for its result. When current_actor, turn_usage and actors establish that the requested action was spent and give the requested numbers, explain the refusal and stop. Skip the full encounter in this case. Do not infer what spent the action from its mode. Except for simple turn endings and first aid below, for missing details or to take an action, read encounter with the actual encounter key. Check turn_usage for the current actor and round. A null action or bonus means that resource is unspent. A spent action prevents casting another action spell even with slots left. Only weapon mode permits further weapon attacks up to weapon_limit. Still verify conditions, costs and target. Deploy positions before any action or bonus action.

## End one turn

For an explicit turn end without movement or other actions, use compact before and after. Skip full encounter when ongoing is present and ongoing_more is false on both reads. Each ongoing entry gives the raw amount, target, relevant defenses, caster if sustained, and remaining target turn ends. Do not infer a hazard’s origin from its key. If the source matters, effects overflow, or the fight closes, check encounter. Use current_actor and round once at the read revision:

```json
{"method":"advance_combat_turn","args":["ENCOUNTER","UNIQUE_END_KEY"],"kwargs":{"actor_id":"CURRENT_ACTOR","round_no":1}}
```

Replace 1 with the current round. Read ticks for adjusted damage and concentration, then confirm actual HP, ongoing and the next actor. Do not replay the damage or spend another slot. Stop before the next action.

- **Combat:** `start_regional_encounter`, `start_named_boss_encounter`, or `start_dungeon_encounter`, then `read encounter` to see participant IDs, actions, state, current actor and round. Pick permitted action and target from actual sheet; use committed positions when deployed, otherwise establish distance from the narrated scene. `resolve_combat_action` needs encounter key, action key, actor ID, target ID, exact action ID, `distance_ft`. Consume actual slot/ammo/uses and show actual roll, HP/condition result. Use `advance_combat_turn` for live current actor+round only after legal actions; do not advance if combat already ended. AI controls enemy turns with real available actions; no fudging or endless retries until a favorable roll. Use `finish_mechanical_encounter` only for actual disengagement, not to fake victory. Death/defeat interpretation is narrator responsibility; don't resurrect or invent mechanics not implemented.

## Adjudicated effects

Use `resolve_combat_action` whenever the action exists. Only use `adjudicate_effect` for an independently established effect with no typed resolution. Supply a stable event key, target ID and effect as positional arguments. Keywords must include the source category, a concrete reason and the active encounter_key during combat. Never use this to invent a win, override a failed roll or edit HP directly.

- A hazard permits damage with a recognized damage_type and positive amount, or a condition with its catalog ID and 1–10 rounds in combat.
- An unmodelled ability uses source `ability`, current source_actor_id and the same damage or condition fields, or healing for an ally. It spends the action. Include slot_level for a spell cost.
- An established recovery permits healing or restore_slot. A quiet ritual may spend_slot. Specify the tier with slot_level. One slot changes per event.
- Outside combat use only reachable actors in the current region outside dungeons. Stop for defeated targets. During combat read encounter after the receipt. hp_at_start is historical. Use actors[id].hp_current for live HP. Never repeat victory XP or assume a defeated opponent's remains are accessible.

## Wild Shape

Read `wild_shape_forms` with the PC ID, optionally include_excluded=true. Filter with min_cr, max_cr and movement (walk, swim, climb or fly). For example, use movement="swim", max_cr=3 for river travel. Check unlocked and activation_blocks before offering a form. A level lock gives unlock_level and cr_at_unlock. Until unlocked, effective_cr_limit is null. The legacy max_cr zero is a placeholder. Do not cite a separate CR restriction before unlock. A subclass lock cannot be removed by leveling alone. For Sagittarius, fm means Feral Master. A Feral Master does not gain Circle Forms. Zero uses before unlock do not indicate spent charges. Check each movement requirement separately from CR. A false feature flag means the advertised variant is unavailable. While transformed, read form_restrictions. A known spell or an unspent slot does not permit casting in beast form. Pick only an entry with empty reasons. A conscious transformed actor may still revert at zero uses. Check can_revert and the current encounter action budget. Check creature_profile for the exact variant, senses and actions. Sizes are gameplay choices. Empty senses mean no documented special sense. Regional sightings alone do not authorize transformation. Use `wild_shape` with event key, PC ID and creature ID, or `revert_shape` with key and PC ID. In a fight include encounter_key on the acting PC's turn. Reread actor for the actual attacks. Use resolve_combat_action for the bite. Never invent a new actor or alter underlying HP yourself. Check form_ended for excess damage.

## Survival

For first aid read compact first. Its actors include side, position_ft when deployed, health and custody. Compare positions, current_actor and turn_usage.action. If staying put and these answer reach and eligibility, skip actor and encounter. For movement read encounter once to check terrain and reactions. Use this operation with actual IDs:
```json
{"method":"survival","args":["EVENT","TARGET","stabilize"],"kwargs":{"helper_id":"HELPER","encounter_key":"ENCOUNTER","reason":"First aid"}}
```
Omit encounter_key outside combat. Read rolls, roll (kept die), modifier, total and after.health. Poison imposes disadvantage. An attuned Emerald of Vitality grants Medicine advantage. Both together cancel to one die. A failed attempt still costs the action.

At a downed PC's save step use `survival` with event key, target ID, action `death_save` and a reason. Include encounter_key during combat. A new save needs a new actual step, never reroll a failed attempt. Use `injury` only for an established new injury at zero HP. Use `stabilize` with helper_id for a Medicine check or `heal` with helper_id and amount for an established recovery outside typed spells. Prefer a typed healing spell when available. On a deployed line, check positions first. Direct aid, healing by hand and rescue require a helper within five feet. Move only with permission. Spells use their own ranges. The acting ally spends an action. Stable is still zero HP. Death ends ordinary recovery.

Use `capture` with captor_id on a subdued target, or `rescue` with helper_id. A captor must be conscious, free, able to act and still participating. Check conditions, including stun. On a deployed line require five feet or less. Custody is independent of healing. Check rest changes per character for skip_reason. Never substitute an HP edit for stabilization, a save or resurrection.

For reinforcements use `encounter_tactic` with action join, the arriving actor ID, an adjacent_to participant, established accessible approach and reason. Outdoors use a local named actor. Dungeon arrivals transfer an existing non-boss from a linked unresolved room. Read first_round and refresh initiative. Keep the current turn. Use retreat on a participant's own turn for an individual exit. A dungeon party retreats together via finish_mechanical_encounter. No loot for fled enemies.

## Tactical pursuit

Use `encounter_tactic` with encounter key, stable event key, actor ID, action and a reason. For a pursuit or contested positioning, deploy before any turn with the current actor. Supply positions for every ID in feet on a 0–120 lane in increments of five. Optional difficult is a list of coordinates, cover maps coordinate strings to half, three_quarters or total, and surprised lists IDs. These are bounded toolkit adaptations of [2014 combat](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/combat). A surprised participant must advance past its first turn before reacting.

- Read battlefield.positions. Use absolute separation for distance_ft. Move to destination within speed, paying double to enter difficult ground. Dash adds speed. Disengage protects movement for the turn. Reach 0 or 120 to retreat. On exposed departure from five-foot reach the first eligible opponent in initiative order makes a melee reaction automatically, once per round. Inspect interrupted before narrating movement.
- Dodge ends at your next turn or immediately on incapacitation, restraint or a successful grapple against you. Cover still applies. Help targets an ally within five feet. Their next attack roll gains advantage. Unused Help ends at the helper’s next turn or if either participant leaves the fight. Check battlefield.help (ally ID to helper ID) and rolls.tactics.help. Grapple an enemy within five feet, escape its hold or shove it five feet away. Specify target_id for each. Each costs the action. Check success before narration. Cover adds 2 or 5 to AC and Dexterity saves, or blocks targeting.
- For a documented recurring environmental effect use recurring_hazard with the victim as actor and target_id. For an established unmodelled sustained spell use concentrate with the caster as actor, opponent target_id and slot_level. It spends the action and replaces prior concentration. Both require amount, damage_type and rounds (1–10). Inspect ticks on advance_combat_turn at the target's turn end. Damage prompts Constitution saves at DC 10 or half adjusted damage rounded down, whichever is higher. Failed saves cancel linked effects. Never roll or apply a tick again.
- On an opponent's turn use morale once at half HP or below for a DC 10 Wisdom save. Failure yields. Use surrender directly for an established voluntary yield. For intended capture declare nonlethal=true on resolve_combat_action before a melee strike. A decisive hit leaves a stable captive. Surrender, capture and retreat do not create body loot. Read the final award and exclude fleeing participants from manual rewards.

Cerastes and Amphisbaena attacks resolve their own venom saves. Inspect rolls.venom and ongoing, then ticks after advancing the victim. A failed save starts two turn-end ticks. Repeated exposure refreshes one track. For treatment use encounter_tactic action treat_venom, target_id and accessible=true with a reason. This costs an action and rolls DC 10 Medicine for self or a nearby ally. Never add a second poison hazard for the bite.

## Legendary and lair options

For an established mythic encounter, set `action_profiles=true` on start. Map creature IDs to known distances in `lair_miles`. Zero means inside the lair. Omit unknown distances. Read encounter → state.profiles by actor ID. Check regional_effect at scene entry and after resuming. The engine applies harpy wind to ranged attack rolls and the sphinx ward to Intelligence saves against stun. Adjudicate other environmental cues only when their stated triggers occur.

After advancing, before the next ordinary action, check legendary_window and then lair_window. Use `use_profile_option(encounter_key, event_key, actor_id, kind, index)` with kind legendary or lair and the zero-based option in rules. A receipt spends the option. It leaves text consequences for DM adjudication. Never infer damage or a successful save from it. Use resolve_combat_action for typed breath weapons. For an untyped limited ability on its owner's turn use kind recharge and its position in alphabetically sorted recharge_abilities. Check spent and rolls before reuse. Rest-limited powers stay spent for that encounter.

On Muse, follow [target selection and status card guidance](muse.md) for each post.
