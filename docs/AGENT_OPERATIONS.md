# Agent operations

Generated with `uv run python scripts/document_operations.py --write`. During play use the checkout's installed interpreter. Commands accept JSON on stdin. Use `context` directly for an exact solo ID and verify the returned campaign_id. Use `list` for discovery, `create` only on request, and `options` for player choices. Use `status` for revision, `context` for narration, `read` for queries and `turn` for a decision.

```sh
.venv/bin/python scripts/pliny_agent.py read --campaign "$CAMPAIGN_ID" <<'JSON'
{"method":"search_tools","args":["attack"]}
JSON
```

Use `turn_guide` for compound intent and scoped reminders. Review check_first. Use `search_tools` for five compact matches and pass next_offset as offset to continue. Fetch a signature with `describe_tool`. Reserve `operations` for detailed catalog access. Guidance is host-only and advisory.

The selected campaign is required for reads and turns. Send a method with optional args and kwargs. Read results are in result. A turn wraps one or more operations with a fresh expected_revision and a stable turn_key. Replace sample keys and IDs. Examples with revision zero assume an untouched fixture. Each example is independent. Reuse all domain keys and the original request on ambiguous retry. In multiplayer only the host connector may process sealed writes. Never show GM data to players.

Use [continuity procedures](../.agents/skills/pliny-dm/references/continuity.md) for private knowledge, decisions and delivery. On rolling operations an optional sibling of kwargs is `"dice":{"visibility":"host_until_reveal","hidden_reason":"unseen sentry","hide_dc":true}`. Only share audience-filtered projections. Treat receipts and scene briefs as host material.

Use compact with since_revision for changed methods and current actors. Use private receipt recovery after uncertain delivery. For previously heard testimony prefer campaign_recall. validate_operations takes operations and keyword expected_revision. It checks call shape and selected prerequisites only. State-dependent results are unresolved until commit. Unknown mechanics require clarification or narrative treatment without changing mechanical state. On error inspect the returned reason. Recover uncertain results by original key before any new decision.

## read · actor

`actor(actor_id: str)`

Only for a PC or generated mechanical actor ID. Narrative IDs from recall may have no sheet. Use the attributed fact for testimony.

```json
{"method": "actor", "args": ["PC_ID"]}
```

## read · advancement

`advancement(character_id: str)`

Read remaining XP, next level, subclass options, ability points, spells and feature changes.

## read · assess_danger

`assess_danger(encounter_key: str, *, options: dict | None = None, boss: bool = False)`

Before roaming combat, preview the same key and options including player_ids. For named boss set boss=true. In a dungeon use dungeon_room approaches.

## read · campaign_recall

`campaign_recall(query='', *, limit=4, cursor=None)`

Search party facts by keywords or name. Empty query lists recent facts. On paginated keyword reads, fact_terms lists matching words across all party facts including correction history. It excludes identity hints. For older results repeat the same query with cursor=next_cursor and limit up to 10. Identity hints never grant knowledge.

Search terms include testimony, memory, clue, promise, remember, forgotten.

## read · changes_since

`changes_since(revision, audience)`

Selected campaign and valid referenced IDs.

Search terms include catch up, resume, delta, revision.

```json
{"method": "changes_since", "args": [0, "party"]}
```

## read · character_departure

`character_departure(departure_key: str)`

Selected campaign and valid referenced IDs.

## read · character_export

`character_export(character_id: str)`

Selected campaign and valid referenced IDs.

## read · character_import_preview

`character_import_preview(passport: dict, *, allow_custom_culture=False)`

Selected campaign and valid referenced IDs.

## read · character_review

`character_review(character_id: str)`

Review legacy score discrepancies and spell conflicts before correction.

## read · character_sheet

`character_sheet(character_id: str)`

Selected campaign and valid referenced IDs.

## read · characters

`characters()`

Selected campaign and valid referenced IDs.

## read · check_history

`check_history(character_id: str, query: str, *, cursor=None)`

Prior checks by acting PC and keywords. Read personal dice and XP separately from group outcome. Equal relevance sorts newest first by original commit. Missing committed_revision means undated. Follow next_cursor with cursor.

Search terms include roll, previous, prior, check, investigation, result, chase.

```json
{"method": "check_history", "args": ["PC_ID", "red jar"]}
```

## read · claim_provenance

`claim_provenance(claim_id)`

Host only. Includes hidden truth and sources.

Search terms include source, correction, supersedes, truth.

## read · class_options

`class_options(character_id, *, view='all', technique=None)`

Use view decisions or ready for a short list, technique for one rule, or all for the full PC catalog.

Search terms include class, subclass, training, style, mastery, discipline, ki, rage, inspiration, companion, portent, technique.

