# Pliny D&D Toolkit

A Python toolkit for running text adventures in a fantasy version of the Roman world inspired by Pliny the Elder. It includes the game engine, rules, world data, XP and leveling, character creation, and campaign management. A human or a separate AI assistant provides narration.

## Start a campaign

Use Python 3.14 or newer. The launcher expects the project in a folder called dm-engine in your home directory. If that folder already exists, back it up before installing.

From your home directory, run the following with [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/araujota/pliny-dnd-toolkit.git dm-engine
cd dm-engine
uv sync
uv run python campaign_launcher.py
```

At the prompt, type `/create First Adventure`, then `/enter`. Use `/help` for commands.

The manager starts with [blank settings](campaign_mode_config.example.json). Your local settings go in `campaign_mode_config.json` and your saves go in `campaigns/`. Git ignores both. Only reusable templates belong in `campaigns/templates/`.

## Reference

- [Campaign commands](CAMPAIGN_MODE_GUIDE.md)
- [World guide](data/world/README.md)
- [Ability scores](docs/ABILITY_ALLOCATION.md)
- [XP and leveling](docs/PROGRESSION_SYSTEM.md)
- [Engine specification](SPEC.md)

Run `uv run python -m pytest` in a separate test checkout. Some tests create local campaigns.
