# Playing class subsystems

Use [the DM procedure](../.agents/skills/pliny-dm/references/techniques.md) for calls and [the operation catalog](AGENT_OPERATIONS.md) for exact signatures. These are local game rules. Ancient source claims and regional species come from the existing setting catalog. The [2014 class rules](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/classes) informed the distinction between short and long rests. Costs, durations, dice and interpretations of named features below are toolkit adaptations.

## Level 1 through 20

See the [complete class and path index](LEVEL_INDEX.md) for every unlock, [progression matrix](../specs/007-plinian-mastery/levels.csv) for the 840 level snapshots and [balance report](../specs/007-plinian-mastery/report.md) for measured results and limits.

A new PC may choose a discipline. Its skill receives +1, rising to +2 at nine and +3 at seventeen. Exercitatio spends one point to add a die on the next matching check. That die advances from d4 at three to d6, d8, d10 and d12 at seven, eleven, fifteen and eighteen. At eleven choose five feet of mobility, +2 on Insight and Perception through vigilance, or +2 on Constitution saves in the check and standard attack resolvers through endurance. These permanent choices travel with the character. Older characters may take missed choices.

Miles may choose one style and Champions another distinct style at seven. Scutum grants +1 shield AC. Sagitta grants +1 with ranged weapons. Gladius adds one damage on equipped melee weapon hits. Cursus adds five feet of speed. A Pontifex may select a domain at creation. Use train to fill a missing unlocked path. The next level-up requires an eligible path if still missing.

For a Moon hero at ten, select a legal creature and an optional aspect. Fire resists fire, air lightning, water cold and earth acid. The chosen damage type also replaces the beast's damage type. All Moon forms gain one AC at ten. At fourteen the form gains proficiency in HP and aspect attacks add two damage. Reverting restores the base sheet.

### Reading effect labels

Check, accuracy, penalty, save, weapon, unarmed and spell prepare one qualifying roll or hit. Mark benefits repeated hits against one enemy. Opening is restricted to the first round. A prepared finisher replaces earlier weapon, unarmed, Palm, stun, opening, ambush, reckless or bond preparations. Guard absorbs ordinary action damage. Spell Resistance only absorbs spell damage. Quivering Palm triggers a Constitution save on the next unarmed hit for 6d6 extra damage, halved on success. Reckless Attack leaves the user exposed on the next incoming hit. Blast uses the main action for a Constitution save with half damage on success. Dimensional Lock also restrains on a failed save. Cleanse and escape require the exact condition as choice. Spell Thievery transfers one existing slot of the same tier up to third, only if the recipient has space. Slot recovery costs one point per tier.

Regional spells of positive level can use an available higher slot via scene.slot_tier without magnifying the effect. See available_tiers in regional_magic. This allows Bards to spend seventh-tier slots and Augurs to spend eighth-tier slots while keeping the exclusive regional traditions. The Eldritch Knight learns Frigus Salamandrae as a second-tier option. Lore Bard secrets add one leveled selection and one eligible formula at six and fourteen.

## Scope and coverage

The registry in `src/dm_engine/class_systems.py` exposes PC techniques. The table gives the playable route for every subclass. Progression also contains descriptive titles. A title alone never grants an additional roll or resource. NPCs keep their generated action sets.

