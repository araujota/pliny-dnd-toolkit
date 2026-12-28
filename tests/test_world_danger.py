"""World danger through public transactions, native streams and saved actors."""
from copy import deepcopy
import random
import pytest

from dm_engine import world_danger as danger
from dm_engine.encounter_director import EncounterDirector
from test_procedural_dungeon import DATA, campaign, mgr


def make(level, count=1, region="india_trade"):
    c, ids = campaign(region, level, count, 79)
    return EncounterDirector(c, DATA), ids


@pytest.mark.parametrize("level", range(1, 21))
def test_guardian_is_protected_and_stronger_than_raiders(level):
    d, ids = make(level)
    spec = [{"creature_id": "lotus_rail_yaksha", "rank": "lesser"}]
    site = d.dungeon().generate("lair", size="large", place_type="hideout", player_ids=ids, danger_tier=7)
    with pytest.raises(ValueError, match="Sacred"):
        d.start("shrine", creature_specs=spec)
    row = d.start("shrine", creature_specs=spec, allow_nonhostile=True)
    guardian = d.actor(row["enemy_ids"][0])
    assert row["appraisal"]["opposition_tier"] >= 5
    assert site["boss_cell"]
    for cell in site["cells"].values():
        for actor_id in cell["enemy_ids"]:
            raider = d.actor(actor_id)
            assert raider.level <= 4
            assert danger.strength(guardian) > danger.strength(raider)
            assert guardian.hp_max > raider.hp_max


@pytest.mark.parametrize("boss", [False, True])
def test_read_matches_commit_and_cannot_change_campaign(mgr, boss):
    m, ids = mgr
    before = deepcopy(m.active_campaign)
    options = dict(player_ids=ids, danger_tier=5)
    if boss:
        options["bodyguards"] = 2
    preview = m.assess_danger("ford", options=options, boss=boss)
    assert set(preview) == {"danger_tier", "appraisal"}
    assert preview == m.assess_danger("ford", options=options, boss=boss)
    assert before == m.active_campaign
    commit = m.start_named_boss_encounter if boss else m.start_regional_encounter
    entry = commit("ford", **options)
    assert preview == {k: entry[k] for k in preview}
    with pytest.raises(ValueError, match="Already started"):
        m.assess_danger("ford")


def test_mixed_group_and_return():
    d, ids = make(20, 3)
    svc = d.dungeon()
    site = svc.generate("vault-2", size="small", place_type="temple", danger_tier=7, player_ids=ids)
    look = svc.enter("vault-2")
    assert not look["approaches"]["2"]["opening_knockout_possible"]
    d._pc(ids[1]).update(character_level=1, hp_current=1)
    warning = svc.look()["approaches"]["2"]
    assert warning["opening_knockout_possible"] and warning["warn_before_commitment"]
    assert "Signal danger" in svc.context()
    svc.exit()
    assert svc.enter("vault-2")["approaches"]["2"] == warning
    assert svc.sheet("vault-2")["cells"]["2"] == site["cells"]["2"]


def test_intrinsic_boss_and_guards_across_all_levels():
    rolls = []
    for level in range(1, 21):
        d, ids = make(level, 1 + level%5)
        row = d.boss("pass", player_ids=ids, bodyguards=3)
        rolls.append([(d.actor(i).name, d.actor(i).level, d.actor(i).equipment,
                       d.actor(i).profile) for i in row["enemy_ids"]])
    assert all(r == rolls[0] for r in rolls)


@pytest.mark.parametrize("invalid", [True, 0, 8, 1.0, "1"])
def test_invalid_tier(invalid):
    d, _ = make(1)
    with pytest.raises(ValueError, match="danger_tier"):
        d.start("road", danger_tier=invalid)
    with pytest.raises(ValueError, match="danger_tier"):
        d.dungeon().generate("site", danger_tier=invalid)
    assert not d.encounters and not d.dungeons


def test_native_pressure_distribution_and_lore_bias():
    def rolls(place, natives=()):
        rng = random.Random(42)
        return [danger.roll(rng, place, inhabitants=natives) for _ in range(5000)]
    homes, temples = rolls("house"), rolls("temple")
    assert max(homes) <= 4 and set(temples) == set(range(1, 8))
    assert sum(temples) > sum(homes)
    assert rolls("temple", ["sphinx_of_giza"]).count(5) > temples.count(5)
