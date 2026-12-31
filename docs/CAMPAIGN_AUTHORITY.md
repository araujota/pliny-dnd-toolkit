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
4. Use a fresh context before the next independent decision. In active combat,
   `combat_context` returns one committed revision with current actors, actions,
   targets, resources, ongoing effects and interrupt windows. Submit an explicit
   `resolve_combat_turn` plan as the sole operation in `apply_turn`. Its native
   operations and conditional advancement commit together; it stops on defeat,
   a changed turn, an unresolved interrupt, or a new player/reaction decision.
   Read its `after` and `stop_reason` before narrating or continuing. If further
   choices depend on unknown results, declare only the known prefix. A legacy
   unconditional batch still rolls back if its planned advance is illegal.
   `resolve_pending_reaction` resumes only the stored incoming attack or movement
   after the defender responds. `resolve_hazard` commits explicit group saves and
   damage in one transaction. Neither operation bypasses dice or state rules.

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

Review the result counts even on exit zero. GAME_OUTCOME records a party defeat.
SKIP_GAME_OUTCOME marks a dependent scenario without survivors. Neither counts as
a passed scenario. The follow-up checks compare the main results.json to the
saved party and verify that narrator context does not invent a rescue after
defeat. A FAIL in any suite exits nonzero after recording its report.

## Bounded rulings

The [combat procedure](../.agents/skills/pliny-dm/references/combat.md) documents supported sources and costs. The bridge exposes `adjudicate_effect` through the same turn boundary as attacks. For example, when a previously established roof collapse causes nine points of bludgeoning damage, one operation in the batch can be

```json
{"method":"adjudicate_effect","args":["roof-1","TARGET_ID","damage"],"kwargs":{"source":"hazard","reason":"Temple roof collapse","encounter_key":"COURT_KEY","damage_type":"bludgeoning","amount":9}}
```

Replace the example IDs. Reusing an effect key with different inputs rejects the batch. Exact retries return the prior before/after receipt. Rulings use the same defenses, temporary HP, rebirth, defeat, room and XP settlement as typed attacks. Damage and healing accept positive integers up to 400, the upper bound of the current 40d10 ruling scale. A recovery requires an established fictional source. A human or DM must judge that evidence. The engine checks the category, actor, scene, resource limits and turn budget.

## Wild Shape and survival

