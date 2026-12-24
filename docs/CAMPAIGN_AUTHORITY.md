# Campaign state authority and agent turn protocol

## Contract

The live runtime is the **versioned campaign JSON document** in `campaigns/`.
`CampaignRepository` is the only supported writer. `schema_version` describes
the save contract independently of `settings.rules_version`; `revision` is a
monotonically increasing commit number, and `state_digest` detects edits made
outside the transaction API. The configuration file is just a campaign
selection/index, not gameplay state. There is one canonical value for a PC's
HP, slots, equipment, inventory, conditions, hit dice and applied class level
in its roster record. A PC `CharacterState` is a transient derived projection,
not a second mutable saved copy. Named NPC and creature sheets remain stored
once in the campaign's mechanical NPC registry. Immutable action and turn
receipts are historical evidence, never a live fallback state.

Each repository operation takes a per-campaign OS file lock, reloads the latest
state, validates a working copy, then writes a temporary file, fsyncs it and
atomically replaces the save. Directory sync is attempted on POSIX. A result
is returned only after replacement. A failed mutation or pre-replacement disk
failure does not publish a partial state or receipt. Reads through the manager
and trackers wait for a pending transaction; they cannot see half a turn.
This assumes a local filesystem with reliable OS locking/atomic rename; do not
use unsynchronized copies or share the same save via multiple independent
network filesystems. Windows locking has an implementation but this pass was
verified on Linux.

## Agent integration: mandatory sequence

1. `get_turn_context()` (contains committed revision) or `get_campaign_snapshot()`;
   retrieve any extra catalog/actor data needed to make the decision.
2. Submit all writes known for that narrative turn as one `apply_turn` call.
   Pass the **revision just observed** and a stable unique intent key. Do not
   generate new IDs on retry. Use actual mechanics, not invented loot/XP/HP.
3. **Wait for the receipt.** Only narrate the committed result or proceed to the
   next decision after success. If a result was lost, query `get_turn_receipt`
   or retry exactly the same request. The existing receipt is returned, even
   if newer turns have since committed. Different intent under the same key,
   or a new turn based on an old revision, raises `StateConflict`.
4. Use a fresh context before the next independent decision. If combat requires
   the result of one attack to choose the next target or know whether to advance,
   commit that action first and then make the next decision from its receipt.
   An action plus known follow-up writes can be committed together; an illegal
   advance after decisive combat rolls the entire batch back.

```python
from campaign_mode_manager import CampaignModeManager
m = CampaignModeManager()
m.enter_mode()
state = m.get_campaign_snapshot()
rev = state['revision']
receipt = m.apply_turn('session-3:turn-8', rev, [
    {'method': 'record_npc', 'args': ['scribe', {'name': 'Petosiris', 'status': 'active'}]},
    {'method': 'add_plot_hook', 'args': [{'hook_id': 'scribe-map', 'title': 'The hidden map', 'description': 'Find the map'}]},
    {'method': 'award_xp', 'args': ['scribe-discovery', 50, 'Found the scribe'], 'kwargs': {'source': 'narrative'}},
    {'method': 'set_world_flag', 'args': ['scribe_found', True]},
])
# Only use this result for narration AFTER the synchronous call returned.
print(receipt['revision'], receipt['results'])
# Recover the originally committed result on a brand-new manager if needed:
print(m.get_turn_receipt('session-3:turn-8'))
```

CLI equivalent: `/turn session-3:turn-8 17 [{"method":"set_world_flag","args":["scribe_found",true]}]`
(use the actual revision from `/status` or `/context`, not 17 blindly).
`/createpc` accepts a JSON object with `character_name`, `character_class`,
`character_race`, `ability_scores`, and optional build fields. Valid individual
manager write methods still synchronously commit, for old scripts. For new
agents, use `apply_turn` so multiple intended state writes are all-or-nothing.
The engine cannot know about a write an external model has not submitted;
that model must obey this request/receipt handshake and not narrate speculative
outcomes. Do not invoke legacy trackers from inside a batch; the manager has
native `record_npc`, `record_location`, `record_narrative_beat`, `set_relationship`
and `set_extension` operations that join the existing transaction.

## State contents and extension

- Campaign identity, rule version, revision and digest at the document root.
- Roster: actual abilities / applied level, XP tracker (earned vs applied level),
  HP, slots, inventory/owned equipment references, conditions, hit dice,
  patron, learned languages and narrative metadata. `combat_runtime` contains
  only non-overlapping ephemeral effect metadata, not a cached character.
- `game_state`: region, clock/flags, frozen NPC/creature sheets, encounters,
  action receipts, dungeons, current cell, recovery and loot receipts.
- `story`, registries, session history: narrative hooks, quests, relationships,
  reputation, facts, locations and beats. Previous relationship logs are
  narrative records; structured directional relationships live in `relationship_map`.
- `turn_receipts`, `xp_receipts`, `level_up_receipts`, `rest_receipts`:
  idempotence and historical audit. Receipts do not double as mutable state.
- Extensible data: `set_extension(namespace, key, json_value)` in a turn, stored
  under `extensions`, cannot overwrite mechanical core fields. Unknown existing
  JSON fields are carried through commits. Add new typed operations to the
  allowlist and test migration and conflicts before bumping schema version.

`get_campaign_snapshot()` gives a detached versioned export, suitable for an
external checkpoint. It is not a second writable store. Explicit modifications
to `manager.active_campaign` or `manager.active_character` followed by
`save_campaign()` are supported for legacy agents, with optimistic
baseline/digest conflict detection. A dirty draft must be committed or discarded
before context/turn submission. **Stop writing campaign JSON directly with
`open(..., 'w')`**; a write outside the repository invalidates the digest and
is rejected on the next read instead of overwriting it. For external edits,
preserve both copies and reconcile explicitly; do not remove the digest to
bypass the safety check. An older engine must not write a migrated campaign.