| Class | Core | First path | Second path | Third path |
| --- | --- | --- | --- | --- |
| Miles | Second Wind, rally, Action Surge and Indomitable | Champion has expanded critical range and Remarkable Athlete | Battle Master uses a sweep, precision or extra damage | Eldritch Knight bonds an equipped weapon and has spell slots |
| Rerum Investigator | Research and tier-priced slot recovery | Evocation adds damage to a successful spell | Divination commits a d20 through Portent | Abjuration prepares a ward and can project it at level six |
| Pontifex | Channel a protective buffer | Life has healing bonuses and direct healing | Light can penalize a hostile attack or empower a spell | Trickery grants stealth or attack accuracy |
| Sagittarius | Tracking | Hunter marks a particular enemy | Beast Master bonds a local beast and commands attacks or defense | FM has awareness and regional Wild Shape from level seven |
| Custos | Hide or prepare extra damage against one target | Thief has Fast Hands | Assassin has a first-round strike and later infiltration | Arcane Trickster has legerdemain, spell slots and later magical ambush |
| Augeo | Regional Wild Shape and herbal healing | Lands has natural recovery and terrain knowledge | Moon has expanded forms, bonus transformation and beast healing | Sea trains aquatic exertion and animal handling through Sea Form |
| Monachus | Level-sized Ki pool, Flurry, Patient Defense and Stunning Strike | Four Elements has elemental palm, attunement and empowered unarmed damage | Open Hand has sweep and self healing | Drunken Master penalizes attacks and improves acrobatics |
| Auctor | Rage mitigates physical hits and strengthens melee | Berserker prepares a heavy strike | Totem Warrior guards allies and tracks beasts | Elemental Warrior adds a defense based on local affinity and gains a shield |
| Auctor Bardus | Give another PC a scaling check die | Lore applies Cutting Words before a foe attacks | Valor adds damage to a weapon hit | Glory gives a protective song |
| Mercator | Appraisal and a one-sale price premium | Merchant improves negotiation and increases the premium | Explorer surveys routes | Scholar consults records |
| Colonus | Foraging and a timed plot per region | Farmer cultivates and doubles harvest | Settler surveys and guards a camp member | Veteran drills an ally for accuracy |
| Augur | Reads the current planet when the clock is set and prepares a check die | Egyptian decan aids medicine, religion or nature | Greek horoscope aids accuracy | Chaldean omen replaces a check die |
| Artifex | Regional workshop | Alchemist brews preparations | Battle Smith hones weapons and builds and commands a Steel Defender | Armorer modifies armor |
| Alchemist | Four-stage workshop project | Nigredo specialty | Albedo specialty | Citrinitas specialty |

## Resolution boundaries

- A PC spends proficiency bonus uses per refresh, except Ki uses level. Discipline, channel, cunning and Ki recharge on short or long rest. Inspiration switches to short recovery at level five. The other new pools need long rest. Existing actions such as Second Wind have separate counters.
- A technique's blocks describe current readiness before target selection. The write validates target side, availability, cover, distance and choices. Outside a deployed battlefield the DM supplies actual range. A repeated event key with identical arguments returns its original receipt. Resolve any new choice with a fresh key.
- A stored die is rolled once on commitment. The next matching check, attack or successful hit consumes a single-use effect. A new effect of the same type replaces the old one. Portent replaces even a better natural roll. Check modifiers use the campaign check resolver. Attack, damage and guard modifiers use ordinary encounter actions. Direct environmental adjudication and regional scene scripts use separate resolvers.
- Flurry adds dice to the next unarmed hit. Stunning Strike waits for a melee weapon hit, then requires a Constitution save. Stunning Strike has a three-round recovery. Rage lasts ten rounds, or twenty for Berserkers from fifteen. Hunter's Mark adds its stored value on each qualifying hit against its named enemy. Guard depletes point by point. Action Surge reopens the main action after an expenditure, once per short rest and twice from seventeen.
- Companion bonds persist. The companion moves with its owner and uses the owner's bonus action. Command attacks use Wisdom for a beast or Intelligence for a defender, with damage increasing at level seven. Companions have no separate initiative, inventory or HP pool.
- Broker increases the sale valuation by 5 plus 1d6 percent, or 10 plus 1d6 for a Merchant, before normal resale rounding. A failed transaction leaves the premium available. A plot is an abstract 90-day growing cycle, with two hours each for planting and harvesting. The regional clock and deadlines advance. Farmers double the proficiency yield and shorten growth to 75 days at seven. All Coloni add one ration at ten and Farmers add another at fifteen. Broker adds another five percentage points at fourteen and Merchant adds five at fifteen, with a maximum premium of 26 percent. Caravan Escort and Village Levy add 2d6 to a weapon hit at seven, 3d6 at fifteen and 4d6 at eighteen.
- Tool mastery saves one workshop hour per rank with a one-hour minimum. An Artifex Alchemist produces two healing doses per elixir.
- The current planetary hour adds one to Read Sky under the Sun, Decan under the Moon and Horoscope under Mars. Readings affect dice. Narrative interpretation remains with the DM.

## Acceptance

Run `.venv/bin/python -m pytest -q tests/test_class_systems.py`. Use synthetic campaigns only. A future live exercise can ask a fresh DM to discover a technique, use it against a valid target, retry a saved operation, attempt an illegal repeat and rest. Record lookup count, time to first valid command, resulting pool, and any invented effect. Live trials remain paused.
