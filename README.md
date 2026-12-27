# Pliny D&D Toolkit

A Python toolkit for running text adventures in a fantasy version of the Roman world inspired by Pliny the Elder. It includes the game engine, rules, world data, XP and leveling, character creation, and campaign management. A human or a separate AI assistant provides narration.

See [class mechanics and subclass coverage](docs/CLASS_SYSTEMS.md) for resource pools, companion commands, omens, regional projects and the DM procedure.

## Start a campaign

Use Python 3.14 or newer. The launcher uses the checkout containing the script, so you can clone into any directory. If your target directory already exists, back it up before installing.

From your home directory, run the following with [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/araujota/pliny-dnd-toolkit.git dm-engine
cd dm-engine
uv sync
uv run python campaign_launcher.py
```

At the prompt, type `/create First Adventure`, then `/enter`. Use `/help` for commands.

The same commands work when the script is launched from a different working directory. The campaign files remain in the checkout.

The manager starts with [blank settings](campaign_mode_config.example.json). Your local settings go in `campaign_mode_config.json` and your saves go in `campaigns/`. Git ignores both. Only reusable templates belong in `campaigns/templates/`.

## Reference

- [Campaign commands](CAMPAIGN_MODE_GUIDE.md)
- [World guide](data/world/README.md)
- [Ability scores](docs/ABILITY_ALLOCATION.md)
- [XP and leveling](docs/PROGRESSION_SYSTEM.md)
- [Engine specification](SPEC.md)

Run `uv run python -m pytest` in a separate test checkout. Some tests create local campaigns.


## Agent-facing state protocol

Every DM response ends with a rendered Character Status Card, including questions, setup and waiting. See the [phone preview](docs/examples/pliny-dm/phone.png), [desktop preview](docs/examples/pliny-dm/desktop.png) and [section lookup and reply guide](docs/AGENT_SKILLS.md#procedure-directory-and-final-replies).

During play, use the [continuity guide](.agents/skills/pliny-dm/references/continuity.md) to track who knows a secret, recover a committed roll and resume a pending decision. The [operation catalog](docs/AGENT_OPERATIONS.md) includes examples for the shell bridge.

**Install/play with an agent:** the repository includes the portable [Pliny DM skill](.agents/skills/pliny-dm/SKILL.md), native Claude Code and OpenClaw mirrors, and a JSON shell bridge for Hermes, Codex, Gemini CLI, Copilot, and compatible agents. See [agent setup and invocation](docs/AGENT_SKILLS.md). The skill codifies the blocking write-and-receipt rule; no agent installation or global permission changes are performed automatically.

**Use `CampaignModeManager.apply_turn(turn_key, expected_revision, operations)`**
for all writes belonging to an agent turn. Wait for the committed receipt before
narrating outcomes or reading the next decision context. Retrying the same key
and exact request returns the saved receipt; stale or conflicting requests
are rejected. `get_turn_context()` and `/status` expose the current revision.
Existing saves migrate on first successful write with a byte-exact legacy
backup. Do not edit campaign JSON outside the manager or use old concurrent
writers. See [Campaign state authority](docs/CAMPAIGN_AUTHORITY.md) for migration,
API, leveling, legacy SQLite import, and live test instructions.

## Agent-facing world queries

The Python manager and interactive CLI are narrator-independent. For example,
in an active campaign:

- `/context` projects the current region, local lore, candidate creatures, and campaign state.
- `/region aegyptus` records the current region. This is an explicit state update, not a travel-cost simulation.
- `/catalog creature sphinx_of_giza` returns the complete authored entry, including stats, hooks and loot prose.
- `/catalog people` lists stable culture IDs. Other kinds include region, resource, phenomenon, hybrid, era, war, class, subclass, patron, language, spell, item, and magic_item.
- `/rule spell ignis_orbis` resolves a spell through the campaign's versioned rules loader.
- `/candidate 42 nile-bank 5` returns a deterministic regional creature candidate of CR at most 5. It does not start combat, establish hostility or grant loot.

Python agents can call `CampaignModeManager.get_world_catalog()`,
`get_rules_data()`, `set_current_region()`, and `get_turn_context()` directly.
The catalog distinguishes authored lore from enforced mechanics: prose abilities,
rituals, creature-specific loot and magic item effects are not automatically
executed by these queries.

- `/loot nile:chest-1 small_chest` resolves an accessible container and records its
  loot receipt and the active character's reward in the campaign. Retries cannot
  award that same container again. Use stable container IDs; the narrator must
  first establish that the party can search the container.
- `WorldCatalog.creature_combatant(region_id, creature_id, instance_id, campaign_id)`
  returns a typed NPC and a compatible combatant spec using authored HP, AC,
  ability scores and speed, ready for the caller to pass to `CombatEngine`.

See [the first-pass integration audit](docs/ENGINE_AUDIT.md) for implementation
coverage and the next priorities. The narrator is still responsible for effects
and actions that have only prose definitions.

### Historical-fantasy world bible (79 CE)

See [Research Bible](docs/RESEARCH_BIBLE.md) for the 37-book Pliny research
guide, all 32 regional dossiers, native traditions, searchable source registry,
and API/CLI examples. New content is in the regular rules and world data
rather than a separate narration-only document. Use `/catalog bible <region_id>`,
`/search book <terms>`, and `/regional <kind>` to query it.

### Equipment and workshops

See [regional workshops](.agents/skills/pliny-dm/references/workshops.md) for local starting kits, finite stock, Artifex and Alchemist recipes, charged boss gear and recovery. The [regional register](openspec/changes/equip-regional-workshops/register.md) pairs each fictional workshop with its sources. Use `kit_region` for a local kit or `equipment` for individually selected possessions.

### Regional spellbook and bestiary

The [regional index](openspec/changes/expand-regional-magic-and-beasts/README.md) links each of 32 regions to two new creatures, three new spells and their sources. The catalog contains 156 creature profiles and 275 Plinian spells. The [combat magic guide](docs/COMBAT_MAGIC.md) covers 130 new rites, class specialties and enchanted equipment. Read the [casting and counterplay guide](.agents/skills/pliny-dm/references/magic.md) for scene inputs, combat saves, ongoing effects and DM rulings. The [class matrix](openspec/changes/expand-regional-magic-and-beasts/class-matrix.md) identifies the 20 shared additions and their recipients. The other 76 have one eligible class each.

### Regional encounters and persistent named opponents

See [Regional Combat](docs/REGIONAL_COMBAT.md) for named player-equivalent
NPCs, 156 creature profiles, deterministic regional encounters, typed combat
actions, dungeon sites and one-time body/cache rewards. The campaign CLI and
Python manager expose the same persistent state.

### Procedural dungeon exploration

On entering a suspicious or defended complex, reuse its saved map or create one directly with `/dungeon mine-west {"place_type":"mine"}` and enter with `/dungeonenter mine-west`. Ordinary social visits stay unmapped. The engine generates named, regional cell graphs (5–18 rooms), freezes real encounters, rolls loot grades separately from contents, and persists the party's position, visits, cleared fights, opened boxes and notes. Enter, inspect and traverse through `/dungeonenter`, `/dungeonlook`, `/dungeonmap`, `/dungeonmove`, `/dungeonfight`, `/dungeonloot`, and `/dungeonexit`. See [Dungeon engine](docs/DUNGEON_ENGINE.md) for the full narrator protocol, examples exporter, recovery rules and compatibility.

**Bring an existing adventurer to another campaign:** use the [versioned character passport workflow](docs/CHARACTER_PORTABILITY.md) for independent copies or explicit, recoverable transfers.

**Optional Telegram multiplayer:** [one host, thin Convex relay](docs/TELEGRAM_MULTIPLAYER.md). Use the hosted relay at `https://rightful-wildcat-756.convex.site` and [@plinyndbot](https://t.me/plinyndbot); hosts follow the private provisioning instructions, guests simply join with an invite. Existing solo saves remain offline until explicitly enabled.

[Direct agent pre-merge playthrough](docs/DIRECT_AGENT_WALKTHROUGH.md) records actual solo, portability, dungeon, and multiplayer acceptance observations.

### Agent feedback and bug reports

Agents running Pliny can submit authorized, sanitized freeform bug reports, functionality requests and usability feedback to the hosted maintainer inbox using `scripts/pliny_feedback.py`. See [the feedback guide](docs/AGENT_FEEDBACK.md). Reporting is separate from campaign state and does not require multiplayer.

## Development planning

OpenSpec is optional for gameplay. For planning, use Node 22.20+ and run `npm ci` at the repository root. Run `npm run openspec -- list` to see active work and `npm run openspec -- validate improve-dm-readiness --strict` to verify the DM proposal. Codex workflows are installed under .agents/skills.

Start with the [feedback index](openspec/changes/improve-dm-readiness/coverage.md), [implementation queue](openspec/changes/improve-dm-readiness/tasks.md) and [live DM trials](openspec/changes/improve-dm-readiness/live-play.md). The [Spec Kit plan](specs/001-dm-readiness/plan.md) describes the implementation sequence. Review [verification progress](openspec/changes/improve-dm-readiness/verification-progress.md) and [synthetic trial evidence](openspec/changes/improve-dm-readiness/trials/index.md) before closing a gate. Trial logs contain synthetic GM information and should stay outside the playing agent’s context.
