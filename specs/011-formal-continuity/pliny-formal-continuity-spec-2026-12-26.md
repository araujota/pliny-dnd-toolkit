# Pliny formal continuity: MythKernel-style improvements, text-first

Date: 2026-12-26  
Status: proposal, not implemented

## Design stance

Pliny should stay primarily text-based. Presentation work is secondary unless it directly improves legibility of choices, status, or dice.

Dice rolls are part of the experience, not an implementation detail to hide. The engine should own randomness and resolution, but the player should normally see the roll, modifiers, target/DC when appropriate, and outcome. Hidden rolls should be exceptional, justified by fiction, and auditable later.

Formal continuity should strengthen Pliny without turning every turn into an audit ceremony. The goal is to prevent the failures that actually damage long campaigns:

- NPCs knowing things they should not know;
- aliases, disguises, and cover stories leaking;
- regenerated narration changing facts or dice;
- compaction losing promises, secrets, pending decisions, or who knows what;
- stale player intent being applied after the world changed;
- corrections silently rewriting history;
- private information reaching the wrong audience;
- the DM narrating an outcome that was never committed.

Pliny already has the right base: revisioned campaign state, idempotent turn keys, expected-revision checks, committed receipts, party facts, character passports, and commit-before-narration. MythKernel-style work should add provenance, epistemics, delivery semantics, and perspective-filtered context around that base. It should not replace Pliny with full event sourcing unless a later need proves snapshots plus receipts insufficient.

## Core objects

### 1. Claim

A claim is something asserted about the world.

Fields:

- `claim_id`
- `kind`: objective, belief, rumor, cover, promise, observation, inference, correction
- `subject`, `predicate`, `object` or bounded free-text statement
- `truth_status`: true, false, unknown, disputed, superseded
- `source`: actor, document, observation, roll, inference, host ruling
- `source_refs`: prior claim IDs, event IDs, receipt IDs, inscription IDs
- `created_revision`
- `supersedes` / `superseded_by`
- `audience`: host, party, specific characters, specific players, public
- `sensitivity`: public, party, private, secret
- `reveal_conditions`
- `reveal_consequences`

Objective truth and character belief must be separate. Correcting objective truth must not silently rewrite what a character believed at the time.

### 2. Knowledge edge

A knowledge edge records an actor's relationship to a claim.

Fields:

- `actor_id`
- `claim_id`
- `state`: knows, suspects, believes_false, unaware, must_not_learn
- `confidence`
- `acquired_via`: witnessed, told_by, read, inferred, roll, memory, host_grant
- `acquired_revision`
- `cover_claim_id` when the actor perceives a cover story instead of the truth
- `source_actor_id` when applicable

This is the typed version of a secrets registry: truth, cover, known-by, suspected-by, must-not-learn, how learned, and what reveal would change.

### 3. Continuity event

A continuity event is an append-only record attached to a committed revision.

Fields:

- `event_id`
- `revision`
- `turn_key`
- `kind`: state_change, claim_created, knowledge_changed, dice_locked, decision_opened, decision_resolved, narration_delivered, correction, ruling
- `actor_ids`
- `audience`
- `summary`
- `source_refs`
- `before_digest` / `after_digest` where useful
- `previous_event_hash` / `event_hash` if hash chaining is adopted

The campaign snapshot remains the practical current-state authority. Events explain how it got there and support changes-since, as-of, and provenance queries.

### 4. Dice lock

Every consequential roll gets a stable identity before its outcome is revealed.

Fields:

- `roll_id`
- `check_key`
- `actor_id`
- `purpose`
- `dice_expression`
- `modifiers` with sources
- `target` or `dc`, plus visibility policy
- `advantage_state`
- `result` and individual die faces
- `visibility`: public, owner, party, host_until_reveal
- `created_revision`
- `consumed_by_event_id`
- `reroll_of` / `replaced_by` only through explicit correction

Rules:

- Renaming the same check must not produce a reroll.
- Regenerating narration must reuse the same roll.
- A correction creates a new explicit event; it does not erase the original roll.
- Public rolls show faces, modifiers, total, and target/DC unless revealing the target would itself leak secret information.
- Hidden rolls are sealed at creation and revealable later with provenance.
- Player-initiated roll gates are allowed: the player says or taps “roll,” but the engine generates and locks the result.

### 5. Candidate narration and delivery record

Separate four things that are often conflated:

1. committed mechanics;
2. drafted narration;
3. delivered narration;
4. player acceptance, correction, or dispute.

Fields:

- `candidate_id`
- `base_revision`
- `committed_revision`
- `receipt_id`
- `narration_digest`
- `audience`
- `delivered_at`
- `delivery_channel`
- `accepted_by`
- `correction_of`

