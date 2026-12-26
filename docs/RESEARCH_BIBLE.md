# Naturalis Historia: the world in 79 CE

This pass extends the actual game data, rather than adding a lore PDF that the
narrator cannot use. The setting is historical fantasy, not a reconstruction of
a uniform ancient religion. Pliny's Natural History is an extraordinary
encyclopedia of observations, inherited reports, commercial knowledge,
prejudices, poetry, and claims he sometimes explicitly doubts.

## Check a claim during play

For the current region, ask the installed bridge for a single local destination or use the regional list. A primary site or geographic corridor has `evidence_ids`. A fictional location states its status explicitly. A bibliography alone cannot verify a particular scene.

```json
{"method":"regional_content","args":["aegyptus","location"]}
```

Pass an evidence ID to the same bridge read. For example, this checks Alexandria. For the account of healing at Canopus use `aegyptus-canopus` instead.

```json
{"method":"regional_evidence","args":["aegyptus"],"kwargs":{"year":79,"claim_id":"aegyptus-temple"}}
```

Read the passage in its named edition. The returned detail gives the supported claim, uncertainty sets its limits, and the fictional viewpoint offers a possible character response. The `dossier_links` field identifies related paragraphs when the review is current. An empty result leaves the question open. An explicit `include_comparisons` value of true is for editorial work only. Later and undated comparisons do not establish a 79 CE rite or object.

See the [review ledger](../openspec/changes/improve-dm-readiness/region-ledger.md) for source links and outstanding gaps. The [review method](../openspec/changes/improve-dm-readiness/claim-review.md) explains how to update a paragraph after checking the evidence.

## Research method and sources

Retrieved all six public-domain Bostock and Riley volumes (1855–1857) from
Project Gutenberg, totaling approximately 1.43 million words. Built a topical
survey of all 37 books and extracted 2,573 chapter-heading entries. Book 1 is
Pliny's own index and authorities, not a regular chapter sequence. This is a
navigation index and selective research pass, **not a claim to have independently
verified every sentence or read every chapter line by line**. In some cases the
heading index preserves only the first line. References to NH use Bostock and
Riley book/chapter numbering unless marked otherwise; modern section numbering
may differ.

