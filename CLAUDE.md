# Pliny toolkit guidance for Claude Code

Read only the needed procedure from the [DM index](.claude/skills/pliny-dm/SKILL.md). Use the [character guide](.claude/skills/pliny-dm/references/characters.md) for player choices and the [guest route](.claude/skills/pliny-dm/references/guest.md) for invitations.

For engine defects, missing functionality or usability feedback, follow the [feedback procedure](.claude/skills/pliny-dm/references/feedback.md). Use `scripts/pliny_feedback.py` for authorized sanitized reports; never send saves, transcripts or credentials, and never delay gameplay on feedback delivery.

Follow [AGENTS.md](AGENTS.md) and explicitly load the repository's [Pliny DM skill](.claude/skills/pliny-dm/SKILL.md) for campaign activity. For another person's campaign, follow its **guest** joining procedure through the verified Telegram bot; the existing host remains the DM. For your own multiplayer campaign, follow the skill’s **Hosted service** setup and [runbook](docs/TELEGRAM_MULTIPLAYER.md): `PLINY_RELAY_URL=https://rightful-wildcat-756.convex.site`, the existing @plinyndbot, and privately supplied registration capability and persistent host secret. Do not deploy your own relay or create a bot unless explicitly self-hosting. Claude can process sealed decisions via the connector; the shipped automatic watcher targets the Hermes API, not Claude itself. Never bypass the committed engine state or create a duplicate campaign to join one.

For combat, prefer the canonical fast turn procedure with revision-pinned combat context and conditional plans; preserve sealed multiplayer player/reaction ownership.

During play, follow [the card and Muse procedure](.agents/skills/pliny-dm/references/muse.md) and end every player-facing DM response on every surface with a rendered, audience-appropriate Character Status Card. Keep the question above it and all technical work private.
