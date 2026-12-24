"""DM Engine — deterministic game-state authority for LLM-driven text adventures."""

__version__ = "0.1.0"


def main() -> None:
    from pathlib import Path
    import sys
    root=Path(__file__).resolve().parents[2]
    if not (root/"campaign_cli.py").is_file() or not (root/"data").is_dir():
        raise SystemExit("Campaign runtime currently requires a source checkout: clone the toolkit, run uv sync, then run python campaign_launcher.py.")
    sys.path.insert(0,str(root))
    from campaign_cli import main as campaign_main
    campaign_main()