## read · combat_context

`combat_context(*, encounter_key=None, include_forms=False)`

Private coherent encounter context. Candidate targets are not a guarantee; use revision and actual positions.

Search terms include combat turn context, combat plan context, reachable targets.

## read · compact

`compact(*, actor_id=None, encounter_key=None, since_revision=None, turn_key=None)`

Current actors, slots, current round action and bonus usage, and receipt summaries. Omit since_revision for a full refresh.

## read · context_packet

`context_packet(audience, purpose, budget, *, cast_ids=None, since_revision=None, query='')`

Use an explicit audience and character budget. Increase the budget if mandatory context overflows.

Search terms include continuity, compaction, handoff, renew, catch up, budget.

```json
{"method": "context_packet", "args": ["party", "resume", 4000]}
```

## read · creature_profile

`creature_profile(creature_id: 'str') -> 'dict[str, Any]'`

Selected campaign and valid referenced IDs.

```json
{"method": "creature_profile", "args": ["cerastes"]}
```

## read · delivery_history

`delivery_history(audience, revision_range=None)`

Selected campaign and valid referenced IDs.

Search terms include publication, told, narration, dispute.

```json
{"method": "delivery_history", "args": ["party"]}
```

## read · describe_tool

`describe_tool(name)`

Selected campaign and valid referenced IDs.

```json
{"method": "describe_tool", "args": ["resolve_combat_action"]}
```

## read · dungeon_map

`dungeon_map(dungeon_key: str)`

GM only. Do not reveal undiscovered rooms.

## read · dungeon_room

`dungeon_room()`

Active dungeon. Verify current room and access before acting.

## read · dungeon_types

`dungeon_types()`

Selected campaign and valid referenced IDs.

## read · encounter

`encounter(encounter_key: str)`

Selected campaign and valid referenced IDs.

```json
{"method": "encounter", "args": ["ENCOUNTER_KEY"]}
```

## read · fauna_evidence

`fauna_evidence(region_id, *, year=79)`

Selected campaign and valid referenced IDs.

```json
{"method": "fauna_evidence", "args": ["achaea"]}
```

## read · ids

`ids(kind: 'str') -> 'list[str]'`

Selected campaign and valid referenced IDs.

## read · inspect_custody

`inspect_custody(holder: str | None = None, *, claim_for: str | None = None)`

Use claim_for with an exact NPC name or ID for prior claims or a local defeat key. Omit holder for current-scene stash IDs and lock status. Supply one holder for accessible inventory. Locked contents stay hidden.

Search terms include claim, already claimed, possessions, defeat, remains.

## read · item_rule

`item_rule(name: 'str') -> 'ItemDef | None'`

Selected campaign and valid referenced IDs.

## read · local_inquiry

`local_inquiry(location_id, *, entity_id=None, office_id=None, incident_id=None, note_keys=None, relationship_type=None, witnesses_only=False, source_only=False)`

GM only. For directed local NPC links use entity_id and exact relationship_type alone. A link grants no testimony. For a local incident, pass location_id positionally and the witness entity_id by keyword. Use campaign_recall for earlier party testimony. For eyewitness IDs alone pass incident_id and witnesses_only=true without entity_id. For attribution use entity_id, incident_id and source_only=true. Check testimony and report_sources independently. Omitting source_only with both IDs opens account text. For jurisdiction compare the office location.

Search terms include witness, testimony, jurisdiction, relationship, links.

```json
{"method": "local_inquiry", "args": ["alexandria_serapeum"], "kwargs": {"entity_id": "witness"}}
```

## read · lookup

`lookup(kind: 'str', entry_id: 'str') -> 'dict[str, Any]'`

Selected campaign and valid referenced IDs.

## read · open_threads

`open_threads(audience)`

Selected campaign and valid referenced IDs.

Search terms include promise, hook, unresolved.

## read · operations

`operations(query='', *, mode=None)`

Search by method or intent. Empty query returns the full catalog.

## read · payment_history

`payment_history(payer_id: str | None, payee_id: str | None, *, purpose=None, amount_cp=None, after_key=None, cursor=None)`

Before paying, check prior fares and PC balances by payer and payee ID. Use null for an external endpoint. Pass next_cursor as cursor with identical filters until exhausted. Restart on stale pages.

Search terms include fare, passage, paid, purse, balance, coins, bribe.

```json
{"method": "payment_history", "args": ["PAYER_ID", "PAYEE_ID"]}
```

## read · pending_decisions

`pending_decisions(audience)`

Selected campaign and valid referenced IDs.

Search terms include reaction, roll gate, vote, pending, level up.

```json
{"method": "pending_decisions", "args": ["host"]}
```

