# Dungeon difficulty recommendation

Build the place from its occupants, history, location and purpose. Measure its danger against the arriving party privately. Use that estimate to select optional leads and warnings. Keep the world independently dangerous. Reserve exact party matching for explicitly curated scenarios.

## Current behavior at 11097c1
The [budget table](https://github.com/araujota/pliny-dnd-toolkit/blob/056f4e6/src/dm_engine/encounter_director.py) is summed per participating character. Local dungeon.py uses 75%, 100% or 130% of this budget. Standard occupied rooms receive 25–50% according to depth, with a floor of 55 XP. Bosses and legendary encounters receive the full adjusted budget, also floored at 55. A named boss aims for about 70% of the encounter budget when space permits. XP figures are selection heuristics.

In four independent sample_campaign('italia', level, 79) runs using three PCs, key salt, large cellar and standard difficulty, room 18 was always the boss. At party levels 1, 5, 10 and 20 the budgets were 150, 1500, 3600 and 17100. The generated leader levels were 1, 7, 12 and 20. The number of opponents was 2, 5, 5 and 5. Re-entering a saved site reuses its plans.

## Design guidance
- [D&D encounter creation](https://www.dndbeyond.com/posts/1901-creating-combat-encounters-using-the-new-dungeon) supports using party budgets to estimate relative difficulty in curated encounters.
- [Cairn principles](https://cairnrpg.com/second-edition/players-guide/overview-and-principles/) support meaningful warnings before lethal danger.
- [Miyazaki on Elden Ring](https://blog.playstation.com/2022/01/28/an-interview-with-fromsoftwares-hidetaka-miyazki/) connects freedom to leave and return with overcoming challenges.

## Proposed acceptance checks
1. Generate identical anchored sites for different parties while holding the physical plan constant. Verify identical enemies, ranks, treasure potential and boss identity. Allow ratings and suggested leads to change.
2. Ensure no hidden scaling via party-size counts, NPC level caps, cache tiers or regional variants. Keep ordinary and elite outposts distinct. A site changes through recorded events.
3. Test trivial, matched and overwhelming cases, including solo and mixed-level groups. Use damage and action counts alongside XP, including first-turn incapacitation risk.
4. Blind DM trials should show a useful warning before irreversible danger, respect a decision to press on, allow scouting or withdrawal, and preserve the threat across return visits.
5. Verify routine victories feel fast, rewards avoid farming, and optional perilous sites can be bypassed without blocking the campaign.
