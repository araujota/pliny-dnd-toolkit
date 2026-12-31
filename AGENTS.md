# Pliny toolkit agent guidance

Read only the needed procedure from the [DM index](.agents/skills/pliny-dm/SKILL.md). Use the [character guide](.agents/skills/pliny-dm/references/characters.md) for player choices and the [guest route](.agents/skills/pliny-dm/references/guest.md) for invitations.

- For **playing or narrating a Pliny campaign**, explicitly load [pliny-dm](.agents/skills/pliny-dm/SKILL.md). Follow its read → decide → blocking commit → narrate protocol. It applies to Hermes, Codex, Claude Code, Gemini CLI, Copilot, and other shell-equipped agents.
- **Hosting multiplayer:** use the [existing hosted Pliny relay](https://rightful-wildcat-756.convex.site) and [@plinyndbot](https://t.me/plinyndbot), not a new backend. Follow the skill’s host setup and [Telegram multiplayer runbook](docs/TELEGRAM_MULTIPLAYER.md), including private provisioning of `PLINY_REGISTER_KEY`, persistent `PLINY_HOST_SECRET`, and a supervised Hermes watcher when automatic wakeups are wanted. Use the existing campaign ID. Solo play never requires Convex; after explicit enablement, only the host connector may commit sealed decision steps.
- **Joining someone else's multiplayer campaign:** follow the guest section of the skill. Use the owner's verified Telegram invite or `/join CODE` at [@plinyndbot](https://t.me/plinyndbot) as the player (unless explicitly self-hosted); do not run a new DM, register another room, import a guest passport automatically, or request host credentials.
- For development, work in a disposable checkout or synthetic campaign root. Do not alter the user's existing campaigns, config, or in-progress play unless explicitly requested. Never edit a live save directly. `docs/CAMPAIGN_AUTHORITY.md` describes the versioned authority and turn contract.
- Run `uv run python -m pytest -q`, `uv run python scripts/validate_rules_data.py`, and relevant real agent playtest scenarios for mechanical changes. The engine's persisted state and receipts, not a model's narrative memory, determine gameplay truth.
- Keep the canon skill at `.agents/skills/pliny-dm/SKILL.md`; regenerate mirrors with `uv run python scripts/sync_agent_skills.py --write`, and verify with no flags. Do not separately customize the mirrors.

- **Maintainer feedback:** follow the skill's agent-only reporting workflow and [agent feedback guide](docs/AGENT_FEEDBACK.md). Send authorized, sanitized reproducible bugs, missing functionality and usability feedback as freeform text via `scripts/pliny_feedback.py`. No raw campaign data, credentials, or automatic telemetry; this is separate from gameplay and multiplayer.

For combat, prefer the canonical fast turn procedure with revision-pinned combat context and conditional plans; preserve sealed multiplayer player/reaction ownership.

During play, follow [the card and Muse procedure](.agents/skills/pliny-dm/references/muse.md) and end every player-facing DM response on every surface with a rendered, audience-appropriate Character Status Card. Keep the question above it and all technical work private.
