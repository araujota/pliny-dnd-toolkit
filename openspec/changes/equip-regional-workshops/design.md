# Delivery plan

Build a source-keyed catalogue from 32 edited workshop sheets. Compile it into the existing item, magic, NPC and guide paths. Keep the old trader, chest and story purchase interfaces for explicit exchanges. Provide a bounded regional stock read and transactional purchase. Isolate heirlooms from generic random pools. Persist a carried instance, wield requirements and charge limits through combat, recovery and transfer. Resolve crafting against existing inventory, class features, clock and receipts.

## Provenance and mechanics

See the [regional register](register.md). Build the three canonical rule catalogs and workshop index from edited sheets using `python scripts/build_workshops.py --write`. Omit the flag to detect drift. The compiler verifies dated source classifications, regional scope and coverage. The historic trade and comparative evidence queries remain stable. A dedicated read returns the fictional workshop stock, source limits and recipe data together.

Profiles reuse martial, light blade, missile, shield and armor rules. Counts describe catalog entries. Seven relic forms per region share combat rules, with regional damage affinities, two authored legendary names, skill affinities and seeded temper. Four tempers vary range, DC, capacity or a successful save. The magical effect is always invented. A successful save prevents the condition. Only Echo still deals half damage. Charge expenditure occurs on either outcome.

## Ownership and rarity

The named boss entry point and named dungeon leaders use the same issuer. The ordinary random tables exclude these workshop powers. A newly issued relic occupies one equipment slot. A hand relic displaces a shield or two-handed weapon. Displaced items stay in inventory. Level gates are 1, 3, 5, 7, 11 and 17. Eligible bosses select from the last two available forms, preferring unclaimed legendary forms. Both legendary IDs can appear once per campaign. The existing three legacy legendary definitions continue to follow the previous loot rules.

The instance holds its origin, first bearer, history, finish, temper, remaining and maximum charges. The ledger survives sale and a new owner can repurchase the exact instance. A disarm removes the action immediately. Claiming an enemy strips the original inventory and breaks its bond. PC activation requires both attunement and equipment. Origin, equipped state, charge counts and class eligibility are separate concerns.

## Craft economy

Each stall has a finite campaign allocation. The stock sheet controls quantities and regional prices. Outside the workshop catalog, ordinary trade still requires DM-established availability. A character may choose kit_region independently of the current location. Omitting both kit and explicit equipment preserves an empty start.

Each project is local to the crafter and region. Tools persist. One material is spent per attempt. Timed work crosses ordinary deadlines and expires existing effects. The printed stage DC falls by one in mineral regions and by two for the matching path. On a failed natural one, a bounded fictional hazard replaces the older descriptive mishap. Real-world preparation methods are outside this system. See the [operations](../../../docs/AGENT_OPERATIONS.md) for exact request shapes.

## Verification

Use the [workshop tests](../../../tests/test_workshops.py) for character creation, finite sales, abilities, disarm, repeats, upgrades and custody. Run [the audit](../../../scripts/audit_workshops.py) to reproduce the pre-expansion level-20 boss sample, then resolve the power, restart and replay. No external agents or live campaign data are needed.