## read · player_options

`player_options(category, *, region_id=None, class_id=None, subclass_id=None, level=1, option_id=None, ancestry_id=None, combat_only=False)`

Selected campaign and valid referenced IDs.

## read · preview_character

`preview_character(build: dict)`

Pass one build object with ability_scores.method and ability_scores.base_scores. See options allocation for examples. No campaign write.

## read · read_inscription

`read_inscription(inscription_id, character_id, location_id)`

Use the exact PC or local NPC registry ID. Check language, script, location and reader clearance before revealing a translation.

## read · receipt

`receipt(turn_key: str)`

Private recovery only. Use original turn key after uncertain delivery. For public testimony use campaign_recall instead.

```json
{"method": "receipt", "args": ["TURN_KEY"]}
```

## read · regional_content

`regional_content(region_id: 'str', kind: 'str', *, min_cr=0, max_cr=None, movement=None, item_query: 'str | None' = None, magic_names: 'list[str] | None' = None, creature_ids: 'list[str] | None' = None, evidence_year: 'int | None' = None) -> 'list[dict[str, Any]]'`

Use item_query for ordinary stock. For magic_item pass magic_names as a list of exact names or IDs. For encounter figures including priests and oracles use creature. Pass creature_ids as a list of exact names or IDs. For item, patron, people, spell, creature, location (alias place) or magic_item add evidence_year=79 to include linked passages. Empty matches do not establish absence.

Search terms include places, destination, sanctuary, merchant, stock, provenance, people, culture, community, enchanted, magic_item.

```json
{"method": "regional_content", "args": ["aegyptus", "creature"]}
```

## read · regional_evidence

`regional_evidence(region_id, *, year=79, claim_id=None, include_comparisons=False, comparison_item_ids: 'list[str] | None' = None)`

Read one region and year. Use claim_id for one passage. Only editorial review should set include_comparisons to true for later or undated sources.

Search terms include source, historical, archaeology, passage.

```json
{"method": "regional_evidence", "args": ["aegyptus"]}
```

## read · regional_magic

`regional_magic(caster_id)`

Read a player caster’s legal regional spells, costs, target kinds and active effects.

Search terms include spellbook, concentration, spell slots.

## read · regional_workshop

`regional_workshop(character_id=None, *, region_id=None)`

Local stock, provenance and relic IDs. Give character_id to check qualified recipes and current project.

Search terms include equipment, shop, trade, stock, relic, craft, alchemy.

## read · roll_history

`roll_history(actor_id=None, query='', *, audience='host', revision=None)`

Defaults to host. Use audience public for narration and pass a roll ID as query to recover a result.

Search terms include dice, roll, regenerate, check, DC.

```json
{"method": "roll_history", "args": ["PC_ID", ""]}
```

## read · scene_brief

`scene_brief(cast_ids, revision=None)`

Host only. Use only each actor's perceived account and respect constraints.

Search terms include witness, cover story, secret, alias, who knows, cast.

```json
{"method": "scene_brief", "args": [["scribe", "guide"]]}
```

## read · search

`search(kind: 'str', query: 'str', *, limit: 'int' = 20) -> 'list[dict[str, Any]]'`

Selected campaign and valid referenced IDs.

## read · search_tools

`search_tools(query, *, mode=None, limit=5, offset=0)`

Selected campaign and valid referenced IDs.

```json
{"method": "search_tools", "args": ["attack"]}
```

## read · snapshot

`snapshot()`

GM only. Contains private state. Never write it back.

## read · spell_rule

`spell_rule(name: 'str') -> 'SpellDef | None'`

Selected campaign and valid referenced IDs.

## read · status_card

`status_card(character_id, *, audience, format='html')`

Explicit PC and verified audience. Owner is private. Party includes name, HP, temporary HP and AC only with permission. Choose html or text.

Search terms include muse, card, footer, status, hud.

## read · suggest_creature

`suggest_creature(region_id: 'str', *, seed: 'int', encounter_key: 'str', min_cr: 'float' = 0, max_cr: 'float | None' = None) -> 'dict[str, Any]'`

Selected campaign and valid referenced IDs.

## read · travel_status

`travel_status()`

Read routes, access restrictions, elapsed time, active journey, chases and deadlines.

Search terms include journey, route, duration, travel encounter.

## read · turn_guide

`turn_guide(query, *, audience='party', cast_ids=None, surface='chat', procedure_budget=None, section=None)`

Selected campaign and valid referenced IDs.

```json
{"method": "turn_guide", "args": ["Who knows the prince is disguised?"]}
```

## read · validate_operations

`validate_operations(operations, *, expected_revision)`

