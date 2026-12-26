# Equipment audit on the local expansion branch

The 136 ordinary catalog IDs include 71 creature components, 34 trade goods, 16 weapons, four body armors, three shields, four adventuring supplies, two ammunition types and two potions. Region dossiers share 40 different stock IDs over 143 listings. Lists span three to eight entries. The purchase path prices goods regionally without enforcing vendor stock.

The character template starts empty. PlayerGuide.choices for a level-one Miles, item gladius, returned suggested and available in all 32 regions and local in six. The example in the character reference also supplies it. The guide sorts suggested before local. The NPC pool uses three weapons in 31 regions and four in one, then mixes in three fallback choices. All 32 include hasta and leather armor.

The 84 magic definitions comprise 15 common, 37 uncommon, 21 rare, eight very rare and three legendary. Regional themes reference 78. Seven special enemy drops sit outside ordinary enemy rolls. Attunement and some checks are mechanical. Many powers need narration.

Using tests/test_regional_combat.new_campaign for each region with level 18, seeds 79 through 88 and EncounterDirector.boss("audit", level=20, class_id="miles") without guards produced 320 bosses. Of those, 129 carried magic treasure, zero equipped magic catalog IDs and zero had those IDs in actions. This checks a fixed sample, not universal drop odds. The named purse rolls separately from equipment and is merged with recoverable inventory by custody.strip_named.

Prioritize local starter suggestions, distinct market availability and imports, then instance-based enchanted gear with typed powers, charges and transfer. Preserve explicit player requests, existing saves, established loot receipts and named NPC identities. A unique relic should persist through disarm, defeat, recovery and resale. Verify regional evidence and chronology before adding any material culture claim.
