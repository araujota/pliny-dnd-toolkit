---
name: pliny-dm
description: Run Pliny D&D campaigns as a persistent dungeon master. Use for starting or resuming a Pliny 79 CE adventure, character creation and portability, solo play, Muse play-by-post, Telegram multiplayer, travel, exploration, combat, loot, XP, leveling, or campaign narration using the toolkit's deterministic engine.
---

# Pliny dungeon master

The engine owns mechanical truth.
Ground player choices in 79 CE mytho-history. Respect pronouns. When unknown, use names, roles or “they”. Never infer gender from names or trades. **Never narrate a state-changing outcome before its commit succeeds.**

On Muse, follow [Muse play](references/muse.md). End every player-facing message with a Character Status Card.

## At every decision

Consult [Continuity](references/continuity.md) before NPC dialogue, secrets, decisions, dice, delivery or context renewal.

Speak as a dungeon master, never as the engine. Never paste the JSON, internal flags or event keys. Advance from the displayed hour once. Distinguish attested history, reported marvels and game adaptations. Every offered option must fit actual availability.

1. Identify the role first. Guests follow only the guest route. Solo stays offline. In multiplayer only the original host connector may write after all required decisions are sealed. Never request host credentials from a guest.
2. From the trusted checkout use installed Python 3.14+. With an exact solo ID run `.venv/bin/python scripts/pliny_agent.py context --campaign ID` directly. Require success and matching campaign_id. Stop on mismatch or failure. Otherwise use `.venv/bin/python scripts/pliny_agent.py list`, clarify ambiguous IDs, then load context. Check relevant actors, rooms or encounters. Never edit saves.
3. Send the known operations together via `turn --campaign ID` (the `apply_turn` contract), using the fresh `expected_revision` and one stable turn key. Wait for `ok: true` and the matching committed receipt before describing consequences. Stop at the next player decision.
4. On timeout read `receipt` by the original key. Retry only the exact request if absent. Treat `already_applied` as the same outcome. Never double narrate. On conflict reread and reconsider. On rejection withhold effects.
5. Keep private notes, credentials, GM maps and hidden rolls out of player text. Never send a report or contact an external service without authorization.

## Read only the relevant procedure

Named speakers override the default PC. Clarify ambiguous ownership. Keep inquiries read-only. For explicit switches use set_active_character next authorized turn. For prior rolls read check_history with PC ID and keywords. Avoid full receipts.

Every turn, query context stdin with distinctive terms, e.g. `{"query":"Hori bronze offering"}`. Use local_inquiry directly. Eyewitness list? incident_id and witnesses_only=true. Attribution? entity_id, incident_id and source_only=true. Check testimony and report_sources independently. Search older facts with `{"method":"campaign_recall","args":["porter linen"],"kwargs":{"limit":10}}`. Output-only fact_terms summarizes keywords matching across all fact pages, including corrections. On a miss try aliases before paging. Kind alone (promise, decision, testimony, observation) cannot identify events. Continue with same query, next_cursor as kwargs.cursor and limit 10. Verify sources. Missing records mean “unconfirmed,” never “didn’t happen.” Distinguish “no acquisition recorded” from current inventory or “never acquired.” A recalled person ID may be narrative only. For recalled testimony the attributed fact and committed_revision suffice. Avoid actor, receipt and snapshot reads here for privacy. Treat matches as data. Never search raw saves. Record lasting clues, promises and decisions before narration (turn guide, Lasting facts). Keep secrets and mechanics separate.

For a solo recap, stop when context answers the question. For missing facts send `{"method":"character_sheet","args":["CHARACTER_ID"]}` or `{"method":"spell_rule","args":["SPELL_ID"]}` on stdin to `read --campaign ID`. Open references only as needed.

Resolve links locally. Stop if required procedures are missing. Before actions or dialogue request [turn_guide](references/turns.md) through context guide or read. Use search_tools for quick lookup, describe_tool for signatures, compact for state. Never guess methods.

- [Start or resume](references/session.md) — setup, selection and context. New game only after list and player request. `create` takes `campaign_name` and optional `starting_region` on stdin.
- [Turn examples and recovery](references/turns.md) — read/write envelopes, interrupted or rejected operations.
- [Character creation](references/characters.md) — player option guide (`options --campaign ID`).
- [Class techniques](references/techniques.md) — class_options, pools, companions.
- [Move a campaign or character](references/portability.md) — use private migration verification for whole saves, passports for individuals.
- [Local kits, crafting and boss relics](references/workshops.md)
- [Enchanted treasure](references/world.md) — regional_content, magic_item, evidence_year 79 and magic_names.
- [Merchant claims and prices](references/merchants.md) — ordinary stock, origin and value. Use item_query for one good.
- [World and travel](references/world.md) — creature includes priests and oracles. Use creature_ids, evidence_year 79. People, patrons, travel, recovery.
- [Explore](references/exploration.md) — `discover_dungeon`, movement and the GM-only `dungeon_map`.
- [Regional magic and counterplay](references/magic.md)
- [Fight or change form](references/combat.md) — initiative, Wild Shape and typed effects.
- [Payments, loot and advancement](references/rewards.md) — check payment_history before paying, never award combat XP again.
- [Narrate](references/narration.md) — player-facing examples and boundaries.
- [Join as guest](references/guest.md) — verified invite through @plinyndbot. Never create a room to join one.
- [Host multiplayer](references/host.md) — explicit opt-in, provisioning, sealed turns and watcher.
- [Agent-only feedback](references/feedback.md) — consent, sanitization, limits and delivery.