Check shape and deterministic prerequisites only. No dice or predicted outcomes.

## read · view_as

`view_as(actor_or_player, revision=None)`

Selected campaign and valid referenced IDs.

Search terms include perspective, audience, belief, as of, spectator.

```json
{"method": "view_as", "args": ["actor:PC_ID"]}
```

## read · visible_npc

`visible_npc(actor_id: str)`

Public appearance only. Never share full actor, encounter, build or motive.

```json
{"method": "visible_npc", "args": ["NPC_ID"]}
```

## read · what_did_actor_know

`what_did_actor_know(actor_id, revision=None)`

Selected campaign and valid referenced IDs.

Search terms include belief history, knowledge, suspect.

## read · wild_shape_forms

`wild_shape_forms(character_id: str, *, include_excluded=False, min_cr=0, max_cr=None, movement=None)`

List known regional forms. Use include_excluded for rejection reasons, level, CR and movement.

## turn · add_faction_reputation

`add_faction_reputation(faction_name: str, reputation: int, notes: str = '')`

Selected campaign and valid referenced IDs.

## turn · add_npc_relationship

`add_npc_relationship(npc_name: str, relationship_type: str, notes: str = '')`

Selected campaign and valid referenced IDs.

## turn · add_plot_hook

`add_plot_hook(hook: Dict[str, Any])`

Selected campaign and valid referenced IDs.

## turn · add_session

`add_session(session_summary: str, location: str = None, **kwargs) -> Dict[str, Any]`

Selected campaign and valid referenced IDs.

## turn · adjudicate_effect

`adjudicate_effect(event_key: str, target_id: str, effect: str, *, source: str, reason: str, encounter_key=None, amount=None, damage_type=None, slot_level=None, condition=None, rounds=None, source_actor_id=None)`

Use only for an established hazard, recovery, ritual or unmodelled ability. Supply the active encounter and a stable event key.

## turn · advance_combat_turn

`advance_combat_turn(encounter_key: str, turn_key: str, *, actor_id: str, round_no: int)`

Active encounter. Match current actor and round.

## turn · apply_level_up

`apply_level_up(level_key: str, *, character_id=None, ability_increases=None, subclass_id=None, learn_spells=None)`

Quiet checkpoint, earned threshold and explicit advancement choices.

## turn · attune_item

`attune_item(character_id: str, item_id: str, action: str, *, rest_key=None, caster_id=None)`

Quiet outside checkpoint. Use a fresh short rest to attune. Cursed bonds require removal.

## turn · award_xp

`award_xp(award_key: str, amount: int, reason: str, *, character_id=None, source='narrative', outcome_key=None)`

Eligible narrative, check or milestone reward. Never duplicate victory XP.

## turn · buy_item

`buy_item(item_id: str, price_cp: int | None = None, *, character_id=None, seller_id=None, allow_change=False)`

Quiet scene outside a dungeon. Check stock, funds or rest eligibility.

## turn · cast_regional_spell

`cast_regional_spell(event_key, caster_id, spell_id, scene, *, encounter_key=None)`

Check regional_magic. Supply a stable key, public scene with id, kind, distance_ft and visible, plus any signature inputs and active encounter.

Search terms include cast, spell, ritual, regional magic.

## turn · claim_container_loot

`claim_container_loot(container_id: str, container_type: str) -> dict`

Accessible outside container with stable claim ID.

## turn · claim_dungeon_loot

`claim_dungeon_loot(dungeon_key: str, container_id: str, *, accessible: bool, recipient_id: str | None = None)`

Accessible container and eligible recipient in the current dungeon.

## turn · claim_enemy_loot

`claim_enemy_loot(encounter_key: str, enemy_id: str, *, accessible_remains: bool, recipient_id: str | None = None)`

Defeated opponent, accessible remains and eligible recipient in the encounter.

## turn · claim_named_possessions

`claim_named_possessions(enemy_id: str, recipient_id: str, *, accessible: bool, defeat_key: str)`

Outside combat and dungeons. Cite the actual local named actor defeat event and accessible possessions.

## turn · complete_plot_hook

`complete_plot_hook(hook_id: str)`

Selected campaign and valid referenced IDs.

## turn · confirm_character

`confirm_character(build: dict, approved_preview: dict)`

Use the approved preview and identical build at its observed revision.

## turn · convert_coins

`convert_coins(from_coin: str, amount: int, to_coin: str, *, character_id=None)`

Money changer outside combat and dungeons. Exact integral conversion only.

## turn · correct_ancestry

`correct_ancestry(character_id: str, *, confirmed: bool, reason: str, undo=False)`

Quiet outside checkpoint. Requires allocation evidence, explicit consent and reason.

## turn · correct_spells

