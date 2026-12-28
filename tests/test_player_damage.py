"""A type in the bestiary must have a learnable, damaging PC spell."""

import json
import re

import pytest

from dm_engine.actor_effects import DAMAGE_TYPES
from dm_engine.player_spells import assess
from test_combat_magic import DATA, F, RITES, advance_to, fight, owner, replay
from test_agent_skill_contract import agent  # noqa: F401


def test_bestiary_damage_vocabulary():
    creatures = json.loads((DATA / "world/natural_history.json").read_text())[
        "creatures"
    ]
    conditions = json.loads((DATA / "rules/conditions.json").read_text())
    required = set()
    for creature in creatures.values():
        required.update(
            a["damage_type"] for a in creature["actions"].values() if "damage_type" in a
        )
        # Include damage explicitly named by DM-resolved lair and legendary actions.
        profile = json.dumps(creature.get("action_profile", {})).lower()
        required.update(re.findall(r"\b([a-z]+) damage\b", profile))
        defenses = creature["encounter_profile"]["defenses"]
        required.update(defenses["resistances"], defenses["vulnerabilities"])
        required.update(set(defenses["immunities"]) - conditions.keys())
    assert "chaos" in required
    assert required <= DAMAGE_TYPES


@pytest.mark.parametrize("kind", sorted(DAMAGE_TYPES))
def test_learn_and_deal_damage(kind):
    choices = sorted(
        (r["level"], sid)
        for sid, r in RITES.items()
        if r["combat"].get("damage_type") == kind and r["combat"]["target_count"] == 1
    )
    assert choices, f"No single-target spell for {kind}"
    rank, sid = choices[0]
    level = max(1, rank * 2 - 1)
    assert sid in assess(F, owner(sid), None, level, [sid], strict=True)["executable"]
    for seed in range(12):
        d, (uid,) = fight(sid, level, seed=seed)
        advance_to(d, "battle", "hero")
        target = d.actor(uid)
        target.vulnerabilities = [kind]
        target.resistances = []
        d._save_actor(target)
        result = replay(d, ("battle", "cast", "hero", uid, sid), dict(distance_ft=5))
        if result["raw"]:
            assert target.hp_current - d.actor(uid).hp_current == 2 * result["raw"]
            return
    pytest.fail(f"{sid} never dealt {kind} damage")


@pytest.mark.parametrize(
    "cls,level,sid",
    [
        ("rerum_investigator", 1, "pearl_in_vinegar"),
        ("alchemist", 2, "pearl_in_vinegar"),
        ("artifex", 2, "pearl_in_vinegar"),
        ("augur", 3, "wind_before_order"),
    ],
)
def test_damage_discovery(agent, cls, level, sid):  # noqa: F811
    if level > 1:
        with pytest.raises(ValueError, match="unavailable"):
            assess(F, cls, None, level - 1, [sid], strict=True)
    call, _ = agent
    menu = call(
        "options", dict(category="spell", class_id=cls, level=level, combat_only=True)
    )["result"]["options"]
    assert any(
        r["id"] == sid and r["available"] and r["automatic_combat"] for r in menu
    )


@pytest.mark.parametrize(
    "cls,sid",
    [
        ("rerum_investigator", "pearl_in_vinegar"),
        ("augur", "wind_before_order"),
    ],
)
def test_new_rite_bridge(agent, cls, sid):  # noqa: F811
    from test_build_policy import BUILD

    call, _ = agent
    cid = call(
        "create", dict(campaign_name="Salt", starting_region="italia", master_seed=79)
    )["campaign_id"]

    def read(method, *args, **kwargs):
        return call("read", dict(method=method, args=list(args), kwargs=kwargs), cid)[
            "result"
        ]

    def turn(key, method, *args, **kwargs):
        request = dict(
            turn_key=key,
            expected_revision=read("compact")["revision"],
            operations=[dict(method=method, args=list(args), kwargs=kwargs)],
        )
        return call("turn", request, cid)["result"]["results"][0]

    build = dict(
        BUILD,
        character_class=cls,
        spells=[sid] if cls == "rerum_investigator" else ["contrary_gust"],
    )
    pc = turn("create", "confirm_character", build, read("preview_character", build))[
        "character_id"
    ]
    if cls == "augur":
        turn("xp", "award_xp", "training", 900, "Campaign milestone")
        turn("two", "apply_level_up", "second")
        turn(
            "three",
            "apply_level_up",
            "third",
            subclass_id="egyptian_decan",
            learn_spells=[sid],
        )
    setup = dict(creature_specs=[dict(creature_id="wolf")], allow_nonhostile=True)
    read("assess_danger", "bank", options=setup)
    uid = turn("fight", "start_regional_encounter", "bank", **setup)["enemy_ids"][0]
    state = read("compact")
    if state["current_actor"] != pc:
        turn(
            "wait",
            "advance_combat_turn",
            "bank",
            uid,
            actor_id=uid,
            round_no=state["round"],
        )
    rank = str(RITES[sid]["level"])
    slots = read("actor", pc)["spell_slots"][rank][0]
    hit = turn(
        "cast", "resolve_combat_action", "bank", "first", pc, uid, sid, distance_ft=10
    )
    assert hit["raw"] > 0
    assert read("actor", pc)["spell_slots"][rank][0] == slots - 1


@pytest.mark.parametrize("rank", ["lesser", "typical", "greater"])
def test_player_spells_exploit_real_divine_weaknesses(rank):
    from test_regional_combat import EncounterDirector, new_campaign

    creatures = json.loads((DATA / "world/natural_history.json").read_text())[
        "creatures"
    ]
    for cid, creature in creatures.items():
        profile = creature["encounter_profile"]
        if not profile["combat_traits"].get("part"):
            continue
        for kind in profile["defenses"]["vulnerabilities"]:
            # A half-damage spell still works through a legendary save.
            tier, sid = min(
                (row["level"], key)
                for key, row in RITES.items()
                if row["combat"].get("damage_type") == kind
                and row["combat"]["target_count"] == 1
                and row["combat"].get("half_on_save")
            )
            level = max(1, tier * 2 - 1)
            assert (
                sid
                in assess(F, owner(sid), None, level, [sid], strict=True)["executable"]
            )
            campaign = new_campaign(creature["region_ids"][0], level, 79)
            campaign["characters"]["roster"][0].update(
                character_class=owner(sid), spells=[sid]
            )
            d = EncounterDirector(campaign, DATA)
            e = d.start(
                "trial",
                creature_specs=[dict(creature_id=cid, rank=rank)],
                allow_nonhostile=True,
            )
            uid = e["enemy_ids"][0]
            advance_to(d, "trial", "hero")
            hit = replay(d, ("trial", "cast", "hero", uid, sid), dict(distance_ft=5))
            assert hit["raw"] > 0, (cid, rank, sid)
            assert hit["hp_before"] - hit["hp_after"] == 2 * hit["raw"], (
                cid,
                rank,
                sid,
            )
