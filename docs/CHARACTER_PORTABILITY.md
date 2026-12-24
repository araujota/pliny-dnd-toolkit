# Character passports: continue an adventurer in another campaign

Character portability is built on the revisioned campaign repository, not a
second live character database. A **passport** is a detached, versioned JSON
snapshot of one character at a quiet checkpoint. No global service, new account,
or agent-specific storage is required. It is not a full campaign save.

## Choose the mode deliberately

- **Copy / branch (default):** carry the character's current build and progress
  into a fresh or existing campaign. The original stays exactly as it was.
  The two branches progress independently. No campaign is overwritten.
- **Transfer / depart:** when explicitly requested, retire the playable source
  instance and continue in a particular destination. The full original is
  archived (not deleted), including its old campaign-local ID. The source
  transaction issues a destination-bound passport and durably records it.
  Arrival is a separate, recoverable destination transaction. There is no
  distributed transaction, global exclusivity, or automatic cancellation
  across disconnected files/devices. Never claim arrival before it commits.

A destination cannot have two simultaneously active instances of the same
lineage. Each imported instance has a distinct local ID; origin and immediate
source campaign, character and revision are preserved. A later transfer back
to a previous campaign creates another local instance, not a rewrite of that
campaign's historical character. Independently played copies cannot be merged.

## What comes with the character?

Race/culture, class/subclass, applied level, ability scores, allocation audit,
XP including history and pending level-up, names and personal descriptions,
patron, learned languages, skills, features, spell choices, owned and equipped
items, magic-item metadata, coins, gems/trade goods, personal achievements,
HP/max HP, spent spell slots, hit dice, temporary HP without an encounter-bound
timer, persistent conditions, and existing death/stability indicators. An
import is **not** a rest, resurrection, new character allocation, XP award,
level-up, or starting loot roll.

Prior character history, old location and personal relationship records are
preserved as **historical** information in `prior_campaign_history` (inspect it with the read-only `character_sheet` query), with
per-hop provenance and old unknown character metadata kept inert. The destination
has its own active location, quests, NPCs, relationships, factions, story,
sessions, flags, dungeons, combat, rewards, RNG seed and clock. No world map,
party roster, encounter cache, or loot/XP receipt from the source is activated
in the destination. XP award history remains personal history, not a second
award ledger.

Export/import requires a quiet checkpoint outside dungeons and active combat.
A suspended fight involving the source PC must be resolved first; imports
also reject a destination with active/suspended combat. Resolve encounter- or
time-bound effects before portability. Do not use this as a combat escape.
A departed source character cannot receive new XP or loot, take a turn, or
be selected for play. Prior encounter records remain inspectable. A dungeon
whose fixed party includes a departed PC retains its map and history but
cannot be re-entered by that broken party; no replacements or respawns.

Passports are for compatible Pliny rules (`2.0.0-pliny`). Unknown IDs, illegal
subclasses, impossible slots, inaccessible hybrid settings, corrupt packets,
and inconsistent ownership reject instead of silently changing the build.
For a deliberately custom culture, explicitly approve
`allow_custom_culture=true` on preview and import. Old Pliny JSON saves can be
read through the existing non-destructive migration; missing legacy runtime
fields are derived only as the source engine would derive them. Existing XP
is not reset. Unsupported legacy rules, unrecognized free-text gear/spells or
inconsistent sheets need explicit reconciliation, not guessed conversion.

## Agent and human workflow

Use a trusted checkout with its already-installed interpreter. All examples
use the portable JSON bridge (on Windows use `.venv/Scripts/python.exe`);
no dependencies are installed during play. Exact source and destination IDs
are required. Read responses have a `result` object, and every mutation to
an existing campaign uses the `turn` receipt contract.

### Copy to a campaign (including a brand-new one)

1. List campaigns, select explicit source, and run the `characters` read to
   obtain the character ID. Do not infer identity from a display name.
2. Read `character_export` on the source with the exact character ID. Its
   `result` is the passport. Save just that JSON object for future/cross-machine
   import if desired. Treat it as private user data.
3. Select the destination; if starting a new adventure, explicitly create
   the campaign and record its returned ID. A newly created campaign is
   empty until import commits. If creation response is lost, list before
   creating again.
4. Read `character_import_preview` on the destination using the exact passport.
   If incompatible, stop. No source or destination sheet is changed by preview.
5. Fetch the current destination revision, then commit a turn with
   `{"method":"import_character","args":[PASSPORT]}`, where PASSPORT is the
   actual JSON object (not a string or reconstructed sheet). Use
   `kwargs:{"make_active":false}` if retaining an existing selected PC.
   An empty campaign selects its first imported PC. Read the committed result
   and fresh destination context before continuing narration.

For example (shell JSON objects shown without fictional packet contents):

```sh
.venv/bin/python scripts/pliny_agent.py read --campaign "$SOURCE" <<'JSON'
{"method":"characters"}
JSON
# Substitute the real ID from the roster:
.venv/bin/python scripts/pliny_agent.py read --campaign "$SOURCE" <<'JSON'
{"method":"character_export","args":["VERIFIED_CHARACTER_ID"]}
JSON
```

Store the returned passport exactly, including its digest. Do not hand-edit
it. The SHA-256 digest detects accidental corruption; this is **not** a signed
or authenticated character, and the engine is not an anti-cheat server. Only
import passports from the player/GM's trusted campaign or a confirmed file.
Do not expose private character metadata or source notes in a shared channel.

### Explicit transfer (retire source, then arrive)

1. Get a copy passport as above, then preview it against the **actual** target.
   An unavailable/invalid target is not permission to retire the source.
   Ask before retiring the source if the player asked only to use the same
   character in a new adventure. Default to a non-destructive copy.
2. On the source's current revision, commit `depart_character` with arguments
   `[departure_key, character_id, destination_campaign_id]` and
   `kwargs:{"expected_export_digest": VERIFIED_PREVIEW_PASSPORT_DIGEST}`.
   This must be the same source export just previewed. If source revision or
   sheet changed, it rejects; read and preview again. Do not combine with
   gameplay in the same batch.
3. After the source receipt commits, get its `results[0].passport` (under
   the turn response's `result`). It is a **transfer** passport, bound to
   that destination, and differs from the preview copy. Never import the
   preview packet instead of the issued packet.
4. Import the issued passport in the destination's own committed turn, then
   verify its fresh context. Exact source and destination request retries
   are idempotent, and reusing the same passport cannot duplicate a roster
   entry even under a new turn key.
5. If the departure response is lost, read the original turn receipt or
   `character_departure` with the same stable departure key. It is also
   discoverable from the source `characters` read's transferred list. If
   destination import fails, preserve the issued passport, fix only the
   actual destination blocker, and retry the same request or refresh the
   expected revision if the first request did not commit. Do not retire a
   second time or create a substitute character. Source retirement is
   already durable; report a pending arrival until its commit succeeds.
   There is no automatic un-retire/retarget command; if arrival is impossible
   the complete source archive and receipt remain available for GM-assisted
   recovery. For a later return after successful arrival, transfer back
   normally. Do not re-import an old consumed packet to resurrect a departed
   instance.

The interactive campaign console supports `/characters` (with IDs),
`/characterexport <id>`, `/characterdeparture <key>` and `/turn` for import
and departure. The Python API exposes `export_character`,
`preview_character_import`, `import_character`, `depart_character`,
`list_characters`, `get_character_sheet`, and `get_character_departure` on the manager. Agent writes
must use `apply_turn`, not standalone helpers or manually edited save files.

Multiplayer identity, hosted synchronization, and decision windows are not
implemented by character portability.
