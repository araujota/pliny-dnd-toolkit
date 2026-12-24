# Pliny toolkit agent guidance

- For **playing or narrating a Pliny campaign**, explicitly load [pliny-dm](.agents/skills/pliny-dm/SKILL.md). Follow its read → decide → blocking commit → narrate protocol. It applies to Hermes, Codex, Claude Code, Gemini CLI, Copilot, and other shell-equipped agents.
- **Hosting multiplayer:** follow [Telegram multiplayer](docs/TELEGRAM_MULTIPLAYER.md) and use the existing campaign ID. Solo play never requires Convex; after explicit enablement, only the host connector may commit sealed decision steps.
- **Joining someone else's multiplayer campaign:** follow the guest section of the skill. Use the owner's verified Telegram invite or /join code as the player; do not run a new DM, register another room, import a guest passport automatically, or request host credentials.
- For development, work in a disposable checkout or synthetic campaign root. Do not alter the user's existing campaigns, config, or in-progress play unless explicitly requested. Never edit a live save directly. `docs/CAMPAIGN_AUTHORITY.md` describes the versioned authority and turn contract.
- Run `uv run python -m pytest -q`, `uv run python scripts/validate_rules_data.py`, and relevant real agent playtest scenarios for mechanical changes. The engine's persisted state and receipts, not a model's narrative memory, determine gameplay truth.
- Keep the canon skill at `.agents/skills/pliny-dm/SKILL.md`; regenerate mirrors with `uv run python scripts/sync_agent_skills.py --write`, and verify with no flags. Do not separately customize the mirrors.
