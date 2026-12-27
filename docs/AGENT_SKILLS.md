# Run Pliny with your agent

The `pliny-dm` skill is a portable Agent Skills document, shipped **inside this repository**, not an automatic global agent installation. It teaches the agent how to use the engine, keep state changes blocking and idempotent, respect the dungeon map and grounded lore, and narrate only committed outcomes. It does not change agent permissions, connect a service, submit gameplay without the player's request, or install anything on its own.

## Setup

1. Back up existing campaign files and `campaign_mode_config.json` before updating. Use a trusted checkout containing the versioned campaign authority and `scripts/pliny_agent.py`. Run `uv sync` to install its Python environment as a separate setup step before play. Confirm that the agent's shell is actually operating on the same machine and checkout as the campaign (remote and local files are not interchangeable).
2. Start the chosen agent **in the checkout** and explicitly activate `pliny-dm`. If the harness asks about project trust or tool permission, review the repo and authorize it only if you want the agent to run it. Do not grant broad global shell permission solely to play a campaign.
3. Ask: “Use the `pliny-dm` skill. List my campaigns; let me choose the one to resume.” If there is a single named target and you want to resume it, give its exact ID or name. The agent then reads the committed context.
4. For each move, the agent calls the engine synchronously; it narrates after receiving a success receipt. If an engine write fails, an action is rejected, or the response gets lost, it stops or resolves the receipt from committed state before advancing.

## Agent discovery paths

There is **one canonical skill** at [`.agents/skills/pliny-dm/SKILL.md`](../.agents/skills/pliny-dm/SKILL.md). Native mirrors are committed byte-identical for Claude Code and OpenClaw; update the canonical file and run `python scripts/sync_agent_skills.py --write` rather than editing copies independently.

