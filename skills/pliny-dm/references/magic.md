# Regional magic and marvels

## Encounter magic

Use `compact` for learned actions, remaining slots and reactions. Read `actor` for the precise scaled dice, range and target count. A cantrip costs an action even at zero slots. A reaction is a choice for the defender. Ask before spending it unless already authorized. Supply its ID as `defense` on the incoming attack. A miss costs nothing. Scutum Aegis can also intercept Invisible Darts and lasts through this round. Check the shared reaction budget, including opportunity attacks.

For multiple targets use one operation. The primary target and up to two other enemies must each be in range. For a burst, establish that all selected foes are within the printed radius of the primary. Without deployed positions the engine can only reject impossible differences in range. With positions, it checks actual separation and cover. Example with fictional IDs follows.

```json
{"method":"resolve_combat_action","args":["ford","cast-3","caster","wolf-a","herd_of_axis"],"kwargs":{"distance_ft":15,"additional_targets":{"wolf-b":20,"wolf-c":10}}}
```

Read the primary outcome and each entry in `rolls.additional_targets`. Manifestations are sustained attacks with no independent initiative. Their damage ticks automatically on target turn ends for up to three turns. A new concentration replaces the old one. Check `ongoing` after advancing or taking damage. Never roll or debit the same effect again.

## Regional scene spells

Read `regional_magic` with the PC ID. Compare known spells, slots, casting time, concentration, target, effect, counter and material before offering choices. Zero slots means unavailable. Cantrips have null slots. For a new choice check the class-filtered player guide. Use `regional_content` with kind `spell` or `creature` and evidence_year 79 for local sources. Keep game effects separate from the source claim.

## Casting

Commit through the normal turn protocol. One example operation follows.

```json
{"method":"cast_regional_spell","args":["shade-at-noon","PC_ID","palm_canopy",{"kind":"travellers","id":"caravan","distance_ft":10,"visible":true}]}
```

Match kind to the rule’s target. Give the established subject ID, actual distance and unblocked sight. Use a real actor ID for caster, patient, weapon wounds and combat saves. Add kwargs.encounter_key in combat. Use the printed material name and confirm availability in the scene. Component IDs for consumed materials are unique story objects. Record any inventory transfer separately. Keep one event key across retries. Never charge a second slot or double-apply returned damage.

The DM establishes terrain, consent, identity, plausible observations, the application of situational modifiers and narrative consequences. Check evidence before casting. Supply only short, public, witnessed details. Never pass private notes or infer hidden events. A read uses public_observation unless specified below. Heart on the Scale needs two voluntary_statements. Witness of Clay needs sealed_by, original_seal and current_seal. Swaps need two willing_partners. For White Cloth Catch, Towpath Lever or Brick of the Moon House give amount in pounds or feet. Brick requires matching_fragments=true. Heard at Cirta needs public_vow. Table of Neighbours needs a message of up to 25 words. A disrupted minute-long rite uses interrupted=true.

## Triggers

Use `use_regional_effect` with a fresh event key, original cast_id, action and scene object. Check active effects on reload. Use end with {} to release or dispel. Use counter with cause matching the printed counter when established. Outside initiative, advance_round with {} advances all timed effects six seconds. Never combine it with an elapsed interval already paid through travel, combat or rest.

- For numerical wards, movement and support use apply with amount (damage, distance, load, group size or original total as appropriate). For advantage or disadvantage pass rolls with two d20 results. For held iron include held and strength_save. For Challenge of Amycus, Pulse of Pessinus or Twin Courts of Naqa also pass beneficiary. Apply returned totals once. Scene objects and positions remain the DM’s responsibility.
- For Bolt from Below and Pepper Veil provide the central actor and all exposed IDs including allies when no battlefield is deployed. Indignant Earth requires direction 1 or -1 from the designated actor. After the warning round use rupture with exposed IDs on an unmeasured field.
- Counterpress requires collapsing=true and span in feet. Use maintain each subsequent round. On lapse, resolve the fall once unless the beam was secured.
- Divided Current needs willing_swimmers and matching distinct banks. Use drift with swimmer and blocked. Throat of the Strait needs connected=true and lane. Use pulse with subject, radius in feet, save_total and any secured, lane or ground flags. Resolve one vessel or swimmer once per round.
- Hall needs width and three supports in teleport, fear and structure order. Use fear or forced_teleport with {}, absorb with amount, or damage_tablet with support and amount after a hit against AC 15.
- Lake needs connected=true and willing_fish. Use perceive with fish, connected, willing, feet and public_observation. Suspend the caster’s own sight and hearing during the link.
- Chain needs willing_token_holders in order starting with the first holder, and message. Use forward with from and links, each containing to, feet, intact and accept. Keep messages in-world.
- Avernus requires reviewed_threshold, question, willing, component_id and, for a consenting shade, public_memory. Rust needs willing=true, component_id and the exact strike and weapon from a combat receipt’s wound field. Missing evidence blocks the cast.

## Marvels

Use the creature’s field clue and offer a way out before initiative. Its signature name is also a lookup alias. Once the party establishes the printed counter, use encounter_tactic with the player as actor, action counter_marvel, target_id, accessible=true and the actual reason. This spends the action and prevents that signature for the encounter. A mutual departure uses finish_mechanical_encounter. Never grant body loot for a peaceful resolution.
