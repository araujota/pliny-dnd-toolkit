# Continuity during play

Only a trusted solo DM or host runs these queries. Never give a player shell access or send raw context, snapshots, receipts, cast briefs or host history. Bind the audience to the verified recipient yourself. Use public for spectators, party for the whole party, actor:ID for a character or player:SEAT for a bound seat. Keep secrets out of shared channels, including status cards.

## Before dialogue and consequential choices

Use read with `{"method":"search_tools","args":["who knows"]}` to discover methods and describe_tool for signatures. Read `scene_brief(["guard"])` before voicing the guard. Use only that speaker's knowledge. Silence means no evidence. Check `view_as` for the listener and `open_threads` for loose ends. Never infer shared knowledge from proximity, a similar name or a search hit.

Record durable revelations, promises, evidence, cover stories and corrections with the action that establishes them. These are individual operations inside a turn.

```json
[
  {"method":"record_claim","args":["c1","objective","The visitor is the prince."],"kwargs":{"source":"private audience","sensitivity":"secret"}},
  {"method":"record_claim","args":["c2","cover","The visitor sells oil."],"kwargs":{"source":"gate introduction"}},
  {"method":"record_knowledge","args":["guard","c1","must_not_learn"],"kwargs":{"acquired_via":"witnessed","cover_claim_id":"c2"}}
]
```

Use opaque IDs. Record who actually learned each claim and how. Positive knowledge grants access. Use a new claim with supersedes to correct the record. Revisit witnesses individually when they learn the correction. Compare claim_provenance and what_did_actor_know at the relevant revision. A source label alone cannot establish truth.

## Waiting and resolution

Read pending_decisions before acting. In solo or Muse, open_decision for unresolved reactions, roll gates, votes or choices. Supply the eligible actors or seats and a safe prompt. Preserve exact words with respond_decision, original base_revision and one eligible identity. Use the fresh campaign revision on every turn. Seal after all replies. Put resolve_decision before mechanics in the same atomic turn. If circumstances changed, resolve with clarification alone and ask afresh. Telegram hosts use the hosted window commands which manage relay records automatically.

Show public_dice text with the result. Use roll_history for replay. For a fictional secret add a dice object beside kwargs with visibility host_until_reveal, hidden_reason and optionally hide_dc. Use reveal_roll with reason when appropriate. Never rename or repeat a check to regenerate prose. Supply attempt_id and new_attempt_reason only for genuinely new circumstances. A ruled reroll requires reroll_of and a reason. Compensate prior effects explicitly.

## Publication and renewal

Check the committed receipt and intended audience against every sentence. On consequential posts use draft_narration with the committed turn key, then deliver_narration with the returned digest and channel only after confirmed publication. On uncertainty reconcile delivery_history and the destination before retrying. Telegram handles this automatically. Use review_narration for disputes or explicit acceptance when needed. Deliver corrections as new drafts with correction_of. Keep routine solo play lightweight.

Before compaction or host transfer and again on resume, verify campaign ID and revision. Request context_packet for each audience separately, for example `{"method":"context_packet","args":["party","resume",6000],"kwargs":{"since_revision":12}}`. Budget in characters. On mandatory overflow increase the budget before continuing. Check changes_since, pending_decisions, recent deliveries, open threads and the next cast. Pin enduring guidance with claim section glossary, table_dial, dm_style, scene or thread. Transfer the last verified revision and unresolved IDs privately to the trusted host. Never publish a host packet.