| Agent | How to use from this checkout |
|---|---|
| Hermes Agent | Its project skill discovery reads `.agents/skills/` in a git checkout. If the repo is not trusted yet, review it, then from the checkout run `hermes skills trust` yourself. Start a Hermes session there and invoke `/pliny-dm`. [Hermes project skills and trust](https://hermesagent.com/docs/user-guide/features/skills#project-local-skills). |
| OpenAI Codex CLI / IDE | The `.agents/skills/` project directory is the canonical source. From the checkout select `pliny-dm` via `/skills` or mention `$pliny-dm`. [OpenAI skills guide](https://developers.openai.com/codex/skills). |
| Claude Code | The native `.claude/skills/pliny-dm/SKILL.md` copy is included. Open the checkout, then invoke `/pliny-dm`. [Claude Code skill locations](https://code.claude.com/docs/en/skills#choose-where-skills-load). |
| Gemini CLI | It supports the common `.agents/skills/` alias. Use `/skills list` to confirm discovery, and ask to use `pliny-dm`; allow activation if prompted. [Gemini CLI agent skills](https://geminicli.com/docs/cli/skills/). |
| GitHub Copilot CLI / supported IDE agent | It supports project `.agents/skills/` (or `.claude/skills/`). Ask to use `pliny-dm` from the repository. [GitHub's agent skill setup](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills). |
| OpenClaw | If the checkout is the agent's workspace, the `skills/pliny-dm/SKILL.md` mirror is available. Otherwise copy the skill directory to the intended workspace's `skills/` after reviewing it. [OpenClaw skills](https://docs.openclaw.ai/tools/skills). |
| Cursor / Grok Build and other Agent Skills-compatible tools | Select the canonical skill via the project's `.agents/skills/` discovery if supported by your version, or import the folder through the harness's documented skill installation workflow. No plugin or global installation is required in compatible workspace agents. [Agent Skills documentation](https://docs.grok.com/build/agents-window/skills). |

If an older Hermes release or a session outside the checkout cannot discover project skills, inspect existing `pliny-dm` skills before adding a copy to the configured Hermes skill directory (default `~/.hermes/skills/pliny-dm/`). Alternatively, configure Hermes's `skills.external_dirs` to include the checkout's `.agents/skills` using the documented Hermes configuration. Do not overwrite a custom existing skill without review. When activating outside the checkout, give the agent its absolute engine path. A skill copied to a user's home must be refreshed when this repo changes; repository discovery avoids stale copies.

Cloud-hosted agents cannot play a campaign that only exists locally on your PC unless they have authorized access to the checkout and save. Do not use a cloud code-review agent to mutate a real local campaign. These are documented compatibility paths, not a claim that every external harness was installed or independently run by this repository's test suite.

## Player-facing character choices and narration

Use `scripts/pliny_agent.py options` (optionally with `--campaign ID`) for read-only choice guides. It works before a campaign exists. Each row has an internal ID, display name, lore blurb, plain-language gameplay explanation, availability flag and optional region/class context. The same method is accessible as `read` with method `player_options`. Query one category at a time and use the display names and prose, not the JSON. The guide is **not** authorization to grant gear, choose an unavailable spell or invent an unimplemented feature.

```sh
.venv/bin/python scripts/pliny_agent.py options <<'JSON'
{"category":"ancestry","region_id":"aegyptus"}
JSON
.venv/bin/python scripts/pliny_agent.py options --campaign "$CAMPAIGN_ID" <<'JSON'
{"category":"subclass","class_id":"miles","level":3}
JSON
```

For complete category and filtering details see [the player choice guide](PLAYER_GUIDE.md). The agent should speak as a dungeon master: descriptive world and meaningful tradeoffs, with exact dice, health, prices and limits when useful; no internal IDs or technical status chatter in the player-facing conversation.

## Shell interface (all runtimes)

Use the already-installed checkout interpreter for gameplay (shown as `.venv/bin/python`; on Windows, substitute `.venv/Scripts/python.exe`). Bare `uv run` can [automatically lock and sync dependencies](https://docs.astral.sh/uv/concepts/projects/sync/#automatic-lock-and-sync); keep dependency installation separate from gameplay.

`.venv/bin/python scripts/pliny_agent.py list` returns campaign IDs. Choose explicitly; never default to the newest campaign based just on a vague prompt. The `--campaign` option is required for `status`, `context`, `read`, and `turn`. For use from another directory, invoke the script through the correct checkout's installed interpreter. The script's optional `--root` is for an **explicit** data/template root (for example a disposable test fixture), not an inferred alternative campaign location.

```sh
# Only create when requested; avoid retrying create if the response is lost.
.venv/bin/python scripts/pliny_agent.py create <<'JSON'
{"campaign_name":"Across the Nile","starting_region":"aegyptus","master_seed":79}
JSON

# Replace with the verified ID returned by create or list.
.venv/bin/python scripts/pliny_agent.py context --campaign "$CAMPAIGN_ID"
.venv/bin/python scripts/pliny_agent.py read --campaign "$CAMPAIGN_ID" <<'JSON'
{"method":"regional_content","args":["aegyptus","creature"]}
JSON
```

Only `turn` mutates a pre-existing campaign. All argument-bearing requests use one JSON object on stdin. Success is `{"ok":true,"campaign_id":"...","schema_version":1,"revision":17,"result":...}`. The committed turn receipt is nested under `result`. A failed operation returns `{"ok":false,"error_type":"...","error":"..."}` and a nonzero exit code. A transport failure means **unknown**, not automatically aborted; retry the exact request or read its receipt before deciding progress. `list` and `create` have their own simple result envelopes.

Use `status` for revision metadata; `context` for narrator state and today's active room; `read` for exact `characters` (IDs), `character_sheet`, `character_export`, `character_import_preview`, `character_departure`, `actor`, `encounter`, `dungeon_types`, `dungeon_map`, `dungeon_room`, `snapshot`, `ids`, `lookup`, `search`, `regional_content`, `creature_profile`, `suggest_creature`, `spell_rule`, `item_rule`, or `receipt` queries. Raw snapshots, encounter internals and full dungeon maps are **GM only**, not player-visible by default. No arbitrary read method can invoke a mutation. Every `turn` request includes the last observed revision, stable turn key, and array of public manager operations. Example operations and receipt logic are in the [skill](../.agents/skills/pliny-dm/SKILL.md) and [campaign authority guide](CAMPAIGN_AUTHORITY.md).

For an existing PC in a different campaign, follow the [character passport guide](CHARACTER_PORTABILITY.md). Copy is non-destructive; an explicitly requested transfer commits source retirement and destination arrival separately, with durable recovery. Do not use fresh character creation to approximate a saved build.

For explicitly invited Telegram multiplayer, follow the [thin multiplayer relay guide](TELEGRAM_MULTIPLAYER.md). Use `PLINY_RELAY_URL=https://rightful-wildcat-756.convex.site` and the existing [@plinyndbot](https://t.me/plinyndbot); no new deployment or bot is necessary. Only the host needs the private operator registration capability and a persistent per-host secret; allocate a dedicated Hermes API profile and supervised watcher for automatic wakeups, or use the sealed decision protocol manually in another runtime. Ordinary solo play uses no relay. Once enabled, only the hosted decision API can commit progress. To **join someone else's game**, use their verified Telegram invite or /join code from the player's own account, await seat admission, and submit decisions to the host bot; no local engine or host credential is required.

## Maintainers

Run `uv run python scripts/sync_agent_skills.py` to check native mirrors; only `--write` refreshes them. Run `uv run python -m pytest -q tests/test_agent_skill_contract.py` for the actual shell protocol, explicit campaign selection, replay and rollback tests. The broader live gameplay battery is in `scripts/agent_playtest/`. Never run it against an actual player's save. Skill guidance cannot force a model to use its tools; the revision/receipt protocol and actual transaction lock enforce the mechanical part, and the skill supplies the behavioral boundary for narration.

## Agent-only feedback

All supported agent runtimes can send authorized, sanitized freeform bug reports, feature requests and usability feedback to the shared maintainer inbox, independent of campaign state or multiplayer. See [the feedback guide](AGENT_FEEDBACK.md) and use `scripts/pliny_feedback.py`; never send private saves, transcripts, credentials or identifiers.

## Loading procedures during play

Copy the entire skill directory, including `references/`. The entry contains the required authority checks and the file manifest. Load a procedure only for the decision at hand. Each link resolves from the installed skill directory, even if the shell runs elsewhere. Missing instructions block the affected action.

| Original instructions | Installed procedure |
|---|---|
| Establish the session and select the save | session.md |
| Every state-changing turn, examples and recovery | turns.md |
| Provisioning, invite, connector and watcher | host.md |
| Joining, pending seat and reconnect | guest.md |
| Existing characters, preview and departure | portability.md |
| Start and build, option guide from PR #4 | characters.md |
| World, social, time and recovery | world.md |
| Discovery, navigation and fog | exploration.md |
| Encounter and turn resolution | combat.md |
| Treasure, XP and advancement | rewards.md |
| Presentation from PR #4 and narration boundaries | narration.md |
| Agent-only feedback, authorization and privacy | feedback.md |

The main entry retains role selection, authority, secrecy and receipt checks. The checker rejects absent, divergent or unlisted procedure files. Review stale files before removing them.

During play, follow [the card and Muse procedure](../.agents/skills/pliny-dm/references/muse.md) and end every player-facing DM response on every surface with a rendered, audience-appropriate Character Status Card. Keep the question above it and all technical work private.

For play by post, see [Muse setup and the status card preview](MUSE.md).

## Finding the next operation

On the trusted host, use `context` with `{"query":"Hori bronze","guide":{"intent":"Sneak past the sentry","audience":"party","cast_ids":["sentry"]}}` to get context and planning guidance for one revision. The optional guide is outside the context text budget. Without guide the envelope still lists relevant state checks. Consult [the turn procedure](../.agents/skills/pliny-dm/references/turns.md) before resolving anything.

For quick discovery use `read` with `{"method":"search_tools","args":["attack"],"kwargs":{"mode":"turn"}}`. Omit mode to include reads. Get the exact contract separately with `{"method":"describe_tool","args":["resolve_combat_action"]}`. The full operations catalog remains available. The ordinary search method searches game rules.

Search uses normalized words, reviewed phrases and inverse document frequency. Method names and exact phrases take precedence. A matching leading verb and informational question influence close scores. Partial strings are unreliable. Rephrase one action at a time if results are poor. The ordering does not authorize a write.

The guide checks pending decisions, combat, journey interruptions, active dungeons and advancement. It returns up to five conditional routes and up to five matching accounts within 900 characters of statement text. Omitted counts refer to matching accounts. Match terms come from the intent, current region, supplied cast IDs and, for host scope, cast names and active hook titles. Use a specific actor's audience for beliefs and cover stories. A party view cannot stand in for that check. Only the facts list uses audience filtering. Keep the whole response private. The skill's continuity protocol still applies.

## Procedure directory and final replies

The [entry](../.agents/skills/pliny-dm/SKILL.md) is always in force. Use the directory to pick a procedure by meaning. The shell reads the trusted checkout’s canonical references or the available native package. Copy the entire package for Markdown-only play. No global installation is needed.

```sh
.venv/bin/python scripts/pliny_agent.py procedures <<'JSON'
{"directory":true}
JSON
.venv/bin/python scripts/pliny_agent.py procedures <<'JSON'
{"section":"belief","budget":6000}
JSON
.venv/bin/python scripts/pliny_agent.py context --campaign "$CAMPAIGN_ID" <<'JSON'
{"query":"Hori seal","guide":{"intent":"Does Hori know the visitor?","cast_ids":["hori"],"section":"belief","procedure_budget":6000}}
JSON
```

For standalone ranked search replace section with query. Mode defaults to solo. A guest selects guest without a campaign. Host mode adds the hosted authority procedure. Surface muse adds display rules. A live guide derives host status from the bound save. It returns compact section IDs unless given a section or procedure_budget. An exact section, its prerequisites, voice, footer and applicable state checks are mandatory. If overflow is true no partial text is returned. Increase the body-character budget to mandatory_chars or read the linked procedures manually. The default is 3,500 and the maximum is 48,000. The IDs, metadata, tool matches and campaign context are outside that budget.

Compose the final post only after verifying the relevant result and addressee. `reply` returns the composed text or HTML in result. Never show the technical envelope. It performs no write or send. A draft example follows.

```sh
.venv/bin/python scripts/pliny_agent.py reply <<'JSON'
{"body":"What do your neighbors call you?","audience":"draft","draft":"Home · Alexandria"}
JSON
```

For owner or party, supply a verified campaign ID, character_ids and revision. Owner accepts one PC. Party accepts up to six approved PCs. Choose html only on a surface that renders it. Otherwise use text. Unknown consent uses private. Unavailable data uses waiting. The composer screens common technical traces and, when bound, checks literal restricted statements. A host must still review implied facts, paraphrases, truthful outcomes, consent and identity. See the [synthetic private post](examples/pliny-dm/post.html) and [editorial evaluation](../specs/013-dm-procedures/table-trials.md).