`correct_spells(character_id: str, selections: list, *, reason: str, confirmed: bool)`

Quiet scene. Confirm a complete legal replacement list and reason. Never refunds slots.

## turn · craft_item

`craft_item(event_key, character_id, recipe, *, target_id=None, skill='arcana')`

Quiet workshop. Check regional_workshop first. Stable key, crafter, recipe and optional target_id. Spend time and materials once.

Search terms include forge, brew, alchemy, recharge, artifex, workshop.

## turn · create_character

`create_character(character_name: str, character_class: str, character_race: str, **kwargs) -> Dict[str, Any]`

Confirm culture, class, choices and ability_scores allocation with the player.

## turn · create_regional_dungeon

`create_regional_dungeon(dungeon_key: str, location_id: str | None = None, *, tier: int | None = None, rooms: int | None = None, place_type=None, type_id=None, size=None, player_ids=None, difficulty=None, danger_tier=None)`

Selected campaign and valid referenced IDs.

## turn · custody

`custody(event_key: str, action: str, holder: str, *, reason: str, target_id=None, item_id=None, quantity=1, name=None, accessible=False, encounter_key=None)`

Establish access before confiscation, deposit, recovery or issue_quest_item. Stashes are local to a room.

## turn · deliver_narration

`deliver_narration(candidate_id, delivery_channel, narration_digest)`

After actual delivery supply the saved candidate digest and channel.

Search terms include publish, delivery, digest.

## turn · depart_character

`depart_character(departure_key: str, character_id: str, destination_campaign_id: str, *, expected_export_digest: str)`

Quiet checkpoint. Preview destination and explicitly confirm retirement first.

## turn · draft_narration

`draft_narration(candidate_id, receipt_id, narration, *, audience='party', correction_of=None)`

Use a previous committed receipt ID. Check audience and exact text before delivery.

Search terms include regenerate, candidate, committed.

## turn · encounter_tactic

`encounter_tactic(encounter_key: str, event_key: str, actor_id: str, action: str, *, reason: str, adjacent_to=None, accessible=False, target_id=None, destination=None, positions=None, difficult=None, cover=None, surprised=None, amount=None, damage_type=None, rounds=None, slot_level=None, opportunity_policy=None)`

Deploy positions, difficult terrain, cover and surprise before acting. Disarm a boss hand relic with disarm_relic in melee. Use counter_marvel with target_id and accessible=true after establishing its printed counter. Then move, dash, dodge, disengage, help, grapple, escape, shove, join, retreat, morale, surrender, concentrate, recurring_hazard or treat_venom. Opportunity policy is internal; use fast plans and resolve_pending_reaction for explicit player choice.

Search terms include disarm_relic, counter_marvel, counterplay, tactic, morale, surrender.

## turn · enter_dungeon

`enter_dungeon(dungeon_key: str)`

Selected campaign and valid referenced IDs.

## turn · equip_item

`equip_item(item_id: str, *, character_id=None, equipped=True)`

Quiet scene. Verify PC ownership and bounds. No combat overrides.

## turn · establish_office

`establish_office(office_id, location_id, officer_id, title, faction_id, *, parent_id=None)`

Bind a recorded temple or civil officer to a local faction and location. Parent must share jurisdiction.

Search terms include temple, jurisdiction.

## turn · finish_mechanical_encounter

`finish_mechanical_encounter(encounter_key: str)`

End friendly sparring or mutual disengagement without victory XP or surrender. Dungeon use retreats the party.

## turn · generate_dungeon

`generate_dungeon(dungeon_key: str, *, place_type=None, type_id=None, size=None, player_ids=None, location_id=None, difficulty=None, danger_tier=None)`

Reuse existing keys. For new hostile interiors pass all player_ids and place_type from dungeon_types, then enter_dungeon. Omit type_id when using place_type.

## turn · generate_named_npc

`generate_named_npc(npc_key: str, *, level: int, race_id=None, class_id=None, subclass_id=None, name=None, role=None, culture_id=None, faction_id=None, patron_id=None, spells=None, clothing=None, armor_cap=None, equipment=None, weapon_ids=None, unarmed=False, treasure_policy='regional', motive=None)`

Reuse the narrative key. Supply role, attire, legal equipment, spell and treasure constraints before narration. GM-only result.

## turn · import_character

`import_character(passport: dict, *, make_active=True, allow_custom_culture=False)`

Quiet checkpoint. Review passport and destination preview first.

## turn · learn_language

`learn_language(language_id: str, *, character_id=None, tier='conversational', weeks_studied=1)`

Selected campaign and valid referenced IDs.

## turn · leave_dungeon

`leave_dungeon()`

