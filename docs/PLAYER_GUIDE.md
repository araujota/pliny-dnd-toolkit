# Player-facing choice guide

The Pliny engine owns rolls, inventory, experience, equipment and the durable
campaign. A player should see an ancient world and meaningful decisions, not
commands or software housekeeping. The guide is a **read-only projection**
of the same catalog and actual implemented mechanics, with authored setting
blurbs in `data/rules/player_guidance.json`. It does not create characters,
teach spells, equip items, grant XP, or apply narrative-only traits.

`scripts/pliny_agent.py options` accepts an object on stdin. With no
`--campaign` it can be used before a game exists; with one it reads the exact
campaign's current region and hybrid setting. It returns an ordinary JSON
envelope for the agent, never an instruction to display JSON to the player.

| Request field | Purpose |
|---|---|
| `category` | Required: region, ancestry, class, subclass, ability, allocation, patron, spell, item, magic_item, language, skill, background, alignment, humor, affinity. |
| `region_id` | Optional explicit region; regional options are ranked, not restricted. |
| `class_id`, `level`, `subclass_id` | Chosen class, current level (default 1), and already unlocked subclass; filters specialization context, ranks relevant equipment and shows actual spell-slot eligibility. |
| `ancestry_id` | Chosen ancestry for starting-language context. |
| `option_id` | Exact option if the player wants more detail about one entry. |

For game-integrated callers, the same `player_options` read method accepts
the category as its first positional argument and the same keyword filters.
Rows contain `name`, `blurb`, `gameplay`, `available`, and internal metadata
(`id`, regional suggestions, class, unlock level etc.). Treat availability
as the current eligibility boundary, not permission to equip or acquire
anything. The guide includes magic treasures for GM/reference use only;
do not show unknown treasure, curse details or creature drops before
discovery. Free-form background, alignment, skills, humor and affinity
suggestions are optional roleplaying aids, not new mechanical systems.

Examples of player-facing wording:

- **Rerum Investigator (Natural Philosopher):** Study minerals, remedies and
  celestial patterns. Intelligence powers your magic; your base health is
  lower than a soldier's. Familiar spell effects that aren't implemented in
  the director need explicit GM adjudication, not invented automatic powers.
- **Battle Master:** A Miles specialization available at level 3. Learn
  the sweep of the drill yard; once per encounter, Sweeping Maneuver can
  deal 2d6 bludgeoning damage and knock a nearby opponent prone if they fail
  a Strength save.
- **Invisible Darts:** Send three invisible darts of force at one foe up to
  60 feet away; each deals 1d4+1 force damage without an attack roll.
- **Scent Folk:** A fictional ancestry from ancient marvel tales, not a
  historical human group. Read the saved ability and language rules before
  promising bonuses or abilities.
- **A dagger:** A short practical blade at the belt, dealing 1d4 piercing
  damage; it can use Strength or Dexterity. The current encounter model
  resolves this close weapon at five feet, not an invented ranged action.

When presenting a choice, offer its name, grounded lore and real distinctions,
then ask the player what they prefer. For a large catalog, prioritize the
relevant region, class and level and offer to show more, but give a real
description for everything you put on the menu. Explain numerical rules in
ordinary language and do not promise unsupported game effects. Technical
diagnostics may be shared separately when expressly requested.

See [AGENT_SKILLS.md](AGENT_SKILLS.md) and the portable Pliny DM skill.


## Direct agent creation check

A disposable campaign began in Egypt with the guide consulted before creating
a character. The agent chose Petosiris, an Egyptian Pontifex of the Life
Domain, devoted to Sarapis; standard array emphasizing Wisdom and
Constitution, leather armor, a pugio and a torch; Healing Touch and Glare of
the Sun. The guide accurately explained the patron's narrative bargain,
class adjustments, spell slot/range/target rules, and specialization
availability. The actual committed character had Wisdom 17, Constitution 15,
10 maximum hit points, armor class 12 and two first-level slots. A fresh actor
read confirmed the two typed spell actions, plus the dagger and unarmed
fallback. This was a direct agent-driven test of a real disposable save;
no production campaign was touched.

Player-facing recap after that commit: *Petosiris, you grew up beside the
Nile and serve Sarapis, whose pilgrims seek healing through dreams. You
carry a small blade, leather armor and a torch. Your greatest gifts are
Wisdom and endurance. You have ten hit points, armor class twelve and two
spells' worth of first-level magical strength before resting. You can heal
a companion by touch or turn the sun's glare on a foe at thirty feet.
Alexandria is ahead of you. What has drawn you to its harbor?*

The automated contract tests check all 531 presented entries, actual
class/level eligibility, typed spell effects, regional and ancestry data,
and that the shell guide never advances a campaign revision.
