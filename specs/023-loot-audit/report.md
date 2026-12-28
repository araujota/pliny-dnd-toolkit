# Weapon rewards audit

At f6c540b the game rolls treasure, equips named opponents and varies charged relics. It cannot roll a magical property onto an arbitrary weapon base that then delivers that property through the wielder's regular attack. This audit changes no gameplay.

## What a player can recover

| Path | Existing behavior | Limit |
|---|---|---|
| Creature remains | [Creature policy](../../src/dm_engine/loot.py#L545) chooses carried treasure or specific remnants. Rewards freeze on defeat. | Only 3 of 168 creatures use carried treasure. No exclusive drop is an ordinary weapon. None of the 17 Divine threats has the carried policy. A separate room cache can still pay out. |
| Named enemy | [Named generation](../../src/dm_engine/encounter_director.py#L155) replaces random trade goods with actual possessions. [Recovery](../../src/dm_engine/custody.py#L227) preserves instance, charges and history and releases attunement. | Weapons come from the loadout. The randomized relic is a separate item. |
| Named boss | [Issuance](../../src/dm_engine/workshops.py#L164) equips a local relic. Includes a named lead boss in a dungeon. | Seven forms per region. The two unique legendary designs take priority at level 17+ until issued. The registry reserves them on issuance, even before recovery. After both, the last two eligible repeatable forms are Mantle and Diadem. |
| Dungeon cache | [Planning](../../src/dm_engine/dungeon.py#L311) fixes rarity, then [opening](../../src/dm_engine/loot.py#L391) draws trade goods plus at most one magic catalog item. | Dagger appears in seven regional trade pools and sling in two. No other weapon is in those pools. Workshop relics are excluded. Legendary rooms select the best eligible grade, subject to both danger and local supply. |
| Standalone hoard | [Hoard helper](../../src/dm_engine/loot.py#L465) can pick several catalog items. | The dungeon's hoard_dragon_lair container goes through roll_container_loot, not this helper. The helper also excludes workshop relics. |

## What varies in combat

- The 112 ordinary weapon IDs map to nine base IDs and seven damage dice/type pairs. Dagger, spear, sling and shortbow account for 99. Other properties such as range and ammunition still matter. In the named sample 87 item IDs represented five bases. Explicit DM equipment choices can expand that selection.
- Of 308 magic records, 224 are workshop relics. Of the remaining 84, 78 are in at least one regional cache pool. Nine of those 78 have an automated combat entry in [treasure_magic](../../src/dm_engine/treasure_magic.py). Others can have utility, story or adjudicated effects. There is no shared ID between ordinary weapons and the magic catalog.
- The Golden Sickle of Gaul promises a +1 shortsword in its description. The Galli Eunuch Dagger promises suggestion. Neither projects a weapon attack via [weapon_actions](../../src/dm_engine/actor_factory.py#L174) or a charged workshop power. The [legacy pickup path](../../src/dm_engine/loot_integration.py#L157) copies text and value but supplies no workshop instance, temper or charges. Adding workshop IDs to the cache list alone would leave unusable items.
- The 224 relics produce 63 distinct offensive profiles before temper and 252 with temper. The comparison includes charges, save, DC, dice, range, targeting, damage type and conditions. It ignores item names, equipment IDs, finish, skill benefits and support actions. Each form has nine damage types. A single region repeats its damage type across forms.
- All 32 Blades are legendary. They share a 30 ft DC 16 Dexterity save for 5d8 and prone, with nine damage types and four tempers giving 36 offensive profiles. Staff is always rare. Both are charged save actions. Neither supplies a repeatable weapon strike. Precision adds one DC, reach 15 ft, echo half damage on a save, reserve one charge. The three finishes are cosmetic. [Power and projection](../../src/dm_engine/workshops.py#L254) are distinct from crafted accuracy upgrades.
- At maximum danger the highest available cache grade is uncommon in 11 regions, rare in 15, very rare in four and legendary in two. Italia offers Caculus Brand and Achaea the Cerberus Tooth Talisman. Neither is a weapon.

## Reproduction

Run `PYTHONPATH=tests:. uv run python specs/023-loot-audit/sample.py` from the repository root. Compare with [captured results](results.txt). Seed 79, synthetic characters only. Equal strata are diagnostic, not campaign odds.

| Sample | Rolls | Ordinary weapon entries | Workshop relics |
|---|---:|---:|---:|
| Regular caches | 4,480 | 1,319 | 0 |
| Boss caches | 4,480 | 2,379 | 0 |
| Legendary room caches | 4,480 | 3,006 | 0 |
| Creature remains | 10,080 | 35 | 0 |
| Named bosses | 640 | 631 | 640 |

The cache probe calls the native planner and roller 20 times for each region, pressure and room role, without simulating room frequency. Creature rolls use the first listed region, all three ranks and 20 keys per rank with accessible remains. Named opponents use one synthetic registry per region, levels 1–20 in sequence, direct issuance, stripping and inventory transfer. These are reward probes, not 24,160 full fights. Entries can repeat within one roll. Existing integration tests cover actual defeat, claims, recharge and transfer.

## Recommended order

1. Resolve explicit misleading weapon descriptions. Give generated weapons a persistent identity shared by equip, normal hits, charges, thrown recovery, disarm, transfer, sale and reload. Preserve existing unique issuance and ownership rules.
2. Share one constructor between eligible caches and armed opponents. Select a regional base, grade, compatible power and potency budget. Keep named artifacts bespoke. Use creature materials or guarded treasure where an animal carrying weapons would make little sense.
3. Add meaningful base families and distinct triggers for melee, thrown and ranged combat. Compare actual attack behavior after removing names and cosmetics. Test damage, conditions, charge economics and the effect of repeated attacks at each grade.
4. Gate regional accessibility, drop concentration, repeated mechanical profiles and complete pickup-to-hit round trips. Verify that a duplicate claim never rerolls and that two copies of one base cannot exchange their enchantments. Calibrate rates using actual site and enemy frequencies before changing scarcity.
