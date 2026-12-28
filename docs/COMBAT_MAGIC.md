# Combat magic at the table

Browse [all new spells by class and rank](COMBAT_SPELLBOOK.md). The catalog contains 277 spells. The original 130 additions give each full caster four cantrips, five first-rank choices, three at rank three and two at every other rank through nine. Full casters choose two cantrips and two leveled spells at creation before subclass adjustments. Every added spell belongs to just one full caster. Partial casters share selected lower ranks. Nothing rewrites an existing spellbook.

See [player damage types](COMBAT_SPELLBOOK.md#damage-types) for a spell against each vulnerability. Pearl in Vinegar is available to a Rerum Investigator at level 1 and to an Artifex or Alchemist at level 2. An Augur can learn Wind Before Order at level 3. Both spells use ordinary spell selections and slots.

## First encounters

The examples are legal starting picks. The last column describes a class specialty found on selected spells. Effects last through the following round or until used and share the corresponding class technique limit.

| Class | Repeatable attack and ward | Two first-rank picks | Signature |
|---|---|---|---|
| Rerum Investigator | Amber Snap, Crystal Lens | Shards of Rock Crystal, Remora on the Blade | Fracture a defense to increase the next hit |
| Pontifex | Silver Bowstring, Coil of Tiber Island | Household Ember, Arrival by Ship | Shelter an ally and improve their next save |
| Augeo | Horn of the Monoceros, Linden Bark | White Flower of Hermes, Herd of Axis | Purify and absorb further damage with living bark |
| Auctor Bardus | First Chord, Wax of the Oarsmen | Thracian Lament, Song at the Mast | Restore a companion and improve their next attack |
| Augur | Contrary Gust, Star to the Left | Unlucky Quarter, Scattered Signs | Read a bad omen to spoil the next enemy attack |

Sagittarius takes hunting and binding magic, Artifex shapes metal and crystal, and Alchemist works with venom, fire and remedies. All three have cantrips at level one and slots starting at two. The Eldritch Knight of Miles and Arcane Trickster of Custos gain forge and deception choices respectively through rank four. A partial caster with one cantrip must choose between attack and protection.

Use the [spell guide](../.agents/skills/pliny-dm/references/magic.md) during combat. For a concise list before creation, pipe this request into the agent from the repository root.

```sh
echo '{"category":"spell","class_id":"pontifex","level":1,"combat_only":true,"compact":true}' | .venv/bin/python scripts/pliny_agent.py options
```

Remove compact for mechanics. The combat filter returns available direct actions and reactions. The unfiltered view also includes regional casting and DM-adjudicated uses. Consult the actor for actual learned spells, scaled dice and remaining slots. Existing characters may use the normal confirmed spell correction procedure in a quiet scene. Generated casters also learn an attack cantrip and a high-rank attack when eligible. Explicit NPC builds take precedence.

## Resolution

| New spell family | Count | Rule |
|---|---:|---|
| Single-target damage | 24 | Includes 11 cantrips. Cantrips gain one d8 at character levels 5, 11 and 17. A successful save negates cantrip damage. |
| Control | 25 | Failed save deals damage and imposes a short condition unless immune. A success negates both. |
| Burst | 12 | Primary plus up to two selected enemies within 15 feet of it. Check each target separately. |
| Volley | 8 | Choose up to three enemies in range without a clustering requirement. |
| Conjuration | 15 | Initial save for half, followed by a manifestation against one target. Concentration ends on interruption, replacement, defeat or after three ticks. No extra initiative or command. |
| Temporary HP | 21 | Includes nine defensive cantrips. Only a larger buffer replaces an existing one. |
| Healing | 7 | Restore HP up to the target's maximum. |
| Purification | 8 | Restore HP and clear venom, poisoned, blinded and frightened. |
| Reaction | 10 | Declare on an incoming attack. Spend a slot and the shared reaction on a hit to reduce damage before resistance. |

Scutum Aegis is an existing spell with new resolution. Pass `defense` set to `scutum_aegis` on an incoming attack or Invisible Darts. It grants +5 AC and blocks the darts through the end of the current round. A natural critical still hits. No second reaction is available that round. Attacks of opportunity generated during movement have no interactive defense prompt.

## Enchanted equipment

The 224 regional workshop relics retain their original attacks. A second action named `aid_` plus the relic ID draws on the same remaining charges. Both require the equipped, bonded item. The temper modifies the original attack or total reserve. The alternative uses the form below.

| Form | Range in feet | Alternative |
|---|---:|---|
| Pin | 5 | 1d6 temporary HP |
| Bracer | 15 | Heal 1d8 |
| Staff | 30 | Heal 1d6 and purify |
| Mantle | 30 | 2d8 temporary HP |
| Diadem | 60 | Heal 2d6 and purify |
| Blade | 5 | Heal 4d8 |
| Aegis | 60 | 4d8 temporary HP |

Relic buffers last three rounds or until the encounter ends. Report remaining charges from the receipt. Disarming or exhausting the item removes both actions.

The other 84 treasures retain their authored scene uses. The [legacy treasure rules](../src/dm_engine/treasure_magic.py) identify eleven with direct encounter support. Attunement represents wearing for these older bonded items. The pouch and mole amulet work while carried. The fire starter, brand and thunder ring each grant one attack per long rest. The brand affects up to three enemies in a 15-foot direction and the ring delivers a single lightning strike. Other powers described only in lore still require a DM ruling.

## Sources and scope

Each new entry in [the catalog](../data/rules/pliny_spells.json) gives its motif, text or object reference, link, fictional scene and mechanical effect. The class assignments, spells, damage and tactical rules are inventions. Ancient reports are evidence for storytelling, including [Pliny's animals](https://www.attalus.org/pliny/hn8a.html), [storms](https://www.attalus.org/pliny/hn2b.html), [stones](https://www.attalus.org/translate/pliny_hn37a.html), [Ovid's coral](https://www.theoi.com/Text/OvidMetamorphoses4.html), [Orpheus](https://www.theoi.com/Text/OvidMetamorphoses10.html), [the divine smith](https://www.theoi.com/Text/HomerIliad18.html) and [the voyage of Odysseus](https://www.theoi.com/Text/HomerOdyssey10.html). Reaction motifs draw on ten existing regional evidence records. No rite claims to reconstruct a historical religious practice.

[Verification report](../specs/010-combat-magic/report.md)
