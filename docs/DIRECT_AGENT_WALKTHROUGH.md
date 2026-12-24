# Pre-merge direct agent playthrough — 24 December

## Method and scope

Ellie played the DM and synthetic player roles interactively, choosing each
next action from the previous actual engine response rather than running the
pre-existing scripted playtest. A disposable loopback Convex deployment was
started with the real relay HTTP actions. Each tool request invoked the actual
`pliny_agent.py` or `pliny_multiplayer.py` shell bridge in a fresh process, or
a private synthetic Telegram webhook representing a player's action. No
production saves, bot token, real Telegram users, live Hermes credentials,
or production deployment were involved. No dice, HP, NPC sheets, chamber
links, inventory, or combat XP were hand-edited. The narrative milestone was
explicitly adjudicated as such through the supported award API.

The manual transcript contains **207 gameplay/control/read requests** plus
one stop signal: 68 successful solo CLI requests, 92 successful host CLI
requests, 37 Telegram webhook requests, and 10 rejected host/solo requests.
Some rejected reads were catalog discovery (e.g. guessed bow ID); others
were deliberate boundary probes. The webhook's HTTP success is an
acknowledgment, not evidence that a response counted as a vote; readiness
was verified separately. This is an agent-driven acceptance walkthrough, not
a claim that an externally installed Hermes model or Telegram user was used.

## 1. Solo session, catalog, actual combat and XP

- In Italia, created Aulus as a Roman Rerum Investigator, Sol patron,
  `ictus_invisibilia`, dagger, standard array: INT 17, CON 15, HP 8/8, two
  first-level slots, XP 0. The campaign was created/played with the CLI
  launched **without any relay credentials**.
- Committed the missing-scribe hook, NPC, Sunday hour and summer. Read the
  actual regional context and spell rules. Recorded a 275-XP narrative
  investigation milestone; this was not combat XP.
- A lesser wolf had 9 HP, initiative 17 vs PC 10. An attempted out-of-turn
  cast was rejected. The wolf had only a 5-ft bite and the narrated canal
  blocked closing the distance; its actual turns passed at 30 ft. The two
  legal celestial casts did 8 and 11 damage respectively under Italia's
  opposed elemental affinity. First-action retry returned the same receipt,
  revision and rolls. Defeat awarded exactly 25 XP: 275 → 300. The real
  initial spell stock was exhausted, not reset.
- The player selected School of Evocation, advancing to applied level 2,
  14 max HP, and 1/3 slots (both used slots remained used). Body-loot roll was
  legitimately empty; no extra reroll or reward.
- Recovered the scribe, completed the hook, recorded a session and opened
  an established small reward chest. Contents included 5 asses, 100
  sestertii, 4 denarii, marble, grain and four gems. Bought and equipped
  a pugio at the catalog value of 200 cp, sold grain for 50 cp, rested at
  a safe inn, then traveled to Aegyptus.
- Dungeon discovery at the Nile bank rolled 17 against threshold 4: miss.
  The attempt was left as a miss; no generated site was invented.

## 2. Portable character and procedural dungeon

- At XP 300, level 2, 1/3 slots, copied Aulus to a new Aegyptus campaign.
  Preview/import succeeded, preserved the build and lineage, assigned a
  new local ID, and left the original at revision 9 at the time of copying.
- In the independent copy, explicitly established a large fictional tomb
  (not a reroll of the original discovery). The engine generated **Desert
  Shaft Tomb of the Broken Seal**, 17 linked cells, deepest boss cell 13,
  named leader Isidora of Egypt and a horned serpent retinue. Inspected
  the real named PC-esque actor: class, level, AC, gear and class actions.
- Rested legitimately and entered the actual entrance. Attempted teleport
  from cell 1 to boss cell 13: rejected as nonadjacent. Moved to cell 2.
  Attempted to open its chest while the room's guard was alive: rejected.
- A typical horned serpent had 11 HP. A legal spell dealt 11 force damage;
  victory awarded +50 XP to the copied Aulus (300 → 350). Remains were
  legitimately empty. Opened the registered common Egyptian chest:
  a torch, Roman coin denominations, and a **Faience Ankh of the Ferry**
  magic item. Reopening returned the original receipt without extra loot.
  Wrote a cell note, exited through cell 1, entered again, and revisited
  cell 2. Room remained cleared, serpent HP 0, visits 2, note persisted,
  chest opened. Retreated and exited without exploring the remaining
  unsafe rooms.
- Exported this evolved copy, previewed a third campaign in Numidia, and
  explicitly departed. Retrieved the durable transfer passport by departure
  key, imported it in the destination, verified level 2, XP 350, 2/3 slots,
  torch and ankh. Former instance appeared archived and was absent from
  its active roster. No original campaign or world state transferred.

## 3. Solo-to-party transition and guest experience

- Returned to the original Aulus campaign, now revision 12, in Aegyptus.
  It had no multiplayer key. Opt-in enablement produced revision 13 and
  a unique room code. Compared complete pre/post values: original campaign
  ID, characters, game state, story, NPC registry and turn receipts remained
  identical. Only multiplayer metadata/revision changed.
- Opened an owner-only window. Charys entered via a synthetic private
  Telegram `/start CODE` deep-link update, submitted a level-2 Greek
  fighter build request, and remained pending without becoming a required
  voter. Attempted hosted state step before the owner responded: rejected.
  Ordinary solo `turn` while enabled: rejected. Owner's actual inscription
  decision sealed, committed and published.
