# Campaign combat, named opponents, and regional treasure

This pass makes the historical content mechanically actionable. For an agent,
the JSON campaign manager is the authority for live encounters and receipts;
its existing atomic single-writer save path now includes NPC sheets,
initiative, current round/turn, frozen creature variant and action definitions,
spent actions/slots/ammunition, lifecycle events, and loot claims.

## Creature profiles

All 156 creatures have a documented strength rationale, three rank variants
(468 stat blocks), an encounter-level range, separate recommended party-level
range, base and variant CR estimates, HP/AC/ability ranges, movement modes,
known actions, defenses, XP estimate, and loot tier. These are historical-
fantasy game estimates, not zoological/historical measurements or exact
certified D&D CRs. A creature's encounter level is a threat-band label, not a
class level. Named people have actual class levels instead.

The catalog contains 263 typed creature actions, comprising 172 attack rolls
and 91 bounded saving-throw abilities. The [regional casting guide](../.agents/skills/pliny-dm/references/magic.md)
explains how a player can spend an action to prevent a regional signature
by exploiting its established weakness. The [regional index](../openspec/changes/expand-regional-magic-and-beasts/README.md)
links the clues and nonviolent approaches to their sources. The original mythic ability
descriptions are also retained and clearly labeled narrator-only when they
lack a typed implementation. Signature abilities are generally single-target,
once per encounter adaptations. The catoblepas/gorgon gaze isn't automatic
instant death; the phoenix has one bounded half-HP rebirth per persistent
creature actor; damage resistance, vulnerability, immunity, temporary HP,
and conditions are modeled in the director's common combat resolution.
Special movement modes are exposed, but the narrator supplies actual range
and terrain; the engine does not simulate a battle grid or flying trajectories.

Non-combatant cult officials have reduced martial CR; protected sacred creatures,
peaceful creatures and later speculative folklore are not default hostile
candidates. They remain available for explicit selection and social scenes.
Ordinary animals remain dangerous for low-level parties without being inflated
to match a high-level party. The automated director prioritizes a reasonable
local threat band, then regional/site affinity, and keeps group XP within the
requested budget. If the region cannot supply a sufficiently challenging
group, the result carries a difficulty warning; use a named boss or change
the challenge rather than make a common wolf arbitrarily godlike.

Each of 71 exclusive creature component IDs is linked to only one creature.
The profile includes probability, quantity, and rank-conditioned probability
multipliers. These sources do **not** enter ordinary regional drop tables.
Body loot is distinct from a dungeon or lair's property. Animals and spirits
do not produce random coinage or generic magic equipment. Sacred/peaceful
creatures have no automatic body loot. A defeated named opponent yields
their actual remaining possessions and the regional purse/treasure generated
and frozen with the build, not random weapons fabricated after the battle.
The narrator must establish access to a defeated opponent's possessions,
shed remnant, or cache. Defeat does not automatically assert a kill.

The five old container templates remain supported. New site-linked dungeons
have 1–12 rooms, a tier, deterministic cache types, encounter associations,
and per-cache receipts. A room's encounter must be completed or explicitly
disengaged before claiming. Loot uses the region where the dungeon/encounter
was created, won't reroll after travel or reload, and awards exactly once.
Strict regional magic draws never import inappropriate global artifacts: if
a rarity is unavailable locally, select only an available local lower rarity.
The old standalone generic loot API retains its compatibility behavior unless
strict regional selection is requested. Campaign-managed rewards use strict
regional mode; unauthored legacy enemies can use the generic API.

## Named characters

All 32 regions have fictional name pools, local culture choices, weapon and
armor choices, and class pools. Every one of the 14 classes and 42 subclasses
has a data-driven build profile. A named NPC may choose from any class
explicitly, but automatic class selection is regional. Subclass is chosen at
the appropriate unlock level in the authored progression data. A standard
array is allocated by class/subclass priority, actual game ancestry/class
bonuses are applied, and level-dependent ability improvements, hit dice,
HP, proficiency, AC, equipment, languages, spells and spell slots generated.
The existing allocator's mistaken class aliases were corrected for future
creations; prior saved scores are not rewritten. Names are fictional and
historically inspired, not assertions that the named people existed in 79.

NPCs and players use the same CharacterState and common action resolver.
Named sheets include their base array, ability decisions, XP threshold, known
spells and class/subclass feature descriptions. Weapon attack counts grow
with martial levels; ranged weapons use ammunition and thrown weapon stock;
spells consume slots. Explicit class/subclass mechanics include champion
improved critical range, second wind, bounded battle master/open hand/elemental
palm actions, and life domain healing adjustment; third-casting subclasses
have slots and fitting spell choices. Many authored class/subclass features
and non-instantaneous spells remain narrator-only. The supported spell
subset is single-target typed attack/save damage, magic missiles, healing,
and the Lotus Guardian's temporary-HP grant. Broader concentration, area
targeting, reaction spells, complete proficiency trees, movement and all
5e class features are not silently simulated.