Active dungeon. Verify current room and access before acting.

## turn · move_dungeon

`move_dungeon(move_key: str, destination: str)`

Active dungeon. Verify current room and access before acting.

## turn · note_dungeon

`note_dungeon(note_key: str, note: str)`

Active dungeon. Verify current room and access before acting.

## turn · open_decision

`open_decision(decision_id, kind, prompt, *, eligible_actor_ids=None, eligible_seat_ids=None, input_mode='do', deadline_policy='wait', blocks=None)`

Supply eligible_actor_ids or eligible_seat_ids. Default blocks all mechanics until resolved.

Search terms include prompt, consent, reaction, clarification, vote, roll gate.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "open_decision", "args": ["gate", "reaction", "Raise the shield?"], "kwargs": {"eligible_actor_ids": ["actor-1"]}}]}
```

## turn · pay_coins

`pay_coins(payment_key: str, payer_id: str | None, payee_id: str | None, amount_cp: int, *, reason: str, purpose: str, allow_change=False, grant_coins=None)`

Quiet outdoors. Use transfer, bribe or passage between tracked purses. For an external cost use expense with null payee. For a grant use null payer and grant_coins. Supply a stable key, exact amount and reason.

## turn · record_claim

`record_claim(claim_id, kind, statement, *, source, truth_status='unknown', audience='host', sensitivity=None, source_refs=None, supersedes=None, reveal_conditions=None, reveal_consequences=None, pin=False, section=None)`

Specify source, audience and sensitivity. Use supersedes for a correction. Use record_knowledge for actual witnesses.

Search terms include secret, alias, disguise, promise, fact, cover, correction.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "record_claim", "args": ["alias", "cover", "The visitor sells oil."], "kwargs": {"source": "host ruling"}}]}
```

## turn · record_incident

`record_incident(incident_id, location_id, kind, witnesses, *, account)`

Record a theft, assault or broken_seal with actual witnesses. No automatic report.

Search terms include witness, crime.

## turn · record_inscription

`record_inscription(inscription_id, location_id, language_id, script_id, *, clue, translation, minimum='basic', readers=None)`

GM only. Register a visible clue, private translation and optional permitted reader IDs.

## turn · record_knowledge

`record_knowledge(actor_id, claim_id, state, *, acquired_via, confidence=1, cover_claim_id=None, source_actor_id=None)`

Use one claim and actor per update. Supply acquired_via and optional cover_claim_id. A positive edge grants the actor access.

Search terms include witness, heard, told, must not learn, suspect, belief.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "record_knowledge", "args": ["guard", "alias", "believes_false"], "kwargs": {"acquired_via": "witnessed"}}]}
```

## turn · record_local_reader

`record_local_reader(npc_id, location_id, language_id, script_id, *, speech, literacy, evidence)`

Require a registered local NPC and independent training evidence. A title alone is insufficient.

## turn · record_location

`record_location(location_id: str, data: dict)`

Narrative temple or place. Supply stable ID and data.name. Does not move the party.

Search terms include temple, site.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "record_location", "args": ["temple", {"name": "Serapeum"}]}]}
```

## turn · record_narrative_beat

`record_narrative_beat(beat: dict)`

Use beat_id and description. For durable party knowledge add party_fact with kind, source, terms and optional supersedes. A beat never replaces a mechanical consequence or incident report.

Search terms include testimony, memory, clue, promise, remember.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "record_narrative_beat", "args": [{"beat_id": "clerk-visit", "description": "The visitor asked for news."}]}]}
```

## turn · record_npc

`record_npc(npc_id: str, data: dict)`

Narrative witness or person. Supply stable ID and data.name. Does not create a combat actor.

Search terms include witness, person.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "record_npc", "args": ["witness", {"name": "Petosiris", "location_id": "alexandria_serapeum"}]}]}
```

## turn · recover_relic

`recover_relic(instance_id, *, character_id=None)`

Repurchase a sold relic by exact instance_id from local resale stock.

Search terms include resale, repurchase, buyback.

## turn · report_incident

`report_incident(incident_id, witness_id, office_id)`

Check local_inquiry with entity_id and office_id alone for direct testimony. Report once at the correct office. Do not open or narrate an unrequested account.

Search terms include witness, complaint.

## turn · resolve_check

`resolve_check(check_key: str, actor_ids: list, ability: str, *, reason: str, dc=None, skill=None, save=False, advantage=False, disadvantage=False, opponent_ids=None, opposing_ability=None, opposing_skill=None, impact=None, consequences=None, chase_key=None, context=None, capture_on_loss=False, attempt_id=None, new_attempt_reason=None, reroll_of=None)`