- Admitted Charys, Zealander (Egyptian priest), and Orniphius (Roman archer)
  as actual level-2 PC sheets at the safe checkpoint. Rejoining Charys with
  the same Telegram identity did not duplicate the seat. The first shared
  window awaited all four characters. `/status` did not count as an
  intention. From the owner's actual relay outputs:
  - Waiting on Charys, Zealander, Orniphius and You.
  - Waiting on Charys, Zealander and Orniphius.
  - Waiting on Zealander and Orniphius.
  - Waiting on Orniphius.
  - All players ready. Waiting for the DM.
- Explicit `/pass` counted as a response; attempted premature publication
  rejected. The DM read the sealed intentions, recorded the group's
  narrative decision and made one actual discovery roll (5 vs 4, miss).
  Honored the miss; did not reroll. The party encountered an extortionist
  in the subsequent, distinct narrated scene.

## 4. Actual four-human-seat combat and recovery

- All four players independently chose to resist. Committed an actual
  level-3 Miles/Battle Master named boss encounter against Isidora of Egypt
  with HP 28, AC 19, spear, mail and shield.
- Followed the saved initiative, including her sweeping maneuver (Charys
  succeeded on the real STR save), Charys's gladius attack, Aulus's force
  missile casts, Zealander's pugio critical hit, Orniphius's actions,
  boss Second Wind (+10 actual rolled healing), subsequent spear strike
  hitting Charys for 4, and explicit pass. Each combat prompt required
  **only the controlling seat** for the actual PC at initiative. Orniphius
  trying to act during Charys's window did not count or unblock it.
- A real issue emerged: Orniphius's bow was equipped but the old creation
  flow did not supply ammo when the host omitted the starting stock.
  A bow attack failed deterministically, with neither action nor initiative
  consumed. Recorded a factual correction beat, published it, opened a
  new window for that same PC, and accepted the player's substitute dagger
  action. No manufactured ammunition, free heal, or falsified roll.
- Three real rounds ended with Aulus's last spell (11 damage) defeating
  Isidora. The decisive commit awarded exactly 255 XP, split **64, 64, 64,
  63**. Final PC totals 364/364/364/363. Aulus's three slots were exhausted.
  Shared next window collected all four responses; claimed the actually
  accessible boss loot (2 asses, 13 sestertii, 5 denarii, hasta, lorica
  hamata, round shield), and spent one of Charys's hit dice during a
  legitimate short rest: 16/20 → 20/20, one hit die left. Other PCs' resources
  stayed consistent.
- At a subsequent sealed group decision, explicitly established a discovered
  fictional map hook: **Desert Shaft Tomb of the Red Sand**, small, four
  actual level-2 participants. Entered, moved to the adjacent guardian cell
  with three planned horned serpents (125 estimated XP), then opted to
  retreat together and leave through the actual entrance. The map, guards
  and state were retained. A fourth guest joined the lobby inside the
  dungeon; admission was rejected until a safe regroup, and the next
  required voter set remained the four current PCs.
- In the independently transferred Numidia campaign, enabled a separate
  room and tried Charys's same active Telegram identity. No second active
  seat was created in the new room.

## 5. Issues fixed before merge

| Finding | Resolution and verification |
|---|---|
| Sale correctly credited the coins but `coins_received` was empty. | Return the actual denomination delta from before/after wealth. Direct subsequent sale returned 2 asses + 3 denarii = 50 cp. |
| New ranger with equipped bow, but omitted starting ammo, could not fire. | Grant 20 matching units at **new character creation only**, respect explicit count/opt-out, do not add to imported/existing sheets. Direct fresh archer began with 20; actual missed arrow consumed exactly one, leaving 19. |
| Guest rejoining another room was refused correctly but the message implied a release operation that did not exist. | Explicitly support `/leave` for pending lobbies; state that active-seat release/switch is not yet supported. Regression verifies pending leave and join, active-seat refusal. |
| Code review found that replying to an older Telegram bot prompt could be attached to the currently collecting decision. | Persist outbound prompt/status message-to-window mapping; verified private bot Reply must map to the current window. Reject old or unknown bot replies without recording a vote. Tests exercise actual HTTP webhook with old/new/unknown reply IDs. This edge was identified by code inspection and verified after the fix with synthetic Telegram metadata, not claimed as a live Telegram reproduction. |

The canonical skill, native Claude Code and OpenClaw mirrors, root
`AGENTS.md`, new root `CLAUDE.md`, and setup guides now explicitly cover both
owner **hosting** and guest **joining somebody else's campaign**. A guest
uses the actual bot invite, never creates a duplicate campaign or receives a
host credential. Private passports require GM review, not automatic import.

## Production acceptance remaining

The local Convex deployment, actual Python engine, receipt guard, and synthetic
Telegram identities were exercised interactively. Actual Telegram bot send/edit
delivery and installed Hermes API host integration still need the configured
production bot and restricted DM profile. The relay regression uses mocked
Telegram delivery and the live relay acceptance uses a synthetic Hermes API
receiver, not a claimed real model invocation. Active-seat release/switch,
host migration/disable, and automatic guest passport trust are deliberately
not included. The PR is open, not merged.
