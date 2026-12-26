# Designing from the evidence

## Reading order

Start at one regional sheet. The capital letter on each concept addresses a source in that row. Follow its link and inspect the passage, object or inscription before drafting. The register is an index into data/world/regional_evidence.json. Do not load the whole register during play. A local rite may anchor an invented guardian. The historian is evidence for the rite alone. Animal and mineral behavior can supply a second motif. No proposed spirit, incantation or invented Latin name acquires ancient attestation through its source tag.

## Mechanical references

Use the [2014 basic spellcasting rules](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/spellcasting) for slots, targeting, components, limited concentration, reaction triggers and scaling. Compare the variety of [Kibbles’ Generic Elemental Spells](https://www.reddit.com/r/dndnext/comments/nen8fj) for elemental control and environmental interaction. Take design patterns only. No third-party prose, named content, tables or lore. Track SRD attribution in the existing rules credits if using SRD material. The creative sequence is source → observed or narrated property → playable limit → counterplay → class and cost.

For example, [Pliny VIII](https://www.attalus.org/pliny/hn8a.html) already has several marvels represented in this game. Cross-check the roster before proposing another unicorn. [Book X](https://www.attalus.org/pliny/hn10a.html) describes a running ostrich whose wings assist its stride. Give it a pursuit action on level ground, a visible lead-in and a terrain counter. Do not give it flight. For a second example [XXXIV §152](https://www.attalus.org/translate/pliny_hn34b.html) reports the weapon-rust tradition about Achilles and Telephus. Model a narrowly conditioned reversal involving the very weapon that wounded the target. A general healing spell with bronze in its name would lose the story.

## Content contracts

Creature source lives in data/world/natural_history.json with matching size, source, region and factory data. Each accepted draft needs stable ID, display and aliases, creature type, size, movement including swim or fly, senses, languages, AC, HP formula, six scores, saves, vulnerabilities, resistances, immunities, proficiency, CR, ecology, terrain, era, rarity, temperament, two tells, one field clue, offer or escape, ability triggers, targets, action cost, save DC, on-save and on-fail, duration, repeat and recharge, exploit, morale, loot eligibility and source IDs. No action may exist only as prose. Roleplay-only behavior needs a supported check or a concrete information affordance. Mark explicitly what cannot be domesticated, summoned, transformed into or harvested. Include ordinary, defensive and elite projections through existing variants. Unique figures need a single persistent identity and non-farmable rewards.

Spell source lives in data/rules/pliny_spells.json. Each record needs ID, localized name and searchable common name, level, school, elemental descriptor, permitted classes/subclasses, action or reaction trigger, components including consumption, range and line of effect, legal target types and count, geometry, resolution and saves, typed magnitude, concentration, duration, end and dispel semantics, scaling, visible cue, counters, rules implementation and evidence IDs. Every proposal below is a brief. Draft exact values, play both sides and freeze the contract before promotion. Use player_spell_policy.json for access, player_spells.options and assess for legality, ActorFactory.spell_actions for combat and a typed turn operation for exploration. Never grant an NPC generation pool to a player. No out-of-combat slot bypass.

## Balance and sequencing

At-will utility gives a bounded observation, cosmetic sign or single small interaction. At-will attacks use one attack or save, one small die and ordinary cantrip advancement. Circles 1–2 solve one immediate problem. Circles 3–5 can sustain a zone or affect several targets with saves, an escape and concentration. Circles 6–9 belong to full casters, change a scene and require an explicit duration, resource or irreversible tradeoff. Compare damage, marginal healing, prevented actions and target count against same-level existing spells over three rounds. Compare also opportunity cost outside combat. Reject strictly dominant choices. Cap stacking, prohibit recursive triggers, guaranteed truth, manufactured consent, infinite gold, automatic quest completion and recovery of an already spent slot from its own effect.

Pilot one high-risk effect family per release. Start with Achaea, Aegyptus, Bithynia and Serica for opposed prophecy, healing, movement and authenticated messages. Deliver remaining regions in groups of four, pairing distant traditions for review without blending them. Every region still needs its own source and gameplay tests. Do not publish partial rows as finished regional coverage.

## Two worked contracts for implementation

**Fennel Ember** (Achaea, stolen-fire). Artifex cantrip, transmutation, action, touch, voice and hollow stalk, one unattended flame no wider than a palm. Hide that flame in the stalk for ten minutes. Returning it costs an action. There is no emitted light or damage while hidden. Breaking or soaking the stalk extinguishes it. One ember per caster. Persist the stalk identity, remaining time and original fire being out. Reject a held torch, creature, burning building or magic flame without mutation. No multiplication on retry.

**Runner of the Red Plain** (Kush, ostrich). Large beast, provisional CR 1, AC 12, HP 22, speed 60 ft, no flight. It spreads its wings and stamps before bolting. Once per turn after 30 ft straight on clear ground it can use its action to kick, +4 melee, 5 ft, 1d8+2 bludgeoning. On hit a Medium or smaller target makes DC 12 Strength or falls prone. Obstruct the run, leave a gap or withdraw from the nest to avoid the charge. It flees at half HP. No legendary loot or guaranteed form access. Test the 25/30-foot boundary and interrupted movement. If no distance history exists implement it first.

## Effects that need new rules support

The current actor factory handles a narrow instantaneous subset. Do not mark a catalog addition playable just because lookup succeeds. Implement and test typed effects in this order.

| Family | Pilot | Primary adversarial test |
|---|---|---|
| One-shot damage and direction | Bolt from Below | Dexterity for half, grounded area only, allies included, lightning immunity wins |
| Reactions and movement | White Cloth Catch | One reaction, reachable object, same drop cannot be intercepted twice |
| Sustained zones | Folded Passage | End on concentration loss, never strand an actor behind an invalid map edge |
| Wards and delayed triggers | Witness of Clay | Compare only the sealed object’s version, no access to private text |
| Transformation | Wrestler of Pelion | Temporary stance cannot stack with a second form or create new equipment |
| Sensory summons | Lake of Answering Fins | Cap volunteer count, range and lifespan. No universal map reveal, XP or loot from summoned helpers |
| Social effects | Challenge of Amycus | A refusal leaves the target free to act. No compelled agreement |
| Rituals | Disputing Tables | Compare forecasts with one explicit time cost, crossing deadlines once |
| Healing and rescue | Rust of the Same Spear | Match exact weapon and wound receipt, bound healing to that injury, block repeated recovery |
| Persistent communication | Chain of the Western Queen | No instruction execution from message text. A broken link has no downstream delivery |

For ritual variety compare [Mage Hand Press’s 2014-compatible ritual designs](https://magehandpress.com/2018/05/ritual-spells/). Use a declared casting interval, interruption rules and a specific information boundary. Do not import spell wording. Give a separate action to maintain a difficult ward if concentration alone proves insufficient.

See [eight worked signature spells](signatures.md) for the first balance pass and counterexamples.