Outside combat. Use persisted skills for investigation, persuasion, disguise (deception), stealth, navigation (survival), saves, group checks or opposed chases.

## turn · resolve_combat_action

`resolve_combat_action(encounter_key: str, action_key: str, actor_id: str, target_id: str, action_id: str, *, distance_ft: int, nonlethal: bool = False, additional_targets: dict | None = None, defense: str | None = None)`

Current actor, legal action, target, distance and resources. For a volley pass additional_targets mapping up to two other enemy IDs to distances. For a declared reaction pass defense on the incoming hit attempt.

Search terms include attack, strike, shoot, spell, cantrip, reaction, combat magic, relic, volley.

## turn · resolve_combat_turn

`resolve_combat_turn(encounter_key: str, plan_key: str, actor_id: str, round_no: int, operations: list, *, end_turn: bool = True, npc_turns: list | None = None, defense_policy: dict | None = None, skip_interrupts: bool = False)`

Submit as sole operation. Explicit current actor, round and bounded normal primitive operations, optional following NPCs. End only if live; stop at player choice or unresolved interrupt. Defense policy may authorize only declaring PC.

Search terms include combat plan, complete combat turn, npc sequence.

## turn · resolve_decision

`resolve_decision(decision_id, *, clarification=None)`

Resolve a sealed decision before its mechanics in one turn. For stale choices supply clarification alone, then ask again.

Search terms include clarify, stale intent, unblock, resolve choice.

## turn · resolve_hazard

`resolve_hazard(encounter_key: str, event_key: str, target_ids: list, ability: str, *, dc: int, damage_type: str, reason: str, amount: int = 0, damage_dice: str | None = None, half_on_save: bool = False, condition: str | None = None, rounds: int = 1)`

Established, reachable group hazard in active encounter; independent saves, conditional typed damage/condition, stable key. No fabricated dice.

Search terms include group hazard, environmental saving throws, area hazard.

## turn · resolve_pending_reaction

`resolve_pending_reaction(pending_key: str, defender_id: str, choice: str)`

Submit as sole operation, using exact pending key/defender and listed defense ID, take_opportunity, or decline. Hosted requires defender seal.

Search terms include pending combat reaction, defender response.

## turn · resolve_scene

`resolve_scene(outcome_key: str, category: str, reason: str, *, character_id=None)`

Quiet scene. Use the original outcome ID and an authored discovery or milestone category.

## turn · resolve_travel_encounter

`resolve_travel_encounter(encounter_id, kind, outcome)`

After a pending DM-chosen travel scene, record its ID, kind and public outcome. Leave combat or dungeon first. Resume travel with a fresh key.

Search terms include journey, random encounter, travel encounter, roadside.

## turn · respond_decision

`respond_decision(decision_id, base_revision, words, *, actor_id=None, seat_id=None, input_mode=None)`

Use the original decision base_revision and verbatim intent.

