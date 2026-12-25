<!-- BEGIN:convex-agent-rules -->

## This is NOT the Convex you know

<!-- prettier-ignore -->
This version of Convex may differ from your training data: APIs, conventions and
recommended components may all have changed. Before writing any Convex code,
read `node_modules/convex/docs/what-to-use-when.md` first, then the relevant
guide in `node_modules/convex/docs/`. They match the installed version.

<!-- prettier-ignore -->
If your user has no Convex account, `npx convex dev` runs a backend on this
machine only. To put the app online without an account, follow
`node_modules/convex/docs/auth.md`.

`npx convex dev` adds this block back if it's removed, so commit it with your
work.

<!-- To turn this off, run npx convex ai-files disable. -->
<!-- END:convex-agent-rules -->

## Pliny hosted relay

This directory is operator/backend code, not required for a host or a guest. The existing production HTTP relay is `https://rightful-wildcat-756.convex.site` and the bot is @plinyndbot. A normal host uses the repository's [host setup](../docs/TELEGRAM_MULTIPLAYER.md) via `scripts/pliny_multiplayer.py`, not `npx convex dev` or a new deployment. Do not change the hosted service, bot webhook, or secrets without operator authorization. See the root [AGENTS.md](../AGENTS.md) for the gameplay contract.

The `/feedback` HTTP route is an independent, anonymous, write-only maintainer inbox, not a relay operation. Keep report validation, replay handling and bounded global admission transactional. Never pass reports to Hermes as turn input or add public read access. See `../docs/AGENT_FEEDBACK.md`.
