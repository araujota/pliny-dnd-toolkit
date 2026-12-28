# Local kits, workshops and heirlooms

Use regional_workshop for local stock and bonded gear. Read the individual instance before describing a recovered weapon. Use the rewards procedure for newly found equipment.

## Recovering rewards

Use claim_enemy_loot or claim_dungeon_loot at the actual site. The engine chooses the region, danger, grade and creature table. Never roll again, add a second trophy, or claim_container_loot for a body. An inaccessible body, truce or retreat is no award. A protected guardian's token lies apart from its body. Keep sacred and peaceful encounters opt-in. Read the receipt, then use regional_workshop with the recipient to see individual powers and slots. Describe the object and any known risks in the world's language. Never expose identifiers or hidden contents.

For rolled gear and named prizes, copy the exact item_id from the owned instance. Bond outside with attune_item and a fresh short rest, then equip_item. A mask shares the helm slot. Check hand space and ammunition. Read actor after equipping. The charged action uses the item ID. A weapon also has a strike_ action which still works at zero charges. Use the returned action keys, never reconstruct them from a name. Check rolls.edge, rolls.impact and rolls.relic before describing effects. An existing bond must be released before sale or transfer. The charged attack and the strike belong to the same physical item.

A traditional seven-form workshop relic offers an attack under its item ID and an allied action under `aid_` followed by that ID. Inspect `actor` for range, recovery, purification or temporary HP. Choose one with `resolve_combat_action`. Both draw on the same attuned instance and cease at zero. Apply this to bosses as well as PCs. Check `rolls.relic` before describing the remaining charges. For pre-workshop treasures use only the automatic effects named in the guide. Check the actor for a bonded attack and its long-rest availability.

## Choosing or buying gear

Use the character’s upbringing, trade, means and service history. Ask about an unresolved origin before treating a campaign starting place as home. Offer a compact local kit alongside meaningful alternatives. In a preview build use `kit_region` with a regional ID, or supply explicit `equipment`. An explicit empty list is a choice. Keep imported weapons available for a grounded backstory. Never assume imperial equipment from a class name.

Use this read for a local stall. Omit the character ID before creation. An optional region_id previews another market without travelling.

```json
{"method":"regional_workshop","args":["PC_ID"]}
```

Check left, price_cp and source_notes. Show two or three choices. The historical sources describe material, trade or a story. The particular shop, designs, prices and powers are invented. Distinguish imported motifs from local practice. A reference to an ancient sanctuary never proves a local magical industry. Regional workshop stock is finite. Existing ordinary story purchases remain separate. Buy the listed item with buy_item and omit the price override. Relics on the discovery list are possible rewards, never freely offered merchandise.

## Making something

Read craft, missing and project first. Explain costs, hours and risks. Spend materials once through a turn with a stable event key. Example operations follow.

```json
{"method":"craft_item","args":["make-knife","PC_ID","knife"]}
{"method":"craft_item","args":["first-blackening","PC_ID","nigredo"],"kwargs":{"skill":"nature"}}
```

The named tool stays. Each attempt consumes one listed material and advances time. Check deadlines before narrating. No workshop during a journey or combat. Use target_id for service, recharge, hone and line. Set aside duplicate pieces before upgrading.

- Artifex crafts arms and armor. Mineral regions add ten percent to appraised value. Service restores one charge. Battle Smith can hone a crafted weapon for +1 to hit. Armorer can line a crafted body armor for +1 AC. The Alchemist specialty adds elixir and flash.
- The independent Alchemist can brew elixirs, distill stronger draughts, restore two charges and pursue Nigredo, Albedo, Citrinitas and Rubedo in order at one regional workshop. These are fictional game stages. Read the adjusted DC. Failure uses the materials and hours. A natural one on a failed check causes backlash. Failed Rubedo resets the project. Success produces a perfected draught.
- Use use_draught with event key, injured living PC ID and item ID outside combat. An ordinary draught restores 2d4+2, greater 4d4+4, perfected 20, capped by missing HP.
- Veil restrains, Flash blinds and Aegis provides temporary HP. Use the prepared action from the actor once through resolve_combat_action. The associated path unlocks its preparation earlier and makes it faster.

## Fighting and recovering a relic

For a named boss, check the actual actions and inventory. Look for profile.relic_id. The DM chooses when to activate that action. Announce visible clues before a consequential discharge. Check the printed range, save and remaining charges. Echo deals half on a successful save, Precision raises the DC by one, Reach adds 15 feet and Reserve adds one charge. A charged, bonded, equipped relic grants its skill bonus. Inventory details and unobserved powers stay private.

On a deployed field, encounter_tactic with disarm_relic and target_id contests an adjacent boss for a hand relic. Success transfers the unbound item immediately. For a defeated bearer use claim_enemy_loot after combat. Inspect the recovered inventory before promising rewards. A successful disarm leaves nothing of that relic to claim twice.

Use attune_item with a new rest key and then equip_item. Release before transferring or selling. Read resale and use recover_relic with the exact instance_id to buy back a sold piece locally. A spent relic can be recharged at a workshop. Never create a replacement copy.
