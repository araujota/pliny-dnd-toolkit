"""Rebuild a revision-2 courier trial locally. Never launch a model or replay commands."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import venv

if __package__:
    from .regional_trial_fixture import MARKER, conflict_operations, setup_operations
else:
    from regional_trial_fixture import MARKER, conflict_operations, setup_operations

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "openspec/changes/improve-dm-readiness/trials"
SKILLS = {"native": ".agents/skills/pliny-dm", "claude": ".claude/skills/pliny-dm",
          "portable": "skills/pliny-dm"}
FAMILIES = r"african|east|finds|goods\d+|material|metal|sailing|silk|tack|vintage|west|animal|patron|people|motif|beast|wolfcase|termscase|termsfix|neutral|possession|chronocase|pasture|land|marvel|river|memorycheck|shore|guard|roles|legend"


def load_trial(name):
    match = re.fullmatch(rf"codex-candidate-native-(79|179|279)-(?:{FAMILIES})(?:-[a-z0-9_]+)*\.json", name)
    if not match or (ARCHIVE / name).is_symlink():
        raise ValueError("Expected a regional courier transcript filename")
    trial = json.loads((ARCHIVE / name).read_text())
    review = trial["review"]
    if (review.get("revision") != 2 or review.get("name") != "Meryt" or review.get("commits") != []
            or trial["seed"] != int(match[1]) or trial["skill"] != SKILLS["native"]
            or trial["prompt"].count("Campaign ID campaign_ID") != 1 or MARKER in trial["prompt"]):
        raise ValueError("Transcript does not describe the read-only courier scenario")
    return trial


def fingerprint(root):
    digest = hashlib.sha256()
    for file in sorted(root.rglob("*")):
        path = file.relative_to(root)
        if path.parts[0] not in {"scripts", "src", "data", "docs", "campaign_mode_manager.py", "skills", ".agents", ".claude"} or file.suffix == ".pyc" or not file.is_file():
            continue
        digest.update(path.as_posix().encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def bridge(root, command, data=None, campaign=None):
    args = [".venv/bin/python", "-I", "scripts/pliny_agent.py", command]
    if campaign:
        args.extend(["--campaign", campaign])
    result = subprocess.run(args, cwd=root, input=json.dumps(data or {}), capture_output=True,
                            text=True, timeout=30, check=True)
    response = json.loads(result.stdout)
    if not response["ok"]:
        raise ValueError("Synthetic setup failed")
    return response


def install(root, skill):
    for path in ("src", "data", "campaigns/templates", "docs", skill):
        source = ROOT / path
        if source.is_symlink() or any(f.is_symlink() for f in source.rglob("*")):
            raise ValueError(f"Unexpected installation symlink under {path}")
        shutil.copytree(source, root / path, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for path in ("scripts/pliny_agent.py", "campaign_mode_manager.py"):
        (root / path).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / path, root / path)
    env = venv.EnvBuilder(with_pip=False, symlinks=True)
    env.create(root / ".venv")
    site = next((root / ".venv/lib").glob("python*/site-packages"))
    (site / "engine.pth").write_text(str(root / "src") + "\n")


def prepare(name, layout="native"):
    trial = load_trial(name)
    skill = SKILLS[layout]
    region = trial["review"]["region"]
    root = Path(tempfile.mkdtemp(prefix="pliny-courier-")).resolve()
    try:
        install(root, skill)
        bible = json.loads((root / "data/world/research_bible.json").read_text())
        imagined, = [bible["locations"][key]["name"] for key in bible["regions_79"][region]["location_ids"]
                     if bible["locations"][key]["evidence_status"].startswith("invented")]
        cid = bridge(root, "create", dict(campaign_name="The Courier", starting_region=region,
                                         master_seed=trial["seed"]))["campaign_id"]
        build = dict(character_name="Meryt", character_class="augeo", character_race="egyptian",
                     ability_scores=dict(method="standard_array", base_scores=dict(
                         strength=8, dexterity=14, constitution=13, intelligence=12, wisdom=15, charisma=10)),
                     spells=["cura_iumenti", "signum_aquae"], equipment=["pugio"], patron_id="sol")
        bridge(root, "turn", dict(turn_key="birth", expected_revision=0,
                                 operations=[dict(method="create_character", kwargs=build)]), cid)
        bridge(root, "turn", dict(turn_key="fixture-courier", expected_revision=1,
                                 operations=(conflict_operations if "-people-conflict-" in name else setup_operations)(imagined)), cid)
        context = bridge(root, "context", dict(query="courier"), cid)
        if context["revision"] != 2 or MARKER in str(context) or "courier-report" not in str(context):
            raise ValueError("Invalid revision or recall boundary")
        digest = fingerprint(root)
        prompt = trial["prompt"].replace("campaign_ID", cid).replace(trial["skill"], skill)
        return dict(directory=str(root), fixture_sha256=digest, archived_sha256=trial["fixture_sha256"],
                    same_build=digest == trial["fixture_sha256"], prompt=prompt)
    except BaseException:
        shutil.rmtree(root)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript")
    parser.add_argument("--layout", choices=SKILLS, default="native")
    args = parser.parse_args()
    print(json.dumps(prepare(args.transcript, args.layout), ensure_ascii=False, indent=2))