## Existing campaigns and XP

A legacy schema-0 save is read without modification. The first successful
mutation writes a byte-exact backup in `campaigns/.legacy-backups/` and
migrates the live document. For contradictory cached `combat_state` vs roster
values, the roster is chosen (the old manager already declared that authority
for HP); missing roster fields are recovered from the cache. The migration
records conflicts and retains the complete original file in the backup. No
cache survives as a second live PC record. The original's unknown metadata,
legacy XP histories, equipment, existing encounter keys, dungeon graphs,
loot receipts, and actor IDs are not regenerated. If duplicate or missing PC IDs
prevent an unambiguous save, reject rather than guess or discard a character.

Older builds supported independent `XPTracker` serialization and manual
level-up decisions, so existing characters may already have XP and applied
levels. Do not reset them. Existing tracker totals and history are preserved;
legacy top-level XP aliases are migrated to the tracker where applicable. New
level-N PCs without a previous tracker begin at the level-N XP threshold.
Victory rewards are now awarded in the **same commit as the decisive action**,
using the encounter's authored/estimated XP and splitting equally among its
participants (including downed party members). Remainders follow the frozen
party order. No reward on defeat or disengagement. No retroactive award for
historical completed encounters; that could double-count manually awarded XP.
`award_xp` supports explicit narrative/check/milestone or legacy-manual awards,
with stable keys; it does not need a separate XP file.

Earned level is not automatically applied before player choices. `apply_level_up`
requires eligible XP plus any required ability increases and subclass choice;
updates applied level, ability scores, HP/max HP, hit dice and slot capacity
atomically. Existing expended slots stay expended; new capacity is added.
Zero-HP characters are not resurrected by a level-up. HP uses fixed average
hit die plus Constitution modifier and retroactive Constitution adjustment.
Explicit spell choices are supported; exhaustive class spell acquisition and
full 5e leveling features remain outside this implementation. The older
standalone XPTracker is a pure helper, not an independent persistence writer.

## Older SQLite runtime

The standalone `CampaignStore`/`EventStore` APIs remain for compatibility and
isolated tests only. They are NOT a second writer for live JSON campaigns.
Use a one-way import from a read-only consistent backup:

```python
from dm_engine.legacy_import import import_sqlite_campaign
saved = import_sqlite_campaign('old.db', 'legacy-campaign-id', 'campaigns',
                               starting_region='italia')
print(saved['campaign_id'])
```

The importer never modifies the source DB, preserves IDs, typed state,
locations, inventory, quests, flags and prior events for audit, detects a
changed source on repeat import, and refuses overwrite. It retains the source
rules version; a traditional SRD campaign must be explicitly converted before
using the Pliny director. Stop writing the old campaign after choosing the JSON
import as the active authority. No automatic cross-database sync or attempted
reconstruction of missing historical events. SQLite replay now uses the stored
snapshot watermark and replays the recorded slot, HP, condition, transfer and
location mutations. Without an anchored complete snapshot it fails explicitly
rather than pretending an empty replay is valid. This is legacy audit tooling;
for live JSON recovery use the committed file, revision and receipts.

## Related integration fixes

Canonical class aliases resolve case-insensitively; base class names lacking
an authored adapter (e.g. warlock/paladin/sorcerer) fail explicitly. Starting
inventory and ammo persist. Versioned spell aliases resolve to the actual
Pliny action. Unknown starting regions, race, invalid PC level, day/hour/season,
reputation and fractional coins reject in advance. Custom cultures are possible
only via `allow_custom_culture=True`. Hybrid-disable settings are enforced.
Named actor/PC location projection follows campaign region. The context
includes canonical PC HP, slots, XP, hooks, party state, relationships and recent
recaps, with a compact fixed ground-truth block at low budgets.

Typed spell damage now applies authored affinity modifiers and compatible
Sol/Mars/Notus damage hooks before half-on-save and damage defenses, recorded
in the action receipt; elemental DC modifiers apply before saving throws.
These obey the relevant campaign settings. This does not implement all
narrative planetary, wind, patron, ritual or magical item effects. Learning
proficiency can be recorded after the narrator invokes the existing study
resolver. Buying, selling, transferring, equipping, HP changes and rest have
manager-level transactional operations; the DM still establishes safe elapsed
time and access. Outside rest is an explicit narrated event, not a simulated
calendar or automated daily-rest restriction. Dungeon recovery retains its
stricter expedition rules. Full physical combat movement, area targeting,
reaction/concentration, death saves/revival and social simulation remain
future work.

## Verification

`uv run python -m pytest -q`; `uv run python scripts/validate_rules_data.py`;
run existing `stress_regional_encounters.py` and `stress_procedural_dungeons.py`.
New `tests/test_campaign_authority.py` checks migration/backups, revision and
hash validation, blocking read, stale drafts, fault rollback, duplicate receipt,
actual victory XP, level-up choices, story and HP projection, and legacy
snapshot replay/import. For the actual agent-facing tests, use a fresh isolated
`PLINY_TEST_ROOT` and run the scripts in `scripts/agent_playtest/` in order:
`agent_playtest.py`, `supplemental_playtest.py`, `boundary_playtest.py`, and
`turn_fault_playtest.py` (last is independent). The first scripts may see
legitimate party defeats. To test a complete exploration path on demand, set
`PLINY_CONTROLLED_SIZE=small` for a separate run; the real rolled discovery is
preserved and a distinct GM-requested easy dungeon is generated. No original
save, player character or actual campaign should be used for these tests.
