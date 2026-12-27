"""Render the exact public agent surface without reading any user's saves."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.pliny_agent import CampaignModeManager, read_handlers
from dm_engine.agent_operations import EXAMPLES, INTENT_TERMS


def render():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for folder in ("campaigns/templates", "data"):
            shutil.copytree(ROOT/folder,root/folder)
        manager = CampaignModeManager(root)
        manager.create_campaign("Reference fixture", starting_region="aegyptus", master_seed=79)
        rows = read_handlers(manager)["operations"]()["operations"]
    if (EXAMPLES.keys() | INTENT_TERMS.keys()) - {row["method"] for row in rows}:
        raise ValueError("Example or intent term for unregistered method")
    lines = ["""# Agent operations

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
"""]
    for row in rows:
        lines.extend([f"## {row['mode']} · {row['method']}", "", "`"+row["signature"]+"`", "",
                      row["requires"], ""])
        if "intent_terms" in row:
            lines.extend(["Search terms include " + ", ".join(row["intent_terms"]) + ".", ""])
        if "example" in row:
            lines.extend(["```json",json.dumps(row["example"],ensure_ascii=False),"```",""])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    dest = ROOT/"docs/AGENT_OPERATIONS.md"
    content = render()
    if parser.parse_args().write:
        dest.write_text(content,encoding="utf-8")
    elif dest.read_text(encoding="utf-8") != content:
        sys.exit("Operation reference is stale. Review and regenerate with --write.")