The CharacterState serialization and standalone SQLite CampaignStore also
preserve expanded build fields, so a generated actor can be used in that
engine. The manager's encounter director itself uses the existing JSON
campaign as its transaction boundary, avoiding dual live sources for this
path. Full consolidation/migration of the older separate SQLite campaign
and event-replay system is still future work. Explicit action and turn keys
are idempotent; reused keys with different arguments and invalid turns are
rejected. Only a reachable, allowed actor action applies damage, healing or
a condition. Legacy campaigns remain supported via old APIs; this director
requires the Pliny rules version.

## Python agent workflow (Hermes or any agent)

```python
from campaign_mode_manager import CampaignModeManager
m = CampaignModeManager()  # enter existing campaign with at least one PC
m.set_current_region("aethiopia_kush")

profile = m.get_world_catalog().creature_profile("catoblepas")
# Use actual campaign seed plus stable caller-assigned keys.
boss = m.generate_named_npc(
    "lion-temple-warden", level=12, class_id="miles",
    subclass_id="battle_master", race_id="kushitae",
)
e = m.start_regional_encounter(
    "temple-conflict", named_ids=[boss["id"]],
    creature_specs=[{"creature_id":"apedemak_lion_guard","rank":"typical"}],
    location_id="lion_plaque_granary",
)
# Or generate a named boss and encounter in one commit:
# m.start_named_boss_encounter("rival", level=12, class_id="augur")
state = m.get_mechanical_encounter("temple-conflict")
round_no = state["state"]["current_round"]
turn = state["state"]["combatants"][state["state"]["current_turn_index"]]
actor_id = turn["character_id"]
actor = state["actors"][actor_id]
# Choose a legal action and target using the scene's actual distance:
# m.resolve_combat_action("temple-conflict", "r1:warden:1",
#                         actor_id, target_id, action_id, distance_ft=5)
m.advance_combat_turn("temple-conflict", "r1:advance",
                      actor_id=actor_id, round_no=round_no)
# On real defeat and established access, not just on encountering a creature:
# m.claim_enemy_loot("temple-conflict", enemy_id, accessible_remains=True)

# Dungeon generated from a real catalogued location:
# (finish active encounter before entering new combat.)
d = m.create_regional_dungeon("river-cache", "lion_plaque_granary", tier=2, rooms=3)
# m.start_dungeon_encounter("river-cache", 1, count=2)
# m.claim_dungeon_loot("river-cache", container_id, accessible=True)
```

CLI: `/profile <id>`, `/npc <key> <level> [JSON build]`,
`/actor <id>`, `/encounter <key> [JSON options]`,
`/boss <key> [JSON options]`, `/combat <key>`,
`/act <key> <action-key> <actor> <target> <action> <distance>`,
`/advance <key> <turn-key> <actor> <round>`, `/disengage <key>`,
`/enemyloot <key> <enemy>`, `/dungeon <key> <location> <tier> <rooms>`,
`/dungeonfight <key> <room> [count]`, and `/dungeonloot <key> <container>`.
The CLI's explicit loot command is the narrator's assertion that access is
established; saved defeat, region, and receipt checks still apply.

## Validation

`python scripts/validate_rules_data.py` checks all class/subclass builds,
regional references, profile variants, attack dice and saving throws, conditions,
loot tiers, drop quantities and chance, and non-overlap of exclusive loot IDs
with common loot tables. Automated tests exercise each creature and every
rank, all typed attacks through real combat resolution, every regional native
encounter and loot path, all class × region × level combinations, 42 explicit
subclasses, both persistent NPC and PC builds, ammo, spells, critical hits,
phoenix rebirth, failed transactions, dungeon access, and one-time loot receipts
through reload. The `scripts/stress_regional_encounters.py` executable runs
actual headless combats over all regions and several party levels to detect
nonterminating fights and surface weak difficulty distributions. Its simple
policy and fixed distance do not establish definitive difficulty ratings.

### Verified December 24, 2026

- **708 passing repository tests** (previous pass: 499); all rules/data
  validation passes. Tests include 90×3 creature rank validations, 133 live
  action/receipt resolutions, 32×16 regional selection cases, 32×14×5 named
  builds (each generated twice), and all 42 subclass unlocks.
- 512 seeded ordinary encounters and 96 seeded named-boss encounters
  completed without hanging. Three simulated player-equivalent heroes per
  fight; simple strategy; fixed short range; no hand-edited HP in stress runs.
  The ordinary stress run intentionally holds opponent count at two.
- Ordinary encounters: 488 party wins and 24 party losses across 512
  fights after tuning. Hard encounters at levels 1/5/10/15 had 7/5/5/6
  losses out of 64 respectively; one easy level-10 loss. Median level-15
  hard-budget utilization remained 36.5% because native monsters in many
  regions are weaker than an endgame party. This is reported transparently
  via the under-budget warning; auto-count or named opponents/bodyguards
  are preferable to arbitrarily increasing creature stats.
- Solo named boss (party level +4, capped at 20): 91 party wins, 5 losses
  across 96 fights. These are not calibrated probabilities for real players.
  Solo opponents suffer an action-economy disadvantage; optional bodyguards
  are important for tougher fights. No full encounter balance claim.
- Interactive launcher verified with an isolated campaign: inspect phoenix
  profile, generate/persist named NPC, create boss encounter, inspect state
  and context, disengage, generate regional dungeon and room encounter,
  exit/reenter the campaign and inspect the preserved fight.
