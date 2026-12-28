# Regional rewards

A recovered javelin can make an ordinary attack even with no charges. Its second action spends a charge to invoke the design on the shaft. A mask grants the second action and uses the helmet slot. The same actions, remaining charges and individual object follow the bearer from enemy inventory to the player's pack.

## What the DM does

Establish access and the recipient. Claim the existing enemy or cache. Read the receipt and the recipient's regional workshop options, then describe the object. The generator has already resolved location, grade, source policy, form and power. Never create a substitute chest for a body. A weapon's strike appears as `strike_` followed by its exact ID. Its invocation uses the ID itself. Inspect the actor after equipping. The ordinary seven-form workshop relics retain their existing allied actions.

## What the world decides

- Ordinary animals, sacred beings and lesser non-carriers keep their own remnant rules. Three carriers have separate lists. The druidic champion can yield staff, sickle or amulet. The Thessalian centaur can yield bow, spear or javelin. The triton can yield spear, ring or orb. Their equipment chance is 10% per individual danger tier. Coins, trade goods and exclusive remnants follow existing rules.
- Use the actual variant XP and its World Danger floor. The first lawful recovery of each qualifying Mythic or Divine creature family gives its [specific prize](../specs/024-regional-rewards/prizes.md). Nonfatal exits, captures and inaccessible sites give none. Protected creatures remain opt-in. Their tokens are separate property at the scene, never harvested anatomy. Repeated kills cannot create another copy in the same campaign. Other loot remains available.
- Named people keep actual possessions. A regional-treasure NPC can exchange one eligible melee sidearm for an enchanted weapon at creation. The chances by individual tier are 6%, 12%, 20%, 32%, 50%, 100% and 100%. Explicit loadouts, unarmed roles and no-treasure instructions are respected. At tier VI or higher regional bearers also carry fixed class insignia with the regional motif. Named bosses retain their existing workshop relics.
- A normal regional chest has a 30% chance to replace its first ordinary trade good with a local weapon. Where a magic award is due, a matching local catalog item retains a 35% share and a rolled item takes 65%. A local maker fills missing grades. Dungeon danger I–II caps the grade at uncommon, III–IV at rare, V–VI at very rare, VII at legendary. Legendary chambers guarantee the highest allowed grade. Ordinary chambers can still have mundane treasure. A stored grade survives reload and travel. The generic corpse container does not use the equipment generator.

## Equipment and costs

The existing three bonds and two hands apply. Attune outside combat and dungeons with a fresh short rest. A staff or orb takes one hand, a polearm or bow takes two. One shield at a time. Rings use one finger slot, masks and helms share the head, charms and amulets share the neck. Cloaks, bracers, gloves, belts, boots and cuirasses use shoulders, wrist, hands, waist, feet and body. A cuirass replaces conventional body armor. A shield adds two AC and a staff adds one. A dagger or javelin returns after throwing. Bows and slings require ammunition. Recoverable magical bows and slings include ten shots.

| Grade | Charges | Save DC | Damage | Range | First damaging strike each round |
|---|---:|---:|---|---:|---:|
| Common | 1 | 11 | 1d6 | 15 ft | — |
| Uncommon | 2 | 12 | 2d6 | 30 ft | +1 |
| Rare | 2 | 14 | 3d6 | 45 ft | +2 |
| Very rare | 3 | 15 | 4d6 | 60 ft | +3 |
| Legendary | 4 | 16 | 5d6 | 60 ft | +4 |

Invocation costs one action and one charge. The top two grades deal half damage on successful saves. Secondary impacts need a failed save with damage. The ordinary hit and the once-per-round extra damage test defenses separately. Extra attacks, reaction attacks and swapping weapons do not multiply the round allowance. A matching conditional trait adds two to the extra damage, or four for a critical trait on a critical hit. Precision against armor instead offers a point of accuracy. Elemental damage never consumes a charge. A depleted weapon retains its strike. Artifex and Alchemist workshop service restores charges.

Rare and higher gear adds a weapon trigger or wearable benefit. Wearable benefits include resistance, speed, retaliation on melee weapon damage, armor, renewal of one spent charge on the first qualifying weapon hit per encounter or preservation of the first rank-one spell slot used in combat. The last benefit still requires an available slot. Benefits of the same triggered kind do not multiply. One in twelve rolled very rare or legendary pieces carries a curse. Its invocation gains one DC at the cost of one AC. Removing a cursed bond requires the existing remove-curse procedure.

## Origins and limits

The [regional workshop ledger](../data/rules/workshops.json) links local designs to evidence in the research bible. Local weapon bases receive a preferred draw 30% of the time when compatible. The workshop's favored damage type receives a preferred draw 35% of the time. Other combinations represent travels and trade. Pliny's [discussion of gems, amber and engraved signets](https://www.attalus.org/translate/pliny_hn37a.html) and [the Met's account of decorated armor](https://www.metmuseum.org/ko/essays/the-decoration-of-european-armor) inform the design. Each high-tier prize inherits the source limits of its creature. The enchantments, names and historical combinations are fiction.

The Golden Sickle of Gaul now performs its +1 shortsword attack. The Galli dagger has a weapon strike and a bounded suggestion in combat, a DC 14 Wisdom save against a one-round charm preventing attacks on the bearer, once per long rest. Social requests still require adjudication.

## Maintenance

Run `uv run python scripts/audit_rewards.py` or the standard rules validator. Replay field samples with `uv run python scripts/sample_reward_sites.py`. See [controlled results](../specs/024-regional-rewards/coverage.json) and [site results](../specs/024-regional-rewards/sites.json). The first samples all grades equally. The second generates all three sizes at each of seven explicit starting danger levels in each regional dungeon. Neither estimates the distribution of player choices.

The portable gift1 IDs rebuild their rules from the roll token and ordered tables. Keep v1 tables and draw order stable. Use a new version for incompatible changes. Never resolve ownership from display names. The claim receipt and saved inventory are authoritative.