Search terms include exact words, intent, seat.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "respond_decision", "args": ["gate", 1, "I raise it."], "kwargs": {"actor_id": "actor-1"}}]}
```

## turn · rest_dungeon

`rest_dungeon(dungeon_key: str, rest_key: str, *, kind='short', hit_dice=None)`

Active dungeon. Verify current room and access before acting.

## turn · rest_party

`rest_party(rest_key: str, *, player_ids=None, kind='long', hit_dice=None)`

Quiet scene outside a dungeon. Specify kind by keyword. Short takes one hour, long takes eight. Omitting kind defaults to long. Omit player_ids for the active PC only or list unique IDs for everyone resting. Verify each skip reason.

## turn · reveal_roll

`reveal_roll(roll_id, *, audience='public', reason)`

Selected campaign and valid referenced IDs.

Search terms include dice, sealed, hidden, reveal.

## turn · revert_shape

`revert_shape(event_key: str, character_id: str, *, encounter_key=None)`

Return to the underlying character. Costs a bonus action on the actor’s turn.

## turn · review_narration

`review_narration(candidate_id, reviewer, action, *, note=None)`

Selected campaign and valid referenced IDs.

Search terms include dispute, correction, acceptance.

## turn · schedule_deadline

`schedule_deadline(clock_id, thresholds, *, reason)`

Supply increasing after_hours and flag thresholds for a threat or deadline.

## turn · seal_decision

`seal_decision(decision_id)`

Collect exactly one response from each eligible participant before sealing.

Search terms include seal replies, all responses, lock intent.

## turn · sell_asset

`sell_asset(kind: str, asset_id: str, quantity: int = 1, *, character_id=None)`

Sell owned gems or trade_goods at half their stored valuation outside combat and dungeons.

## turn · sell_item

`sell_item(item_id: str, value_cp: int, *, character_id=None, haggle=True)`

Quiet scene outside a dungeon. Check stock, funds or rest eligibility.

## turn · set_active_character

`set_active_character(character_id: str)`

Selected campaign and valid referenced IDs.

## turn · set_current_region

`set_current_region(region_id: str) -> str`

Selected campaign and valid referenced IDs.

## turn · set_extension

`set_extension(namespace: str, key: str, value)`

Notes only. Cannot change HP, wealth or other mechanical fields.

## turn · set_game_time

`set_game_time(day_of_week: str | None = None, hour: int | None = None, season: str | None = None) -> Dict[str, Any]`

Selected campaign and valid referenced IDs.

## turn · set_relationship

`set_relationship(entity_id: str, relationship_type: str, target_id: str)`

Selected campaign and valid referenced IDs.

```json
{"turn_key": "demo-1", "expected_revision": 0, "operations": [{"method": "set_relationship", "args": ["witness", "knows", "scribe"]}]}
```

## turn · set_world_flag

`set_world_flag(flag_name: str, active: bool = True) -> Dict[str, bool]`

Selected campaign and valid referenced IDs.

## turn · start_dungeon_encounter

`start_dungeon_encounter(dungeon_key: str, room: int, *, player_ids: 'list[str] | None' = None, count: 'int | None' = None)`

Current dungeon room with an unresolved encounter.

## turn · start_named_boss_encounter

`start_named_boss_encounter(encounter_key: str, *, level: 'int | None' = None, player_ids: 'list[str] | None' = None, race_id: 'str | None' = None, class_id: 'str | None' = None, subclass_id: 'str | None' = None, name: 'str | None' = None, bodyguards: 'int' = 0, location_id: 'str | None' = None, danger_tier: 'int | None' = None)`

Outside dungeon. Supply eligible party and boss build.

## turn · start_regional_encounter

`start_regional_encounter(encounter_key: str, *, player_ids: 'list[str] | None' = None, count: 'int | None' = None, difficulty: 'str' = 'standard', creature_specs: 'list[dict] | None' = None, named_ids: 'list[str] | None' = None, location_id: 'str | None' = None, allow_nonhostile: 'bool' = False, action_profiles: 'bool' = False, lair_miles: 'dict | None' = None, danger_tier: 'int | None' = None)`

Outside dungeon. Use current regional roster and actual party IDs.

## turn · study_script

`study_script(character_id, language_id, script_id, tier, *, reason)`

Quiet study. Advance one script tier with a reason. Speaking does not grant literacy.

## turn · survival

`survival(event_key: str, target_id: str, action: str, *, reason: str, helper_id=None, encounter_key=None, amount=None, captor_id=None)`

Record death_save, injury, stabilize, heal, capture or rescue. Supply reason and active encounter. Aid requires a reachable helper.

## turn · transfer_item

`transfer_item(source_id: str, target_id: str, item_id: str, quantity: int = 1)`

Quiet scene. Verify PC ownership and bounds. No combat overrides.

## turn · travel

`travel(event_key, route_id, origin, destination, hours, *, accessible, reason, mode=None, total_hours=None)`

Spend whole hours with established passage. For unlisted trips use route_id custom, mode and total_hours. Over 72 hours stop at the pending encounter.

## turn · update_character_hp

`update_character_hp(character_id: str, new_hp: int, *, reason: str)`

Quiet scene. Verify PC ownership and bounds. No combat overrides.

## turn · use_class_feature

`use_class_feature(event_key, character_id, technique, *, target_id=None, encounter_key=None, distance_ft=0, choice=None)`

Read class_options first. For train, pass choice with one decision and selection. For combat supply encounter_key and distance_ft.

Search terms include class, subclass, ki, rage, inspiration, companion, portent, technique.

## turn · use_draught

`use_draught(event_key, character_id, item_id)`

Use one owned healing draught outside combat. Event key, living character ID, item ID.

Search terms include drink, potion, elixir, healing.

## turn · use_profile_option

`use_profile_option(encounter_key: str, event_key: str, actor_id: str, kind: str, index: int)`

Spend a legendary, lair or untyped recharge option by zero-based index. Use applied once. Adjudicate text only when requires_dm_adjudication.

## turn · use_regional_effect

`use_regional_effect(event_key, cast_id, action, scene)`

Resolve a trigger or end a saved cast by cast_id. Use a fresh stable event key for each trigger.

Search terms include sustain, dispel, spell, regional magic.

## turn · wild_shape

`wild_shape(event_key: str, character_id: str, creature_id: str, *, encounter_key=None, aspect=None)`

Spend a charge on a legal form. Supply active encounter_key. Moon level 10 can choose an aspect from wild_shape_forms.