Routine solo turns should not require explicit acceptance. Delivery records matter most for multiplayer publication, corrections, regeneration, and disputes about what players were actually told.

### 6. Pending decision

A pending decision is durable state, not conversational memory.

Fields:

- `decision_id`
- `kind`: exploration, combat, reaction, roll_gate, vote, level_up, creation, clarification, consent
- `eligible_actor_ids` / `eligible_seat_ids`
- `prompt`
- `input_mode`: do, say, ask, secret, pass, roll
- `created_revision`
- `deadline_policy`
- `blocks`: what cannot proceed while open
- `responses`: exact player words, with seat/actor attribution
- `sealed_at`
- `resolved_revision`
- `resolution_receipt_id`

Exact intent remains the payload. Options, selectors, and available-action lists are advisory drafting aids only.

### 7. Context packet

A context packet is generated for a specific audience and purpose.

Inputs:

- current scene and cast;
- pending decisions;
- open threads and promises;
- claims visible to the audience;
- knowledge edges for present actors;
- secrets that must not leak, represented as constraints rather than unnecessary detail;
- recent scene tail verbatim;
- changes since a specified revision;
- pinned facts, glossary, table dials, DM style notes;
- explicit token/character budget and overflow report.

Audience filtering happens before retrieval. If mandatory context does not fit, the system reports overflow instead of silently truncating.

## Required queries

- `view_as(actor_or_player, revision=None)`
- `scene_brief(cast_ids)` — who knows, suspects, must not learn, and what cover each present actor perceives
- `changes_since(revision, audience)`
- `what_did_actor_know(actor_id, revision)`
- `claim_provenance(claim_id)`
- `open_threads(audience)`
- `pending_decisions(audience)`
- `context_packet(audience, purpose, budget)`
- `roll_history(actor_id, query)`
- `delivery_history(audience, revision_range)`

## Turn flow

1. Receive exact player intent.
2. Check pending decision, seat/actor eligibility, and base revision.
3. Build audience-scoped context packet.
4. Interpret intent as host.
5. Preview consequential mechanics when confirmation is required.
6. Lock dice identities before revealing outcomes.
7. Commit operations through `apply_turn` with expected revision and idempotency key.
8. Record continuity events, claim/knowledge changes, and dice consumption in the same transaction.
9. Narrate only committed outcomes, showing public dice breakdowns.
10. Record delivery digest and audience.
11. Corrections create new events and, where needed, compensating state changes. They do not rewrite delivered history.

## Migration path

### Phase 1: knowledge and scene briefs

- Add claims and knowledge edges.
- Migrate party facts into claims with party audience.
- Add secret/cover registration.
- Generate scene briefs from cast knowledge.
- Add tests for alias leakage, NPC omniscience, and private-claim filtering.

This is the highest-value phase because it prevents visible fiction failures.

### Phase 2: dice locks and delivery records

- Give every consequential roll a stable ID and provenance.
- Show public roll breakdowns in text.
- Seal hidden rolls for later reveal.
- Record narration digest, audience, and committed revision.
- Add regeneration tests proving dice and facts cannot change silently.

### Phase 3: pending decisions and catch-up

- Generalize Telegram decision windows into engine pending decisions.
- Use the same primitive for Muse relay, reactions, roll gates, votes, level-up choices, and clarifications.
- Add changes-since and context-packet generation.
- Add context-renewal procedure before compaction or host transfer.

### Phase 4: historical and perspective views

- Add as-of objective and belief views.
- Add claim provenance and correction chains.
- Add hash-chained continuity events if audit needs justify it.
- Add evaluation harness for leakage, stale intent, double application, and narration/state drift.

## What not to adopt wholesale

- Full event sourcing as a replacement for Pliny snapshots/receipts, unless later evidence demands it.
- Explicit acceptance overhead on every routine solo turn.
- Hiding dice behind the engine; transparency is part of play.
- Treating typed validation as proof that narration is faithful or evidence supports a claim.
- A dashboard-first design. Text views, scene briefs, roll breakdowns, and catch-up packets come first.
- Pixel-art coverage for every catalog entry before continuity and multiplayer integrity are solid.

## Acceptance tests

- A secret known by one PC does not appear in another PC's view, party view, spectator view, or NPC brief.
- An NPC who knows only a cover story receives the cover, not the truth.
- Objective correction does not rewrite prior belief history.
- Regenerated narration reuses locked dice and committed facts.
- Renaming a check cannot reroll it.
- Hidden roll can be revealed later with the same result and provenance.
- Stale intent based on an old revision is refused or clarified, not silently applied.
- Context packet filters by audience before retrieval and reports mandatory overflow.
- Changes-since returns only events visible to the requesting audience.
- Pending reaction/roll/level-up decision survives compaction and host restart.
- Correction creates a visible compensating event rather than erasing delivered history.
