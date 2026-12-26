## Context
Read docs/CAMPAIGN_AUTHORITY.md for the live JSON transaction contract. SPEC.md also describes lower-level engine components. The current agent CLI exposes list, create, status, context, read and turn. A missing top-level command alone is insufficient evidence of a gap.

## Goals / Non-Goals
Reduce reading and wrong calls while preserving authority, role isolation, historical nuance and player choice. No new campaign writer, content quota or alternate multiplayer service.

## Decisions
1. Keep front matter and a complete safety preface in the canonical file. Use one-level references following [Agent Skills](https://agentskills.io/specification). Mirror the reference tree using an explicit manifest with scripts/sync_agent_skills.py. Check relative links from all three roots in isolation. Shared procedures get one source. A missing file blocks only the dependent action.
2. Inventory each current paragraph against a destination and scenario before splitting. Reconcile pending PR #4 separately. Preserve working examples as fixture-tested JSON. Include prerequisites, allowed role, minimum reads, example result fields, abort conditions and next decision in each module.
3. Start with a review ledger keyed by content ID and claim, separate from compact runtime context. Reuse existing catalog IDs and dated filters. Keep detailed citations on demand. Use docs/RESEARCH_BIBLE.md as a discovery aid. Verify passages against the [edition and volume index](https://www.gutenberg.org/ebooks/57493) and relevant local evidence.
4. Run the same concealed prompts against baseline and candidate with separate clean contexts. A harness can seed and inspect disposable saves, but only the agent operates gameplay. Scripted method calls isolate regression causes and cannot establish usability.

## Risks / Trade-offs
Extra file calls can erase token savings. Measure total latency and reads, not just entry size. Shortening can hide rare safeguards. Require a negative case per privileged action. Expanded pools can alter seeded outcomes. Pin data revisions and compare old receipts separately from new draws.

## Migration and rollback
Capture baseline first. Ship preface, references, mirrors and checks together. Review each content batch independently. Revert the affected docs or data revision if gates fail, retaining save readers and IDs referenced by existing saves. Never reroll committed rewards.

## Open questions
Timing thresholds are proposed targets to calibrate against recorded baseline before candidate trials.

## Common contract for all sheets
Extend campaign_mode_manager.py apply_turn and the read allowlist in scripts/pliny_agent.py. Keep mechanics in pure resolvers. Validate role, target membership, location, action budget, expected revision and domain keys before committing via CampaignRepository. Never grant arbitrary field paths, extension overrides or caller-selected roll results. Recompute PC projection from roster and NPC projection from registry. Include source, reason, event ID, affected IDs, prior/new values and resulting revision in receipts. Reconcile encounter, dungeon, rewards and clock transitions in the same batch.

An exact retry returns the stored outcome even after restart. Changed payload under a used key fails. A stale new decision requires rereading and reconsideration. A rejected operation rolls back the entire batch including RNG, item, XP and clock effects. Test each write with concurrent requests, dropped response, changed payload, stale revision and a failing trailing operation. Under multiplayer, only the existing host processes sealed steps. Read-only previews never consume randomness or alter digest, revision or receipts.

Use additive versioned defaults and preflight on copies of legacy saves. Refuse incompatible downgrade and retain original backup. Compare raw, projected and compact views after restart. Roll back by restoring a verified compatible offline copy under single ownership. No direct JSON surgery, new SQLite writer or coincident live hosts.

## Implementation seams
Use actor_factory, campaign_progression and progression for builds, forms and choices. Use encounter_director and dungeon for initiative, lifecycle and guarded outcomes. Use rules and rng for rolls, economy and loot_integration for transfers, world_catalog and context_assembler for retrieval, character_portability and multiplayer_host for authority checks. The checks in live-play.md apply across capabilities. Each capability can ship separately after its prerequisites and focused gates pass.

## Proposed adaptations for playtest, subject to balance review

- For the first Moon fixture use level 2, known ordinary beast up to CR 1, no swim before 4 or flight before 8, two uses per completed eligible short or long rest, bonus action to enter or voluntarily revert, duration floor(druid level / 2) hours. Merge worn equipment and suspend its bonuses. Retain mental scores, replace physical scores, block new casting and test existing concentration. Expiry at the exact boundary precedes the next action. Compare against the project's chosen rules edition before finalizing. Review Feral Master separately.
- For opposed checks, ties preserve the prior situation. Group success requires at least half passing, rounded up. Start a pursuit at zero with one step per won contest, escape at +3 and interception at −3. A tie spends time without movement. Interception opens a decision, never automatic capture. Test simultaneous deadline and terminal progress with deadline processed first.
- For regional additions use one evidence record per claim. Example locator [Pliny VIII §§78–79](https://www.attalus.org/pliny/hn8a.html) concerns the basilisk of Cyrenaica. Its reported powers and locality do not establish a historical animal or justify transplanting it to every African province. For a temple office seek dated local inscriptions or papyri and a collection number. For sacred beasts separate local cult evidence from outsider descriptions. Record translation differences, acceptable date range and dissent. Require an independent source review and a separate in-play retrieval check.
