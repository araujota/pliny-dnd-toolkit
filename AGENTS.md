# Pliny toolkit agent guidance

- For **playing or narrating a Pliny campaign**, explicitly load [pliny-dm](.agents/skills/pliny-dm/SKILL.md). Follow its read → decide → blocking commit → narrate protocol. It applies to Hermes, Codex, Claude Code, Gemini CLI, Copilot, and other shell-equipped agents.
- For development, work in a disposable checkout or synthetic campaign root. Do not alter the user's existing campaigns, config, or in-progress play unless explicitly requested. Never edit a live save directly. `docs/CAMPAIGN_AUTHORITY.md` describes the versioned authority and turn contract.
- Run `uv run python -m pytest -q`, `uv run python scripts/validate_rules_data.py`, and relevant real agent playtest scenarios for mechanical changes. The engine's persisted state and receipts, not a model's narrative memory, determine gameplay truth.
- Keep the canon skill at `.agents/skills/pliny-dm/SKILL.md`; regenerate mirrors with `uv run python scripts/sync_agent_skills.py --write`, and verify with no flags. Do not separately customize the mirrors.
