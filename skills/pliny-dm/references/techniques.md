# Class techniques

Read with `{"method":"class_options","args":["PC"]}`. Read the chosen PC's technique, remaining pool and active effects. Check the regular combat actions too. Existing second wind, maneuvers, palms, spells, wild_shape_forms and regional_workshop stay on their own routes.

Include a write like this in a blocking turn.

```json
{"method":"use_class_feature","args":["stable-key","PC","command_bite"],"kwargs":{"encounter_key":"fight","target_id":"enemy","distance_ft":5}}
```

Use the actual IDs. Supply the active encounter key even for self. Allies default to self. Give distance in feet for others, maximum 30. Companion strikes require melee range and an earlier quiet bond_beast with choice from beasts or build_defender. They attack immediately using the owner's bonus action. Guard commands prepare absorption instead. For weapon_bond choose a weapon action ID with choice. For recovery choose a listed integer tier and pay that many points. Quiet work requires leaving combat, dungeons and journeys.

Check effects apply to the next matching ability check. Portent and foretell replace the next check or check-system save die, including low rolls. Combat modifiers use normal encounter actions. Same effect types replace each other. Guard absorbs damage until depleted. Mark and rage persist for their listed rounds. Check the returned receipt before narrating. Refresh requires actual rest. A second event key spends another use.

Use broker before sell_asset. Lay_plot takes two hours and matures locally after 90 game days (75 for Farmers from seven). Gather_yield costs two hours and creates rations. Read local_plot first. These durations and technique costs are campaign rules.

## Training and advancement

At creation, after leveling, or on resuming an older save, read `{"method":"class_options","args":["PC"],"kwargs":{"view":"decisions"}}`. Present unchosen options to the player. Training is permanent and may be deferred. Never pick a style, discipline, path or specialty for the player. After they choose, commit one selection during quiet play, for example

```json
{"method":"use_class_feature","args":["stable-key","PC","train"],"kwargs":{"choice":{"style":"scutum"}}}
```

Use the same pattern for discipline, second_style, specialty or a missing unlocked subclass. During a pending level-up use the ordinary apply_level_up operation for required choices. Pontifex domains open at one. From level three, exercitatio boosts the selected discipline. Specialty at eleven offers mobility, endurance or vigilance.

For fast play use view ready to list unblocked actions. Then read class_options with the exact technique ID in kwargs for one rule. Verify target availability, conditions and cover. Spend the listed points and action. Do not cumulate prepared finishing moves. A new finisher replaces the previous one, even from an ally. A surge reopens the main action once per rest, twice from seventeen. Stunning Strike needs three rounds before reuse. Read the order of operations in the receipt before narrating.

Moon heroes from ten may pass an aspect from wild_shape_forms to wild_shape with a legal regional creature. This overlays an elemental defense and changes damage type. It never bypasses species or movement limits. At fourteen, check projected maximum HP and the elemental attack bonus.