- [Volumes 1](https://www.gutenberg.org/ebooks/57493), [2](https://www.gutenberg.org/ebooks/60230),
  [3](https://www.gutenberg.org/ebooks/59131), [4](https://www.gutenberg.org/ebooks/61113),
  [5](https://www.gutenberg.org/ebooks/60688), [6](https://www.gutenberg.org/ebooks/62704).
- [Mayhoff Latin text and book index](https://penelope.uchicago.edu/thayer/e/roman/texts/pliny_the_elder/home.html).
- [Strabo's Geography](https://topostext.org/work/144) for earlier regional context.
- [Periplus of the Erythraean Sea](https://depts.washington.edu/silkroad/texts/periplus/periplus.html)
  for first-century maritime routes and commerce.
- [Josephus, Jewish War](https://www.gutenberg.org/ebooks/2850) for the post-70
  Judean context; [Tacitus, Histories](https://classics.mit.edu/Tacitus/histories.html)
  and [Agricola and Germania](https://www.gutenberg.org/files/7524/7524-h/7524-h.htm)
  as later, biased testimony, not eyewitness description of everything in 79.
- [Met, World Between Empires](https://www.metmuseum.org/exhibitions/listings/2019/world-between-empires-art-and-identity-ancient-middle-east/exhibition-galleries),
  [Tree and Serpent](https://www.metmuseum.org/exhibitions/tree-and-serpent/visiting-guide),
  [Age of Empires](https://www.metmuseum.org/press-releases/age-of-empires-2016-exhibitions),
  [Han tomb panel](https://www.metmuseum.org/art/collection/search/44791),
  [Walters, Kushite votive plaque](https://art.thewalters.org/object/22.258/),
  [Münster research on Apedemak](https://www.uni-muenster.de/Religion-und-Politik/en/aktuelles/2026/interview_Apedemak_Lohwasser.shtml),
  [Roman Inscriptions of Britain, Bath](https://romaninscriptionsofbritain.org/sites/bath),
  [Iranica, Armenia and Iran](https://www.iranicaonline.org/articles/armenia-ii/).
  These supply material and scholarly comparators. Some objects/inscriptions
  predate or postdate 79; do not assert that an exact piece or ritual was present.
- Greek and Roman literary traditions (Homer, Pindar, Apollonius, Ovid) are
  used as mythic antecedents. A literary myth is not evidence of a local cult
  or a contemporary historical event.

The source registry in `data/world/research_bible.json` includes URLs and dating
notes. Individual additions carry source references or explicitly identify
setting invention. Historical passages are paraphrases; magic effects, costs,
stat blocks, fictional pacts, story seeds and imagined sites are authored
game rules, not claims of ancient efficacy. Ancient medicinal ideas must never
be used as real treatment instructions.

## Design choices

In each of the 32 map regions the dossier covers politics/geography, daily
material life, contemporary or cautiously inferred local myth/cult, and
two-adventure-seed-style situations. Each region has one documented site or
geographic corridor and one fictional playable micro-location, a fictional
local association with a goal, a regional creature and treasure pool, a patron
and associated spells. The dossiers reference the same IDs consumed by the
engine. New natural history entries include nonviolent encounter approaches;
sacred animals, cult workers and hybrid people are not automatically enemies.

A player might negotiate a caravan's unpaid cistern toll near Palmyra, recover a
collector's stolen votive at Bath, investigate a lost deed near Caesarea, repair
a disputed irrigation compact in Parthian Mesopotamia, or exchange a household
memory with a lar at a Campanian vineyard. All are fictional game situations
grounded in the surrounding material and institutional worlds.

Period guardrails:
- Jerusalem's Temple has fallen by 79. The Flavian amphitheater is under
  construction; do not assume Titus' later inauguration or Domitian's reign.
  The specific day of a campaign in 79 matters; Vesuvius must not erupt merely
  because its dossier exists.
- Lesser Armenia, lower Rhine, Numidia, Byzacium and Mesopotamian map labels
  are not interchangeable with subsequent Roman provincial arrangements.
- Han, Kush and Parthia are independent polities; India is not a single polity.
- Pliny's distant monstrous peoples are outsider reports. New fictional
  ancestries are not real peoples, and human cultural additions do not impose
  inherent ability modifiers. Existing legacy racial traits are unchanged.
- Later Annwn/Wild Hunt/St Goes-inspired entries remain retrievable for
  compatibility, but are excluded from default region creature candidates.
  Other inherited lore is not all newly verified; catalogue provenance and
  dating of older entries remains a future editorial task.

## Inventory delta

| Layer | Before | After |
|---|---:|---:|
| Region dossiers grounded in 79 | 0 | 32 |
| Book guides | 0 | 37 |
| Detailed places (historical/corridor + invented) | 0 | 64 |
| Local associations | 0 | 32 |
| Creatures | 29 | 90 |
| Hybrid ancestry/species | 6 | 16 |
| Human culture entries | 15 | 39 |
| Language entries | 12 | 25 |
| Patrons | 12 | 43 |
| Pliny-adapted spells | 13 | 49 |
| Magic treasures | 40 | 84 |
| Mundane trade goods (new) | — | +24 |
| Regional loot themes | 9 | 32 |
| Natural-history resources | 5 | 29 |
| Phenomena | 3 | 13 |

## Agent interface

```python
from dm_engine.world_catalog import WorldCatalog
from dm_engine.rules_data import RulesData

world = WorldCatalog()
print(world.region_bible("aethiopia_kush"))
print(world.regional_content("aethiopia_kush", "location"))
print(world.regional_content("india_trade", "patron"))
print(world.search("book", "basilisks"))
print(world.lookup("book", "nh_08"))
print(world.lookup("creature", "catoblepas"))
print(world.suggest_creature("aethiopia_kush", seed=79, encounter_key="river-1", max_cr=3))
npc, spec = world.creature_combatant("serica_trade", "han_cloud_dragon", "dragon-1", "campaign-1")
result = world.resolve_creature_attack(
    "serica_trade", "han_cloud_dragon", "cloud_sweep", target_ac=15,
    distance_ft=10, seed=79, action_key="enc1:round1:dragon1:action1",
)
print(result)  # proposed raw damage, not yet applied to authoritative HP
print(RulesData(rules_version="2.0.0-pliny").get_spell("lux_solis"))
```

In the campaign CLI:
- `/context` includes 79 CE lore alongside actual campaign state (date-gated
  for other eras, budget-permitting, no automatic story events).
- `/catalog bible aethiopia_kush` fetches the full dossier.
- `/catalog book nh_08` or `/search book basilisks` exposes research.
- `/catalog source met_han` yields a source record.
- `/regional location`, `/regional faction`, `/regional creature`,
  `/regional patron`, `/regional spell`, `/regional magic_item`,
  `/regional item`, `/regional people`, `/regional hybrid` resolve
  actual entries in the current region.
- `/candidate 79 river-1 3` selects a reproducible creature; the narrator
  decides if the interaction is hostile.
- `/loot container-id small_chest` uses the expanded regional tables,
  preserves rarity, records the reward exactly once.
- Python character creation accepts `patron_id` as an optional fictional pact.
  It persists and appears in character context. The ten new fictional ancestry
  modifiers are implemented through the existing allocation system; human
  culture entries gain language mappings instead of inherent ability bonuses.

All 61 new creature stat blocks load into the combatant adapter. Each has an
authored deterministic basic attack with typed damage and reach. The pure
resolver uses existing attack rules, seeded dice, and doubled critical-hit
dice. It does not mutate HP, decide whether an attack is permitted in the turn,
apply resistances or special abilities, or run an NPC automatically. Existing
state mutators and the caller must apply the result exactly once.

All new spells load through the versioned rules overlay. Damage/healing spells
expose structured dice where relevant. Magical loot effects, many spell effects,
and patron pact obligations remain narrator-adjudicated and are explicitly
marked as such; they are not executed automatically by the engine.

## Next engine work

The original audit identified split JSON/SQLite campaign stores; unify them
before expanding action mutation and event replay. Add typed status effects,
spell targeting, concentration, movement modes and saving throws; transactional
attack application and event replay; rule-versioned content evolution; richer
historical-source validation and local language uncertainty; more dated
locations/route topology; more classes/subclasses after checking progression.
Roll outputs are reproducible for this content revision, but expanding loot or
candidate pools necessarily changes future generated results from identical
seeds relative to the previous content revision. Already-claimed containers
remain unchanged.

## Verification

The full repository tests and validator should be run from the checkout with
Python 3.14: `uv run pytest -q`, `uv run python scripts/validate_rules_data.py`.
The new integration suite verifies 32 dossiers and regional links, 37 books,
every regional treasure pool via actual container rolls, each of the 32 local
creatures' NPC creation and reproducible attack, chronological filtering,
source search, spell/patron references, character creation and save/reload.

### Local evidence for shared catalog entries

For a regional creature, patron or treasure, inspect the returned row's optional `evidence_ids` and `evidence_limit` alongside `definition`. Query those IDs through `regional_evidence` for that same region. The definition is shared across regions. A missing link leaves local historical support unresolved.

Try `{"method":"regional_content","args":["syria","creature"]}` and compare the oracular fish in `asia_minor` and `insularum_graeciae`. Only the Lycian account describes the flute oracle. The Syrian account describes attendants calling decorated fish. In the islands the creature can appear, but these passages establish no local rite. For the silver votive, use the `magic_item` catalog. The reviewed motif does not authenticate a magical effect.

### Stock and origin

Use `{"method":"regional_content","args":["india_trade","item"]}` for ordinary stock. The stable definition carries the game base price in `value_cp`. For a real transaction, check the regional adjustment and payment receipt separately. Read `stock_basis` alongside each item.

- **Game supply** means a standard adventuring item is available. The listing makes no historical claim.
- **Reviewed association** points to a source for a material, production technique or trade route. Check `evidence_limit` before attributing the current specimen to a workshop.
- **Unverified association** means the catalog permits the item in play while its regional historical basis remains open.

Look up enchanted objects with `magic_item`. A documented material does not attest an enchanted power. Compare the same rock crystal in `india_trade` and `serica_trade` to see how an unchanged base value can coexist with different evidence.