See [the 2014 druid rules](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/classes#Druid) and [the toolkit policy](../data/rules/wild_shape.json). In this adaptation familiarity means an ordinary catalog beast of the current region, including universal entries. Sacred and marvel animals are excluded. The normal druid limit is CR ¼ at level 2, ½ at 4 and 1 at 8. Moon uses CR 1 at 2 then floor(level/3) from 6. The Feral Master ranger gets CR ½ at 7 and 1 at 11. Swimming unlocks at level 4 and flight at 8. The query marks unimplemented elemental variants unavailable.

Two transformations recharge on an eligible short or long rest. Entry takes an action except Moon's bonus action. Voluntary reversion costs a bonus action. The form lasts floor(level/2) hours at 600 rounds per hour. Advancing rounds or the calendar consumes duration. Resting ends the form before recovery. The underlying roster owns the PC's identity, HP, mental scores, inventory and spent slots. Physical scores, defenses, movement and actions come from the typical creature. Equipment merges, spells cannot be cast and a broken form passes excess damage through once. A passport preserves spent uses and cannot export an active form.

Health and custody are separate. At zero HP use one death save per actual step, at most once per combat round. Natural 1 adds two failures, 20 returns the actor to 1 HP, otherwise 10 succeeds. Three successes stabilize, three failures kill. A new injury at zero breaks stability and adds a failure. A conscious ally can attempt DC 10 Wisdom (Medicine) or provide an established recovery. In combat use the acting helper and active encounter. The [combat procedure](../.agents/skills/pliny-dm/references/combat.md) lists operations. Captives, downed, stable and dead party members skip rest benefits while the shared clock advances once.

## Checks and advancement

[World procedure](../.agents/skills/pliny-dm/references/world.md) and [reward procedure](../.agents/skills/pliny-dm/references/rewards.md) describe the decision flow. Named check streams use the check key and each participant ID. Class saves and the 18 skill mappings are explicit in src/dm_engine/campaign_checks.py. PCs use saved skill IDs. A check may opt into the existing impact table. Only successful contributors to a successful check earn XP. Group ties use the total of the participant at rank ceil(group size / 2) on each side. Pursuits end at three net successes or failures.

An award records the beneficiary's original outcome key in XP history. Victory still uses the encounter's authored budget. Scene and check awards use the progression tables. A different turn key never grants the same event twice. Existing legacy manual awards without an explicit source ID use the award key as identity. The engine cannot infer that differently named events describe the same event, so retain the original key.

## Party knowledge across sessions

For an exact solo ID, request `context --campaign ID` with a short JSON query such as `{"query":"porter linen jetty"}`. Verify the successful envelope identifies that campaign. For ambiguous names list and clarify first. The agent list includes only IDs, titles, creation and last-session dates, and session and character counts. Descriptions remain available to trusted local manager callers. Present distinct choices and wait for selection. Never pass a display suffix alone as a campaign ID. An identity conflict or failed list requires reconciliation before continuing. The manager refuses symbolic link aliases and files whose internal ID differs from the requested ID. Search only the scoped bridge view. A targeted read can retrieve older clues without exposing an entire save.

```json
{"method":"campaign_recall","args":["porter linen"],"kwargs":{"limit":4}}
```

Write a durable, player-visible statement in the same committed turn as its known consequences. The following is one operation inside the turn's operations array.

```json
{"method":"record_narrative_beat","args":[{"beat_id":"jetty-1","description":"The porter says a linen bundle left before dawn.","party_fact":{"kind":"testimony","source":"Porter","terms":["jetty","linen"]}}]}
```

For a correction use a new beat ID and set `party_fact.supersedes` to the original ID from the same source. A different witness gets a separate account. Earlier query terms in `prior_matches` can help locate a correction without confirming the original words. Keep secret notes outside party facts. Never infer that an NPC has heard what the party knows. Receipts, inventory and actor state remain authoritative for mechanical effects.

A recalled fact includes `committed_revision` only when the saved beat, the requested operation and its result match. If multiple committed turns recorded the same beat, it names the first matching revision. An older save may have no such evidence. Use the fact itself for repeating testimony. A complete turn receipt is a private recovery record which can contain unrelated NPC secrets in both requests and results. Do not fetch it just to repeat public dialogue.

Under a tight context budget, the engine keeps complete high-ranking accounts when they fit. A short fixed notice points to the appropriate follow-up read if the full set would be dropped. This notice can extend the minimum required context alongside region, dungeon and current authority. Absence of a quoted clue in a compact view alone never disproves it.

### More than one page of party knowledge

If the first context page does not settle a question and includes `next_cursor`, copy that value into the next read. The example below assumes the context query was porter. Substitute the returned value for CURSOR.

```json
{"method":"campaign_recall","args":["porter"],"kwargs":{"limit":10,"cursor":"CURSOR"}}
```

Repeat with the newest cursor until the relevant evidence appears or `more` is false. A cursor continues both the ranked fact list and matching identity hints. One list may end first. Changing the page size is safe. A changed campaign, revision or search term requires a fresh read without a cursor. Compact context can omit records and the cursor together. Start from the first page in that case.

The cursor is a consistency check, never a permission. Each request still selects its campaign explicitly. The newest account wins a tie in search relevance. The final result is the oldest only among equally ranked matches. For a chronological question, use one shared witness name and compare committed revisions where available. Never guess sequential IDs or infer history from the spelling of an ID.

### Party selection during a rest

Outside a dungeon, omitting `player_ids` from `rest_party` requests recovery for the active PC only. For a group rest, supply every requested PC ID exactly once, including anyone whose eligibility must be assessed. An empty list, repeated IDs and blank entries are invalid. For a short rest, supply only nonnegative integer hit-die allocations and never spend a die on an ineligible character. Check each participant’s `skip_reason` before describing recovery. One rest advances the clock once. Stabilization does not release a captive and release does not restore HP.

## Continuity and player knowledge

The snapshot carries a continuity journal when used. The host bridge exposes [typed operations](AGENT_OPERATIONS.md) and [procedures](../.agents/skills/pliny-dm/references/continuity.md). The context envelope can include a small continuity routing hint. Follow it before speaking for an NPC or acting on an old reply. It deliberately omits the facts and response text.

- The trusted host chooses the verified audience. The repository, context command, receipts, discovery, party recall and campaign management commands are privileged. Audience parameters select a projection. They provide no authentication. A party claim is suitable for the whole party, including later members. Use individual knowledge records for facts learned only by those present.
- Legacy validated party facts are projected as claims with a reserved `beat:` prefix. An identifiable receipt dates the claim. Missing evidence of a date falls back to the import revision. No witness is inferred. Reads leave saves unchanged. Previous deliveries and private knowledge cannot be reconstructed from unstructured transcripts.
- Historical views project the claims and dated knowledge edges at a revision. Membership uses the current roster and seat bindings. These views do not restore a past mechanical snapshot. For disputed history, check provenance and the original receipts.
- Context budgets count compact JSON characters in the packet. The wrapper reports mandatory size and optional omissions. Recent text is the last three matching confirmed deliveries. Host packets omit raw secret claims from ranked recall. Cast knowledge, host prompts and delivery text can still be sensitive.
- A repeated check uses mechanical participants, ability, skill, save and opposition to determine identity. Changing a label, DC or prose alone cannot reroll it. A genuinely distinct attempt using the same skills needs an explicit reason and ID. Only a single check without awards or consequences supports direct replacement. Reverse dependent changes through authorized domain operations. Reveal a hidden result through roll_history after reveal_roll.
- The delivery digest identifies exact text. Literal claim checks are a safeguard. A DM still verifies fidelity, implications, redactions and factual support. Do this before sending. A Telegram publication commits the outcome first, then records verified delivery at a separate revision. Retry with the saved text. The watcher can finish acknowledgement after a disconnect. Routine solo play needs no explicit acceptance.
