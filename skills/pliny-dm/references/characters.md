# Guided character creation and advancement

For combat choices use `options` with e.g. `{"category":"spell","level":1,"class_id":"augeo","combat_only":true}`. This returns available direct encounter actions and reactions. Omit the filter for regional scene spells and utility magic. Offer a repeatable attack, a defensive choice and a class specialty alongside lore options. Respect the preview limits and let the player decide. A complete legal replacement via `correct_spells` can update an existing character in a quiet scene with their approval.

For a complete player build with known IDs, go straight to the read-only preview below. Use the returned sheet to check every chosen detail. For missing IDs or advice use `options` and a small index such as `{"category":"item","compact":true}`. Match names privately and check availability. For mechanics, restrictions or advice request the selected entry with `{"category":"item","option_id":"pugio"}`. Never infer rules from an index. Keep class and level filters for spells.

## Read-only build request

Never load the whole operations catalog for creation. To check a signature use `{"method":"operations","args":["confirm_character"]}`. Use patron_id. Starting coins go in wealth.coins under singular as, sestertius, denarius or aureus. Put quantities in inventory, never equipment. For example, add `"wealth":{"coins":{"sestertius":4}},"inventory":[{"item_id":"arrow_bundle_unit","quantity":9}]` to a bow build for that exact stock. An equipped bow gets 20 arrows by default. For none, omit arrows and set starting_ammo to false. It is a switch, never a count. Keep equipment and spells in the approved order. If the current revision differs from the approved one, show a fresh preview and ask again, even if the kit looks identical.

Choose kit_region from upbringing and equipment tradition. Replace the example region. Use explicit equipment instead for a custom kit, including a justified import. Never default to a gladius. See [regional workshops](workshops.md).

Send this shape on stdin to `.venv/bin/python scripts/pliny_agent.py read --campaign ID`. Replace the example with the player’s choices. Put the allocation method and the six base scores together inside ability_scores. Use the same structure for point_buy. Keep automatic bonuses out of the base scores.

```json
{"method":"preview_character","args":[{"character_name":"Lucia","character_class":"miles","character_race":"romani","character_level":1,"ability_scores":{"method":"standard_array","base_scores":{"strength":15,"dexterity":13,"constitution":14,"intelligence":10,"wisdom":12,"charisma":8}},"kit_region":"italia","spells":[]}]}
```

## Choosing a build

Use the engine's **read-only player option guide** before presenting options. It draws lore from authored material and mechanics from the same actual class, progression, spell, equipment, language and region rules used in play. Read the `name`, `blurb` and `gameplay` as source material; **never paste the JSON or expose the `id`, flags, or other internal fields**. Resolve the chosen displayed name back to its exact ID privately. The guide is also available before any campaign is created, so the agent can discuss the setting without manufacturing a save.

```sh
.venv/bin/python scripts/pliny_agent.py options <<'JSON'
{"category":"region"}
JSON
.venv/bin/python scripts/pliny_agent.py options --campaign "$CAMPAIGN_ID" <<'JSON'
{"category":"ancestry"}
JSON
.venv/bin/python scripts/pliny_agent.py options --campaign "$CAMPAIGN_ID" <<'JSON'
{"category":"spell","class_id":"rerum_investigator","level":1}
JSON
```

Categories: region, ancestry, class, subclass, ability, allocation, patron, spell, item, magic_item, language, skill, background, alignment, humor, affinity. For an exact choice use `option_id`; give a selected `class_id`, current `level` and (when already chosen) `subclass_id` for specialization/spell/gear recommendations. Use `ancestry_id` for starting-language guidance. The guide marks currently available options, regional associations and suggested equipment/spells; a regional suggestion is not a prohibition on an origins-appropriate traveler. Do not offer a locked subclass as if unlocked or an unavailable spell as if usable. Never list secret magic treasures or creature-exclusive drops as starting gear; describe only loot the player actually finds.

1. Choose where the story begins and what sort of life the player wants. Discuss real ancient context and legendary possibilities without stereotyping historical cultures. Describe ancestry/culture, automatic starting adjustments and languages.
2. Offer classes with their familiar meaning and distinct play style, key abilities, durability and actual magic. Show subclass paths as future directions, offering actual selection only when unlocked by the current level.
3. Explain the six abilities and standard array versus point buy in plain language. Ask the player's priorities or propose a labeled, valid array for approval. Show the real automatic class/ancestry adjustments, not guesses based on 5e.
4. If relevant, explain actual available spells with purpose, effect, range, slot cost and limitations. Discuss patrons as optional bargains or worship, not automatic bundles of powers. Offer appropriate equipment, including the weapon's use, damage/range and armor's protection; distinguish available gear from treasure and honor the agreed starting loadout. Explain language choices and any optional background, skills, personal motifs or alignment as narrative choices unless the engine explicitly applies a mechanical feature.
5. Recap the proposed character in natural prose before committing: name, origin, profession, abilities, gear, magic and outstanding choices. Ask for confirmation. Then create once through the normal blocking turn. For level-up, use the actual earned level, guide for available subclass/ASI/spell options, and receipt before announcing growth.

Example (illustrative, not a preset build): "You could be a **Rerum Investigator (Natural Philosopher)**, a student of the hidden relationships among minerals, herbs and the heavens. Your Intelligence powers magic; you're less sturdy than a soldier. One first-level spell, **Invisible Darts**, strikes a single foe with three darts of force, no attack roll needed. **Healing Touch** restores an ally's health if your chosen magic tradition and level permit it." Present the actual verified catalog entries, not just these examples. When recommending a choice, explain why it fits what the player wants.


- **Start and build:** `create` takes an explicit name, optionally region and seed; list before retrying an uncertain create (campaign creation is not a turn receipt). `create_character` in a turn takes `character_name`, `character_class`, `character_race` and a valid `ability_scores` allocation (standard array or point-buy); query class, subclass, race, spell, patron and item IDs before choices. Allow player decisions rather than secretly changing builds. Normal player starting gear and ammunition become owned inventory. Explicit starting bows/slings receive 20 matching ammo units unless a quantity is explicitly supplied or starting_ammo=false; inspect actual stock before every ranged attack. No ammo is granted on import or reload. Supported base class aliases are normalized, unsupported classes reject.

## Preview before committing

Use read method `preview_character` with one argument, the complete build object. Recap the returned choices, bonuses, training, starting inventory, funds, AC, HP, spells and limitations. The default purse is empty. Do not add funds or items the player did not choose. After confirmation submit `confirm_character` with that build and the entire approved preview at its observed revision. If anything changed, show the new preview and ask again.

Use `character_review` with a PC ID to identify disputed old spells or ancestry bonuses. Preserve their history. With explicit approval submit `correct_spells` with PC ID, complete replacement selection and keyword arguments confirmed=true and reason. For missing bonuses use `correct_ancestry` with the same consent and reason fields. Its undo option reverses the correction. Check the receipt and reread the actor before narrating.


If advancement shows requires_correction for the selected path, explain which disputed spells would become active. Ask the player to confirm the complete legal selection for the current level. After correcting it, check advancement again. Keep any new spell choices for the level-up itself. Never treat approval of a subclass as consent to a disputed spell.

On Muse, use [comparison layouts and a draft footer](muse.md) through confirmation.
